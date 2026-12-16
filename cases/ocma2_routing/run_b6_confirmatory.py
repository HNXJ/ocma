"""OCMA-2 B6 Confirmatory Runner (Option B, anchored to B5_SEAL_MANIFEST.json)."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import threading

from cases.ocma2_routing.build_b5_seal import verify_manifest
from cases.ocma2_routing.router import execute_comparator
from cases.ocma2_routing.sentinels_b1 import (
    evaluate_with_frozen_oracle,
    materialize_task_repo,
    run_local_pytest,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
BANK_PATH = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
DEFAULT_OUT_DIR = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_confirmatory"
ARMS_ORDER = ("A2", "D0", "D2*", "R_comp", "R_ast")
SEEDS_ORDER = (0, 1)
SEALED_SHA = "878a845e43c2f5382313695669660818afd4b2ee"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git_diff_text(repo_dir: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_dir), "diff"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    ).stdout


def run_single_trial(task: dict, arm: str, seed: int, max_budget_usd: float = 1.50) -> dict:
    """Execute one isolated comparator trial and evaluate with the frozen task oracle."""
    cache_root = Path.home() / ".cache" / "claude-tmp"
    cache_root.mkdir(parents=True, exist_ok=True)
    tid = task["task_id"]
    with tempfile.TemporaryDirectory(prefix=f"b6_{tid}_{arm}_s{seed}_", dir=str(cache_root)) as tmpdir:
        repo_dir = Path(tmpdir) / "repo"
        materialize_task_repo(task, repo_dir)
        exec_res = execute_comparator(arm, task, repo_dir, max_budget_usd=max_budget_usd)
        diff_text = _git_diff_text(repo_dir)
        local_ok, _ = run_local_pytest(repo_dir)
        oracle_ev = evaluate_with_frozen_oracle(task, repo_dir)

    ledger = exec_res["cost_ledger"]
    return {
        "sealed_sha": SEALED_SHA,
        "task_id": tid,
        "stratum": task["stratum"],
        "regime": task["regime"],
        "arm": arm,
        "seed": seed,
        "l1_l2_pass": bool(oracle_ev["l1_l2_pass"]),
        "local_pytest_ok": bool(local_ok),
        "escaped_defect_ids": oracle_ev["escaped_defect_ids"],
        "escaped_by_sev": oracle_ev["escaped_by_sev"],
        "total_by_sev": oracle_ev["total_by_sev"],
        "cost_ledger": ledger,
        "cost_usd": float(ledger["total_cost_usd"]),
        "route_info": exec_res.get("route_info"),
        "escalations_used": int(exec_res.get("escalations_used", 0)),
        "max_escalations": int(exec_res.get("max_escalations", 1)),
        "budget_exhausted": bool(exec_res.get("budget_exhausted", False)),
        "w8_validation": exec_res.get("w8_validation"),
        "repair_triggers": exec_res.get("repair_triggers"),
        "wall_s": float(ledger.get("wall_s", 0.0)),
        "timestamp_utc": _utc_now(),
        "git_diff": diff_text,
    }


def run_campaign(
    out_dir: Path,
    workers: int = 10,
    max_budget_usd: float = 1.50,
    max_campaign_usd: float = 36.00,
    tasks_limit: int | None = None,
    arms: tuple[str, ...] = ARMS_ORDER,
    seeds: tuple[int, ...] = SEEDS_ORDER,
) -> dict:
    """Run (or resume) B6 confirmatory trials up to max_campaign_usd."""
    seal = verify_manifest()
    if not seal["verified"]:
        raise RuntimeError(f"B5 seal verification failed: {seal}")

    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    tasks = bank["tasks"][:tasks_limit] if tasks_limit else bank["tasks"]

    out_dir.mkdir(parents=True, exist_ok=True)
    receipts_path = out_dir / "receipts.jsonl"
    existing: list[dict] = []
    done_keys: set[tuple[str, str, int]] = set()
    if receipts_path.is_file():
        for ln in receipts_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rec = json.loads(ln)
                existing.append(rec)
                done_keys.add((rec["task_id"], rec["arm"], int(rec["seed"])))

    pending: list[tuple[dict, str, int]] = []
    for seed in seeds:
        for task in tasks:
            for arm in arms:
                if (task["task_id"], arm, seed) not in done_keys:
                    pending.append((task, arm, seed))

    total_expected = len(tasks) * len(arms) * len(seeds)
    spent_usd = sum(float(r.get("cost_usd") or 0.0) for r in existing)
    lock = threading.Lock()
    budget_halted = False
    completed_this_run = 0

    print(
        f"B6 START total_expected={total_expected} already_done={len(existing)} "
        f"pending={len(pending)} spent_usd=${spent_usd:.4f} cap=${max_campaign_usd:.2f}",
        flush=True,
    )

    def _worker(item: tuple[dict, str, int]) -> dict | None:
        nonlocal spent_usd, budget_halted, completed_this_run
        task, arm, seed = item
        with lock:
            if budget_halted or spent_usd >= max_campaign_usd:
                budget_halted = True
                return None
        rec = run_single_trial(task, arm, seed, max_budget_usd=max_budget_usd)
        with lock:
            with receipts_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
            existing.append(rec)
            spent_usd += float(rec["cost_usd"])
            completed_this_run += 1
            if spent_usd >= max_campaign_usd:
                budget_halted = True
            if completed_this_run % 20 == 0 or completed_this_run == len(pending) or budget_halted:
                print(
                    f"PROGRESS done={len(existing)}/{total_expected} "
                    f"last={rec['task_id']}:{arm}:s{seed} pass={rec['l1_l2_pass']} "
                    f"spent=${spent_usd:.4f} halted={budget_halted}",
                    flush=True,
                )
        return rec

    if pending:
        if workers <= 1:
            for item in pending:
                if budget_halted:
                    break
                _worker(item)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [pool.submit(_worker, item) for item in pending]
                for f in as_completed(futs):
                    f.result()

    summary = {
        "sealed_sha": SEALED_SHA,
        "total_expected": total_expected,
        "completed_count": len(existing),
        "incomplete_budget_stop": len(existing) < total_expected,
        "exec_spent_usd": round(spent_usd, 6),
        "max_campaign_usd": max_campaign_usd,
        "timestamp_utc": _utc_now(),
    }
    (out_dir / "exec_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--max-budget-usd", type=float, default=1.50)
    ap.add_argument("--max-campaign-usd", type=float, default=36.00)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args(argv)

    if args.smoke:
        smoke_dir = Path.home() / ".cache" / "claude-tmp" / "b6_smoke"
        if (smoke_dir / "receipts.jsonl").exists():
            (smoke_dir / "receipts.jsonl").unlink()
        res = run_campaign(
            out_dir=smoke_dir,
            workers=2,
            max_budget_usd=1.00,
            max_campaign_usd=2.00,
            tasks_limit=1,
            arms=("A2", "R_comp"),
            seeds=(0,),
        )
        print(json.dumps(res, indent=2))
        return 0 if res["completed_count"] == 2 else 1

    res = run_campaign(
        out_dir=Path(args.out_dir),
        workers=args.workers,
        max_budget_usd=args.max_budget_usd,
        max_campaign_usd=args.max_campaign_usd,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
