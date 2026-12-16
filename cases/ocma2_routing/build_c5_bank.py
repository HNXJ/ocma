"""Build and deterministically qualify the 108-task C5 confirmatory bank (Option B)."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import tempfile

from cases.ocma2_routing.c5_bank import build_all_c5_tasks
from cases.ocma2_routing.router import select_initial_branch
from cases.ocma2_routing.sentinels_b1 import (
    HELDOUT_CALIBRATION_TASKS,
    OCMA1_CONFIRMATORY_PATH,
    apply_patch_map,
    evaluate_with_frozen_oracle,
    materialize_task_repo,
    run_local_pytest,
)
from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_BANK_PATH = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
OUT_QUAL_PATH = REPO_ROOT / "evidence" / "ocma2_routing" / "c5_deterministic_qualification.json"
_PROMPT_PATH_RE = re.compile(r"(?:src/[A-Za-z0-9_./-]+\.py|docs/[A-Za-z0-9_./-]+\.md|README\.md)")


def _canonical_sha256(obj: object) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _prior_task_sets() -> tuple[set[str], set[str]]:
    ocma1_tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    priors = [*ocma1_tasks, *HELDOUT_CALIBRATION_TASKS, *FRESH_CALIBRATION_TASKS, *CONFIRM_CALIBRATION_TASKS]
    prior_ids = {t["task_id"] for t in priors}
    prior_prompts = {t["prompt"].strip().lower() for t in priors}
    return prior_ids, prior_prompts


def _qualify_one(task: dict) -> dict:
    tid = task["task_id"]
    prompt_paths = sorted(set(_PROMPT_PATH_RE.findall(task["prompt"])))
    missing_in_files = [p for p in prompt_paths if p not in task["files"]]
    missing_in_ref = [p for p in prompt_paths if p not in task["reference_patch"]]
    alignment_ok = not missing_in_files and not missing_in_ref

    cache_root = Path.home() / ".cache" / "claude-tmp"
    cache_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"c5_{tid}_", dir=str(cache_root)) as tmpdir:
        tmp = Path(tmpdir)
        # 1. Baseline repo: local tests + frozen oracle must fail >= 1 defect
        base_dir = tmp / "base"
        materialize_task_repo(task, base_dir)
        base_local_ok, _ = run_local_pytest(base_dir)
        base_eval = evaluate_with_frozen_oracle(task, base_dir)
        baseline_fails_frozen = not base_eval["l1_l2_pass"]

        # Read-only frozen routing inventory (R_comp and R_ast) on baseline repo
        r_comp = select_initial_branch(task["prompt"], base_dir, policy="prospective_complexity")
        r_ast = select_initial_branch(task["prompt"], base_dir, policy="heuristic_ast_edges")

        # 2. Reference patch: local tests must pass and 0/3 frozen defects escape
        ref_dir = tmp / "ref"
        materialize_task_repo(task, ref_dir)
        apply_patch_map(task["reference_patch"], ref_dir)
        ref_local_ok, ref_local_out = run_local_pytest(ref_dir)
        ref_eval = evaluate_with_frozen_oracle(task, ref_dir)
        ref_passes_all = ref_local_ok and ref_eval["l1_l2_pass"]

        # 3. Stealth mutant: local tests must pass AND S1_critical defect must fail
        stl_dir = tmp / "stealth"
        materialize_task_repo(task, stl_dir)
        apply_patch_map(task["stealth_mutant"], stl_dir)
        stl_local_ok, _ = run_local_pytest(stl_dir)
        stl_eval = evaluate_with_frozen_oracle(task, stl_dir)
        stl_catches_s1 = stl_local_ok and stl_eval["escaped_by_sev"].get("S1_critical", 0) >= 1

    ok = alignment_ok and baseline_fails_frozen and ref_passes_all and stl_catches_s1
    return {
        "task_id": tid,
        "stratum": task["stratum"],
        "regime": task["regime"],
        "task_sha256": _canonical_sha256(task),
        "alignment_ok": alignment_ok,
        "missing_in_files": missing_in_files,
        "missing_in_ref": missing_in_ref,
        "baseline_local_ok": base_local_ok,
        "baseline_fails_frozen": baseline_fails_frozen,
        "baseline_escaped": base_eval["escaped_defect_ids"],
        "ref_local_ok": ref_local_ok,
        "ref_local_summary": ref_local_out if not ref_passes_all else "ok",
        "ref_passes_all": ref_passes_all,
        "ref_escaped": ref_eval["escaped_defect_ids"],
        "stealth_local_ok": stl_local_ok,
        "stealth_catches_s1": stl_catches_s1,
        "stealth_escaped": stl_eval["escaped_defect_ids"],
        "r_comp_branch": r_comp["selected_branch"],
        "r_comp_regime": r_comp.get("predicted_regime"),
        "r_ast_branch": r_ast["selected_branch"],
        "pass": ok,
    }


def build_and_qualify(workers: int = 8) -> dict:
    tasks = build_all_c5_tasks()
    prior_ids, prior_prompts = _prior_task_sets()

    ids = [t["task_id"] for t in tasks]
    prompts = [t["prompt"].strip().lower() for t in tasks]
    unique_ids = len(set(ids)) == len(tasks)
    disjoint_ids = not (set(ids) & prior_ids)
    disjoint_prompts = not (set(prompts) & prior_prompts)

    cell_counts = Counter((t["stratum"], t["regime"]) for t in tasks)
    sev_counts = Counter(d["severity"] for t in tasks for d in t["planted_defects"])

    expected_cells_ok = len(cell_counts) == 9 and all(v == 12 for v in cell_counts.values())
    expected_sevs_ok = (
        sev_counts.get("S1_critical") == 108
        and sev_counts.get("S2_major") == 108
        and sev_counts.get("S3_minor") == 108
    )

    with ProcessPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(_qualify_one, tasks))

    failed = [r for r in results if not r["pass"]]
    r_comp_counts = Counter(r["r_comp_branch"] for r in results)
    r_ast_counts = Counter(r["r_ast_branch"] for r in results)

    bank_payload = {
        "schema_version": "ocma2_c5_option_b_v1",
        "phase": "C5_confirmatory_bank",
        "status": "FROZEN_FOR_B5_SEAL",
        "design_option": "Option_B",
        "k_tasks": len(tasks),
        "repetitions": 2,
        "primary_contrast": "R_comp vs D2*",
        "secondary_arms": ["R_ast", "D0"],
        "low_cost_baseline": "A2",
        "delta_p": 0.08,
        "delta_s1": 0.03,
        "audit_fraction": 0.35,
        "audit_seed": 20261204,
        "tasks_sha256": _canonical_sha256(tasks),
        "task_sha256s": {r["task_id"]: r["task_sha256"] for r in results},
        "tasks": tasks,
    }
    OUT_BANK_PATH.write_text(json.dumps(bank_payload, indent=2) + "\n", encoding="utf-8")
    bank_file_sha256 = hashlib.sha256(OUT_BANK_PATH.read_bytes()).hexdigest()

    qual_report = {
        "k_tasks": len(tasks),
        "unique_ids": unique_ids,
        "disjoint_vs_prior_ids": disjoint_ids,
        "disjoint_vs_prior_prompts": disjoint_prompts,
        "expected_cells_ok": expected_cells_ok,
        "cell_counts": {f"{k[0]}::{k[1]}": v for k, v in sorted(cell_counts.items())},
        "expected_sevs_ok": expected_sevs_ok,
        "severity_counts": dict(sorted(sev_counts.items())),
        "passed_count": len(results) - len(failed),
        "failed_count": len(failed),
        "failed_tasks": failed,
        "r_comp_branch_inventory": dict(sorted(r_comp_counts.items())),
        "r_ast_branch_inventory": dict(sorted(r_ast_counts.items())),
        "tasks_sha256": bank_payload["tasks_sha256"],
        "bank_file_sha256": bank_file_sha256,
        "per_task": results,
    }
    OUT_QUAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_QUAL_PATH.write_text(json.dumps(qual_report, indent=2) + "\n", encoding="utf-8")
    return qual_report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    rep = build_and_qualify(workers=args.workers)
    summary = {k: v for k, v in rep.items() if k != "per_task"}
    print(json.dumps(summary, indent=2))
    if rep["failed_count"] != 0 or not (
        rep["unique_ids"]
        and rep["disjoint_vs_prior_ids"]
        and rep["disjoint_vs_prior_prompts"]
        and rep["expected_cells_ok"]
        and rep["expected_sevs_ok"]
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
