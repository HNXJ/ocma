"""Runner of the OCMA-2 v2 re-run (see PREREGISTRATION.md). It spends money: no run before the owner approves it.

It refuses to start unless the seal verifies, the manifest is the one in the seal commit, and the environment is
the sealed one. ``--dry-run`` makes these checks and prints what is pending, without a model call.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing_v2 import MODELS_SERVED, load_sealed, router
from cases.ocma2_routing_v2.build_v2_seal import BANK_REL, DESIGN, MANIFEST_REL, REPO_ROOT, environment, sha256, verify

# Not in the bank. R_comp sends them, in this order, to its single-pass, xPREE and D2* branches.
SMOKE_TASK_IDS = ("V01_bugfix_clamp_nan", "V06_bugfix_topo_cycle", "V04_bugfix_rate_window")

_base = load_sealed("run_b6_confirmatory")
_base.execute_comparator = router.execute_comparator
_base._git_diff_text = router._git_diff


def run_stamp(seal_commit: str, smoke: bool, root: Path = REPO_ROOT) -> dict:
    """What every receipt of this run must carry; raises if the package is not the sealed one."""
    seal = verify(root)
    if not seal["verified"]:
        raise RuntimeError(f"seal does not verify: {seal}")
    committed = subprocess.run(
        ["git", "-C", str(root), "show", f"{seal_commit}:{MANIFEST_REL}"], capture_output=True, check=False
    )
    if committed.returncode or committed.stdout != (root / MANIFEST_REL).read_bytes():
        raise RuntimeError(f"the manifest is not the one in commit {seal_commit}")
    sealed_env, env = json.loads((root / MANIFEST_REL).read_text(encoding="utf-8"))["environment"], environment()
    if env != sealed_env:
        raise RuntimeError(f"environment {env} differs from the sealed {sealed_env}")
    return {
        "sealed_sha": seal_commit,
        "manifest_sha256": sha256(root / MANIFEST_REL),
        "environment": env,
        "model_requested": DESIGN["model"],
        "smoke": smoke,
    }


def _failed_receipt(task: dict, arm: str, seed: int, error: Exception, ceiling: float) -> dict:
    """A trial that raised: not passed, every planted defect escaped, its whole ceiling charged as unknown."""
    by_sev = {s: 0 for s in ("S1_critical", "S2_major", "S3_minor")}
    for d in task["planted_defects"]:
        by_sev[d["severity"]] += 1
    ledger = router._base._zero_cost_ledger()
    router._record_step(ledger, "exec_cost_usd", {"cost_usd": ceiling, "cost_unknown": True, "ok": False})
    return {
        "task_id": task["task_id"], "stratum": task["stratum"], "regime": task["regime"], "arm": arm, "seed": seed,
        "l1_l2_pass": False, "local_pytest_ok": False,
        "escaped_defect_ids": [d["id"] for d in task["planted_defects"]],
        "escaped_by_sev": by_sev, "total_by_sev": dict(by_sev),
        "cost_ledger": ledger, "cost_usd": ledger["total_cost_usd"], "route_info": None,
        "escalations_used": 0, "max_escalations": 1, "budget_exhausted": True,
        "w8_validation": None, "repair_triggers": None, "wall_s": 0.0,
        "timestamp_utc": _base._utc_now(), "git_diff": "",
        "error": f"{type(error).__name__}: {error}".replace(str(Path.home()), "~")[:500],
    }


def run_trial(task: dict, arm: str, seed: int, stamp: dict, ceiling: float) -> dict:
    served: list[str] = []
    token = MODELS_SERVED.set(served)
    try:
        rec = _base.run_single_trial(task, arm, seed, max_budget_usd=ceiling)
    except Exception as e:  # noqa: BLE001 - a lost trial would be a silent selection
        rec = _failed_receipt(task, arm, seed, e, ceiling)
    finally:
        MODELS_SERVED.reset(token)
    return {**rec, **stamp, "models_served": sorted(set(served))}


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _key(rec: dict) -> tuple[str, str, int]:
    return rec["task_id"], rec["arm"], int(rec["seed"])


def run_campaign(
    out_dir: Path,
    tasks: list[dict],
    seeds: list[int],
    stamp: dict,
    cap_usd: float,
    workers: int = DESIGN["workers"],
    ceiling: float = DESIGN["trial_ceiling_usd"],
    dry_run: bool = False,
) -> dict:
    """Run or resume. Each trial's ceiling is reserved under the lock before the trial starts."""
    receipts_path, started_path = out_dir / "receipts.jsonl", out_dir / "started.jsonl"
    receipts, started = _read_jsonl(receipts_path), _read_jsonl(started_path)
    if any({k: r.get(k) for k in stamp} != stamp for r in receipts):
        raise RuntimeError("the folder holds receipts of another seal, environment or kind of run")
    done = {_key(r) for r in receipts}
    # Interrupted trials ran for an unknown cost and left no outcome: charged to the cap, then run again.
    interrupted = len(started) - len(receipts)
    spent = sum(r["cost_usd"] for r in receipts) + interrupted * ceiling
    grid = [(t, arm, s) for s in seeds for t in tasks for arm in DESIGN["arms"]]
    pending = [(t, arm, s) for t, arm, s in grid if (t["task_id"], arm, s) not in done]
    summary = {
        "total_expected": len(grid), "completed_count": len(receipts), "interrupted_trials": interrupted,
        "charged_usd": round(spent, 6), "cap_usd": cap_usd, "halted": None,
    }
    if dry_run:
        return {**summary, "pending": len(pending), "dry_run": True}

    out_dir.mkdir(parents=True, exist_ok=True)
    cond = threading.Condition()
    reserved, unknown_in_a_row, halted = 0.0, 0, None
    queue = iter(pending)
    limit = DESIGN["stop_after_unknown_cost_trials_in_a_row"]

    def append(path: Path, row: dict) -> None:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")

    def next_trial():
        """Reserve the next trial's ceiling, or return None when the run is over or halted."""
        nonlocal reserved, halted
        with cond:
            while halted is None and spent + reserved + ceiling > cap_usd + 1e-9 and reserved > 1e-9:
                cond.wait()  # a trial in flight may give part of its reservation back
            if halted is None and (item := next(queue, None)) is not None:
                if spent + reserved + ceiling > cap_usd + 1e-9:
                    halted = "campaign cap"
                elif environment() != stamp["environment"]:
                    halted = "environment changed"
                else:
                    reserved += ceiling
                    append(started_path, {"task_id": item[0]["task_id"], "arm": item[1], "seed": item[2]})
                    return item
            cond.notify_all()
            return None

    def work() -> None:
        nonlocal reserved, spent, unknown_in_a_row, halted
        while (item := next_trial()) is not None:
            rec = run_trial(*item, stamp, ceiling)
            with cond:
                append(receipts_path, rec)
                receipts.append(rec)
                reserved -= ceiling
                spent += rec["cost_usd"]
                unknown = rec["cost_ledger"].get("cost_unknown_usd", 0.0) > 0
                unknown_in_a_row = unknown_in_a_row + 1 if unknown else 0
                if not all(m.startswith(stamp["model_requested"]) for m in rec["models_served"]):
                    halted = halted or f"model served: {rec['models_served']}"
                elif unknown_in_a_row >= limit:
                    halted = halted or f"{limit} trials in a row with unknown cost"
                if len(receipts) % 20 == 0 or halted:
                    print(f"PROGRESS {len(receipts)}/{len(grid)} charged={spent:.4f} halted={halted}", flush=True)
                cond.notify_all()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for f in [pool.submit(work) for _ in range(workers)]:
            f.result()

    summary.update(completed_count=len(receipts), charged_usd=round(spent, 6), halted=halted, **stamp)
    (out_dir / "exec_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seal-commit", required=True, help="full id of the commit that holds the reviewed manifest")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--smoke", action="store_true", help="three calibration tasks, five arms, one repetition")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    os.environ["DISABLE_AUTOUPDATER"] = "1"  # the CLI version is part of the seal
    stamp = run_stamp(args.seal_commit, args.smoke)
    if args.smoke:
        by_id = {t["task_id"]: t for t in FRESH_CALIBRATION_TASKS}
        tasks, seeds, cap = [by_id[i] for i in SMOKE_TASK_IDS], [0], DESIGN["smoke_cap_usd"]
    else:
        tasks = json.loads((REPO_ROOT / BANK_REL).read_text(encoding="utf-8"))["tasks"]
        seeds, cap = DESIGN["seeds"], DESIGN["campaign_cap_usd"]
    res = run_campaign(args.out_dir, tasks, seeds, stamp, cap, dry_run=args.dry_run)
    print(json.dumps(res, indent=2))
    return 0 if args.dry_run or res["completed_count"] == res["total_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
