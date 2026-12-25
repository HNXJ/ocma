"""One spending ledger for the trial, qualification and run stages, and the loop that spends through it.

The ledger lies at a fixed path in the account's home folder, taken from the password database, so neither an output
folder nor an environment variable moves it. ``tools/expenditure_guard.py`` keeps it: a reservation is on disk before
its call starts, a deleted ledger is refused, and the total cap cannot change once the ledger exists. This module adds
the cap of each stage and allows one process at a time.
"""
from __future__ import annotations

import fcntl
import json
import os
import pwd
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cases.ocma2_routing_v2 import valid_cost
from cases.ocma2_routing_v2.design import DESIGN, check_design
from tools.expenditure_guard import ExpenditureGuard

LEDGER_PATH = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".local/state/ocma2_routing_v2/spending.jsonl"
EPS = 1e-9
REPEATABLE = ("trial",)  # stages that may write to another folder later, with what is left of their cap
CAP_STOP = "cap: the next block does not fit"


class SpendingError(RuntimeError):
    pass


class Stage:
    """Exclusive hold on the ledger for one stage writing to one output. Use as a context manager.

    ``ledger_id`` is the id the caller expects, None if it has none yet. Only ``create=True`` may start a ledger.
    """

    def __init__(self, name: str, output: Path, ledger_id: str | None = None, create: bool = False) -> None:
        check_design()
        self.name, self.output = name, str(Path(output).resolve())
        self.cap = DESIGN["stage_caps_usd"][name]
        if not LEDGER_PATH.exists() and (ledger_id is not None or not create):
            raise SpendingError(f"no spending ledger at {LEDGER_PATH}: what was spent is unknown")
        LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._process = open(LEDGER_PATH.with_name(LEDGER_PATH.name + ".process"), "a", encoding="utf-8")
        try:
            try:
                fcntl.flock(self._process, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SpendingError("another process is spending through this ledger") from None
            self._guard = ExpenditureGuard(LEDGER_PATH, DESIGN["total_cap_usd"], unit="usd")
            self._replay(ledger_id)
        except BaseException:
            self._process.close()
            raise

    def _replay(self, ledger_id: str | None) -> None:
        """Charged so far by stage. A reservation never settled, left by a dead process, counts in full."""
        events = [json.loads(ln) for ln in LEDGER_PATH.read_text(encoding="utf-8").splitlines()]
        self.ledger_id = events[0]["run_id"]
        if ledger_id is not None and ledger_id != self.ledger_id:
            raise SpendingError(f"the ledger is {self.ledger_id}, not {ledger_id} as recorded when the tasks were checked")
        stage_of: dict[str, str] = {}
        self._charged = dict.fromkeys(DESIGN["stage_caps_usd"], 0.0)
        reserved: dict[str, float] = {}
        for e in events:
            if e["type"] == "reserve":
                stage, rid = e["metadata"]["stage"], e["reservation_id"]
                if stage == self.name and stage not in REPEATABLE and e["metadata"]["output"] != self.output:
                    raise SpendingError(f"stage {stage} already spends into {e['metadata']['output']}")
                stage_of[rid], reserved[rid] = stage, e["reserved_units"]
                self._charged[stage] += e["reserved_units"]
            elif e["type"] in ("settle", "reconcile"):
                rid = e["reservation_id"]
                self._charged[stage_of[rid]] += e["billed_units"] - reserved.pop(rid)
        self.interrupted = sum(stage_of[r] == self.name for r in reserved)

    def __enter__(self) -> "Stage":
        return self

    def __exit__(self, *_exc: object) -> None:
        self._process.close()  # releases the lock

    def charged(self, stage: str | None = None) -> float:
        return self._charged[stage or self.name]

    def free(self) -> float:
        return min(self.cap - self.charged(), DESIGN["total_cap_usd"] - sum(self._charged.values()))

    def reserve(self, key: str, ceiling: float) -> str:
        if ceiling > self.free() + EPS:
            raise SpendingError(f"{key}: {ceiling} USD is above the {self.free():.4f} left")
        rid = self._guard.reserve(f"{self.name}/{key}", ceiling, metadata={"stage": self.name, "output": self.output})
        self._charged[self.name] += ceiling
        return rid

    def settle(self, rid: str, ceiling: float, cost: object, unknown: bool) -> float:
        """Charge the reported cost, or at least the ceiling if any part of it is unknown."""
        known = float(cost) if valid_cost(cost) else 0.0
        billed = max(known, ceiling) if unknown or not known else known
        self._guard.settle(rid, billed, outcome="unknown_cost" if unknown or not known else "ok")
        self._charged[self.name] += billed - ceiling
        return billed

    def spend(
        self,
        blocks: list[list],
        ceiling: float,
        key: Callable[[object], str],
        call: Callable[[object], dict],
        cost: Callable[[dict], tuple[object, bool]],
        record: Callable[[dict], None],
        fault: Callable[[dict], str | None],
        workers: int,
        before: Callable[[], str | None] = lambda: None,
    ) -> str | None:
        """Run ``call`` on every item and return why it stopped, None if everything ran.

        Blocks start in the given order, and a block starts only if all its items fit at their ceiling beside
        everything in progress. While others are in progress the loop waits for what they give back, so the decision
        to stop is made with nothing in progress. The items of a block run one after another. A halt (any reason but
        the cap) leaves the blocks in progress unfinished.
        """
        cond = threading.Condition()
        interrupted = threading.Event()  # set by the main thread; no worker can clear it
        queue = iter(blocks)
        nxt = next(queue, None)
        halted: str | None = None
        held = 0.0  # promised to blocks in progress, not yet reserved in the ledger
        in_progress = unknown_in_a_row = 0

        def start_block() -> list | None:
            nonlocal nxt, held, halted, in_progress
            with cond:
                while True:
                    if interrupted.is_set():
                        halted = halted or "interrupted"
                    if halted or nxt is None:
                        cond.notify_all()
                        return None
                    need = len(nxt) * ceiling
                    if need <= self.free() - held + EPS:
                        break
                    if not in_progress:
                        halted = CAP_STOP
                        continue
                    cond.wait()
                block, nxt = nxt, next(queue, None)
                held += need
                in_progress += 1
                return block

        def run_block(block: list) -> None:
            nonlocal held, halted, unknown_in_a_row
            for i, item in enumerate(block):
                with cond:
                    halted = halted or before() or ("interrupted" if interrupted.is_set() else None)
                    if halted:
                        held -= (len(block) - i) * ceiling
                        return
                    rid = self.reserve(key(item), ceiling)
                    held -= ceiling
                res = call(item)
                with cond:
                    record(res)
                    value, unknown = cost(res)
                    unknown = unknown or not valid_cost(value)
                    billed = self.settle(rid, ceiling, value, unknown)
                    unknown_in_a_row = unknown_in_a_row + 1 if unknown else 0
                    if billed > ceiling + EPS:
                        halted = halted or f"{key(item)} cost {billed:.4f} USD, above its ceiling of {ceiling}"
                    elif unknown_in_a_row >= DESIGN["stop_after_unknown_costs_in_a_row"]:
                        halted = halted or f"{unknown_in_a_row} unknown costs in a row"
                    halted = halted or fault(res)
                    cond.notify_all()

        def work() -> None:
            nonlocal halted, in_progress
            while (block := start_block()) is not None:
                try:
                    run_block(block)
                except BaseException as e:
                    with cond:
                        halted = halted or f"runner error: {type(e).__name__}"
                    raise
                finally:
                    with cond:
                        in_progress -= 1
                        cond.notify_all()

        with ThreadPoolExecutor(max_workers=workers) as pool:
            try:
                for f in [pool.submit(work) for _ in range(workers)]:
                    f.result()
            except BaseException:  # Ctrl-C arrives here, not in the workers: no new call may start
                interrupted.set()  # before the lock: a second Ctrl-C may land there
                with cond:
                    cond.notify_all()
                raise
        return halted
