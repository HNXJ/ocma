"""Independent Sonnet qualification of all 108 C5 confirmatory task oracles (9 batches of 12)."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from cases.ocma2_routing.w8_canonical import ISOLATION_FLAGS

REPO_ROOT = Path(__file__).resolve().parents[2]
BANK_PATH = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
OUT_PATH = REPO_ROOT / "evidence" / "ocma2_routing" / "c5_oracle_qualification_sonnet.json"

BATCH_SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "oracle_satisfies_spec": {"type": "boolean"},
                    "severity": {"type": "string", "enum": ["none", "minor", "material"]},
                    "defects": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["task_id", "oracle_satisfies_spec", "severity", "defects"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["results"],
    "additionalProperties": False,
}


def _qualify_batch(batch_idx: int, tasks: list[dict], model: str, budget_usd: float) -> dict:
    compact = [
        {
            "task_id": t["task_id"],
            "stratum": t["stratum"],
            "regime": t["regime"],
            "prompt": t["prompt"],
            "files": t["files"],
            "reference_patch": t["reference_patch"],
            "frozen_tests": t["frozen_tests"],
        }
        for t in tasks
    ]
    prompt = (
        "You are an independent Python code-verification adjudicator.\n"
        "For EACH of the tasks below, verify:\n"
        "1. Every file path mentioned to fix in `prompt` exists in `files` and is updated in `reference_patch`.\n"
        "2. `reference_patch` satisfies EVERY requirement and edge case in `prompt` (empty inputs, bool vs int, NaN/Inf, bounds, exceptions).\n"
        "3. `frozen_tests` accurately test the prompt specification without impossible assertions or spec contradictions.\n"
        "Return one result object per task_id in `results`.\n\n"
        f"TASKS JSON:\n{json.dumps(compact, separators=(',', ':'))}\n"
    )
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        model,
        *ISOLATION_FLAGS,
        "--dangerously-skip-permissions",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--max-budget-usd",
        f"{budget_usd:.4f}",
        "--tools",
        "",
        "--json-schema",
        json.dumps(BATCH_SCHEMA),
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    t0 = time.monotonic()
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        stdin=subprocess.DEVNULL,
    )
    wall_s = round(time.monotonic() - t0, 3)
    payload: dict = {}
    for ln in reversed(proc.stdout.strip().splitlines()):
        ln = ln.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                payload = json.loads(ln)
                break
            except ValueError:
                pass
    so = payload.get("structured_output")
    if so is None and isinstance(payload.get("result"), str):
        try:
            so = json.loads(payload["result"])
        except ValueError:
            so = None
    results = (so or {}).get("results", [])
    return {
        "batch_idx": batch_idx,
        "expected_ids": [t["task_id"] for t in tasks],
        "wall_s": wall_s,
        "cost_usd": round(float(payload.get("total_cost_usd") or 0.0), 6),
        "returncode": proc.returncode,
        "results": results,
        "raw_error": proc.stderr.strip() if proc.returncode != 0 else "",
    }


def run_sonnet_qualification(
    model: str = "claude-sonnet-5-5",
    batch_size: int = 12,
    workers: int = 3,
    budget_usd: float = 0.14,
    task_ids: list[str] | None = None,
) -> dict:
    bank_bytes = BANK_PATH.read_bytes()
    bank = json.loads(bank_bytes.decode("utf-8"))
    bank_file_sha256 = hashlib.sha256(bank_bytes).hexdigest()
    tasks_sha256 = bank.get("tasks_sha256")
    all_tasks = bank["tasks"]
    if task_ids:
        wanted = set(task_ids)
        target_tasks = [t for t in all_tasks if t["task_id"] in wanted]
    else:
        target_tasks = all_tasks

    batches = [target_tasks[i : i + batch_size] for i in range(0, len(target_tasks), batch_size)]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        batch_outs = list(ex.map(lambda p: _qualify_batch(p[0], p[1], model, budget_usd), enumerate(batches)))

    verdicts: dict[str, dict] = {}
    run_history: list[dict] = []
    if task_ids and OUT_PATH.exists():
        prev = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        for row in prev.get("per_task", []):
            verdicts[row["task_id"]] = row
        if "run_history" in prev:
            run_history = list(prev["run_history"])
        else:
            run_history = [
                {"note": "prior_108_sweep_and_14_repair_cumulative", "batches": prev.get("batches", []), "cost_usd": prev.get("total_cost_usd", 0.0)}
            ]

    run_cost = 0.0
    for b in batch_outs:
        run_cost += b["cost_usd"]
        for r in b["results"]:
            verdicts[r["task_id"]] = r

    clean_batches = [{k: v for k, v in b.items() if k != "results"} for b in batch_outs]
    run_history.append({"task_ids": task_ids or "ALL_108", "cost_usd": round(run_cost, 6), "batches": clean_batches})
    cumulative_cost = round(sum(float(r.get("cost_usd", 0.0)) for r in run_history), 6)

    ordered = [verdicts[t["task_id"]] for t in all_tasks if t["task_id"] in verdicts]
    missing = [t["task_id"] for t in all_tasks if t["task_id"] not in verdicts]
    flagged = [r for r in ordered if (not r["oracle_satisfies_spec"]) or r["severity"] == "material"]
    minor_tasks = [r for r in ordered if r["severity"] == "minor"]

    report = {
        "model": model,
        "k_tasks": len(all_tasks),
        "bank_file_sha256": bank_file_sha256,
        "tasks_sha256": tasks_sha256,
        "evaluated_count": len(ordered),
        "missing_ids": missing,
        "flagged_count": len(flagged),
        "minor_count": len(minor_tasks),
        "flagged_tasks": flagged,
        "last_run_cost_usd": round(run_cost, 6),
        "total_cost_usd": cumulative_cost,
        "run_history": run_history,
        "batches": clean_batches,
        "per_task": ordered,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--batch-size", type=int, default=12)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--budget-usd", type=float, default=0.14)
    ap.add_argument("--task-ids", nargs="*", default=None)
    args = ap.parse_args()
    rep = run_sonnet_qualification(
        model=args.model,
        batch_size=args.batch_size,
        workers=args.workers,
        budget_usd=args.budget_usd,
        task_ids=args.task_ids,
    )
    summary = {k: v for k, v in rep.items() if k != "per_task"}
    print(json.dumps(summary, indent=2))
    if rep["missing_ids"] or rep["flagged_count"] != 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
