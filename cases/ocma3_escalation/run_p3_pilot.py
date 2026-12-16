"""OCMA-3 Block P3: Resumable 192-trial Q24 prequalification pilot runner."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import random
import sys
import threading

from cases.ocma3_escalation.bank_q24 import Q24_TASKS
from cases.ocma3_escalation.harness import ARMS, execute_ocma3_trial

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_receipts.jsonl"
DEFAULT_V2_OUT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_v2_receipts.jsonl"
DEFAULT_V3_OUT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_v3_receipts.jsonl"
PILOT_SEED = 20261207


def run_p3_pilot(
    out_path: Path | None = None,
    workers: int = 8,
    seeds: tuple[int, ...] = (0, 1),
    hard_ceiling_usd: float = 15.00,
    bank: str = "v1",
) -> dict:
    """Run 24 tasks x 4 arms x 2 seeds = 192 prequalification trials with resumable JSONL output."""
    if bank == "v1":
        tasks = Q24_TASKS
        resolved_out = DEFAULT_OUT_PATH if out_path is None else out_path
    elif bank == "v2":
        from cases.ocma3_escalation.bank_q24_v2 import Q24_V2_TASKS

        tasks = Q24_V2_TASKS
        resolved_out = DEFAULT_V2_OUT_PATH if out_path is None else out_path
        if resolved_out.resolve() == DEFAULT_OUT_PATH.resolve():
            raise ValueError("Refusing to write Q24 v2 receipts into preserved Q24 v1 ledger p3_pilot_receipts.jsonl")
    elif bank == "v3":
        from cases.ocma3_escalation.bank_q24_v3 import Q24_V3_TASKS

        tasks = Q24_V3_TASKS
        resolved_out = DEFAULT_V3_OUT_PATH if out_path is None else out_path
        if resolved_out.resolve() in (DEFAULT_OUT_PATH.resolve(), DEFAULT_V2_OUT_PATH.resolve()):
            raise ValueError("Refusing to write Q24 v3 receipts into preserved Q24 v1/v2 ledgers")
    else:
        raise ValueError(f"Unknown bank: {bank}")
    out_path = resolved_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[tuple[str, str, int], dict] = {}
    if out_path.is_file():
        for ln in out_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                existing[(r["task_id"], r["arm"], int(r["seed"]))] = r

    spent = sum(float(r.get("cost_usd") or 0.0) for r in existing.values())
    pending = [
        (t, arm, s)
        for t in tasks
        for arm in ARMS
        for s in seeds
        if (t["task_id"], arm, s) not in existing
    ]
    rng = random.Random(PILOT_SEED)
    rng.shuffle(pending)

    lock = threading.Lock()
    budget_stopped = False
    api_error_stopped = False

    def _run_one(item: tuple[dict, str, int]) -> None:
        nonlocal spent, budget_stopped, api_error_stopped
        task, arm, s = item
        with lock:
            if budget_stopped or api_error_stopped or spent >= hard_ceiling_usd:
                if spent >= hard_ceiling_usd:
                    budget_stopped = True
                return
        rec = execute_ocma3_trial(arm, task, s)
        tok_tot = int((rec.get("cost_ledger") or {}).get("tokens_total") or 0)
        cost_usd = float(rec.get("cost_usd") or 0.0)
        is_api_err = bool(rec.get("api_error")) or (tok_tot == 0 and cost_usd == 0.0 and not bool(rec.get("timed_out")))
        with lock:
            if is_api_err:
                api_error_stopped = True
                return
            with out_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
            existing[(rec["task_id"], rec["arm"], int(rec["seed"]))] = rec
            spent += cost_usd
            if spent >= hard_ceiling_usd:
                budget_stopped = True

    if pending:
        print(f"P3_PILOT pending={len(pending)} existing={len(existing)} spent=${spent:.2f} ceiling=${hard_ceiling_usd:.2f}", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_run_one, it) for it in pending]
            for f in as_completed(futs):
                f.result()

    return {
        "total_receipts": len(existing),
        "total_cost_usd": round(spent, 6),
        "budget_stopped": budget_stopped,
        "api_error_stopped": api_error_stopped,
        "out_path": str(out_path),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Run OCMA-3 Block P3 192-trial prequalification pilot.")
    ap.add_argument("--out-path", type=Path, default=None)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--hard-ceiling-usd", type=float, default=15.00)
    ap.add_argument("--bank", choices=("v1", "v2", "v3"), default="v1")
    args = ap.parse_args()
    summary = run_p3_pilot(out_path=args.out_path, workers=args.workers, hard_ceiling_usd=args.hard_ceiling_usd, bank=args.bank)
    print(json.dumps(summary, indent=2))
    if summary.get("api_error_stopped"):
        sys.exit(2)


if __name__ == "__main__":
    main()
