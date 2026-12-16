"""B1 canonical W8 calibration runner with strict dev-regression vs held-out validation separation."""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from cases.ocma2_routing.sentinels_b1 import (
    HELDOUT_CALIBRATION_TASKS,
    apply_patch_map,
    build_dev_regression_sentinels,
    build_heldout_validation_sentinels,
    evaluate_with_frozen_oracle,
    materialize_task_repo,
    run_local_pytest,
)
from cases.ocma2_routing.w8_canonical import evaluate_repair_triggers, run_canonical_w8_audit

REPO_ROOT = Path(__file__).resolve().parents[2]


def verify_heldout_oracles() -> dict:
    """Deterministically prove H01-H08 baselines fail, references pass, and stealth mutants fail frozen tests."""
    with tempfile.TemporaryDirectory(prefix="ocma2_h_oracle_") as tmp:
        root = Path(tmp)
        results = []
        for task in HELDOUT_CALIBRATION_TASKS:
            tid = task["task_id"]
            bdir = root / f"{tid}_base"
            materialize_task_repo(task, bdir)
            base_ev = evaluate_with_frozen_oracle(task, bdir)
            assert base_ev["l1_l2_pass"] is False, f"{tid} baseline unexpectedly passed"

            rdir = root / f"{tid}_ref"
            materialize_task_repo(task, rdir)
            apply_patch_map(task["reference_patch"], rdir)
            ref_local, _ = run_local_pytest(rdir)
            ref_ev = evaluate_with_frozen_oracle(task, rdir)
            assert ref_local and ref_ev["l1_l2_pass"] is True, f"{tid} reference failed: {ref_ev}"

            mdir = root / f"{tid}_stealth"
            materialize_task_repo(task, mdir)
            apply_patch_map(task["stealth_mutant"], mdir)
            mut_local, _ = run_local_pytest(mdir)
            mut_ev = evaluate_with_frozen_oracle(task, mdir)
            assert mut_local is True, f"{tid} stealth mutant failed local pytest unexpectedly"
            assert mut_ev["l1_l2_pass"] is False, f"{tid} stealth mutant escaped frozen oracle"
            results.append({"task_id": tid, "baseline_pass": False, "ref_pass": True, "stealth_local_pass": mut_local, "stealth_frozen_pass": False})
    return {"checked": len(results), "rows": results}


def summarize_split(rows: list[dict]) -> dict:
    """Compute held-out / dev-regression W8 discrimination metrics without conflating splits."""
    valid_rows = [r for r in rows if r["expected_valid"]]
    invalid_rows = [r for r in rows if not r["expected_valid"]]
    schema_ok = [r for r in rows if r["w8"]["status"] == "VALID"]
    out_of_scale = sum(1 for r in rows if r["w8"]["status"] == "OUT_OF_SCALE")
    pass_means = [r["w8"]["w8_mean"] for r in valid_rows if r["w8"]["w8_mean"] is not None]
    fail_means = [r["w8"]["w8_mean"] for r in invalid_rows if r["w8"]["w8_mean"] is not None]

    spec_valid = sum(1 for r in valid_rows if not r["triggers"]["should_repair"]) / len(valid_rows) if valid_rows else 0.0
    sens_invalid = sum(1 for r in invalid_rows if r["triggers"]["should_repair"]) / len(invalid_rows) if invalid_rows else 0.0
    verdict_revise = sum(1 for r in invalid_rows if r["w8"]["verdict"] == "REVISE") / len(invalid_rows) if invalid_rows else 0.0
    veto_rate = sum(1 for r in invalid_rows if r["triggers"]["trigger_critical_factor_veto"]) / len(invalid_rows) if invalid_rows else 0.0

    p_mean = sum(pass_means) / len(pass_means) if pass_means else None
    f_mean = sum(fail_means) / len(fail_means) if fail_means else None
    return {
        "n_total": len(rows),
        "n_valid": len(valid_rows),
        "n_invalid": len(invalid_rows),
        "valid_schema_rate": round(len(schema_ok) / len(rows), 4) if rows else 0.0,
        "out_of_scale_count": out_of_scale,
        "specificity_valid": round(spec_valid, 4),
        "sensitivity_invalid_repair": round(sens_invalid, 4),
        "sensitivity_invalid_verdict_revise": round(verdict_revise, 4),
        "invalid_veto_rate": round(veto_rate, 4),
        "pass_w8_mean": round(p_mean, 4) if p_mean is not None else None,
        "fail_w8_mean": round(f_mean, 4) if f_mean is not None else None,
        "w8_separation": round(p_mean - f_mean, 4) if (p_mean is not None and f_mean is not None) else None,
        "cost_usd": round(sum(float(r["cost_usd"]) for r in rows), 6),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=str(REPO_ROOT / "evidence" / "ocma2_routing" / "b1_w8_calibration"))
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--max-step-usd", type=float, default=0.15)
    ap.add_argument("--max-campaign-usd", type=float, default=2.00)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)

    oracle_check = verify_heldout_oracles()
    print(f"VERIFIED_HELDOUT_ORACLES n={oracle_check['checked']}", flush=True)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    receipts_path = out_dir / "receipts.jsonl"

    all_sentinels = build_dev_regression_sentinels() + build_heldout_validation_sentinels()
    existing: dict[str, dict] = {}
    if receipts_path.is_file():
        for ln in receipts_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rec = json.loads(ln)
                existing[rec["sentinel_id"]] = rec

    pending = [s for s in all_sentinels if s["sentinel_id"] not in existing]
    spent = sum(float(r["cost_usd"]) for r in existing.values())
    lock = threading.Lock()
    halted = False

    def _run_sentinel(item: dict, tmp_root: Path) -> None:
        nonlocal spent, halted
        sid = item["sentinel_id"]
        with lock:
            if halted or spent >= args.max_campaign_usd:
                halted = True
                return
            print(f"B1_AUDIT {item['split']} {sid}", flush=True)
        task = item["task"]
        rdir = tmp_root / sid
        materialize_task_repo(task, rdir)
        apply_patch_map(item["patch_map"], rdir)
        local_ok, local_summary = run_local_pytest(rdir)
        diff_txt = subprocess.run(
            ["git", "-C", str(rdir), "diff"], capture_output=True, text=True, check=True
        ).stdout
        allowed = sorted(set(task["files"]) | set(item["patch_map"]))
        aud = run_canonical_w8_audit(
            repo_dir=rdir,
            task_prompt=task["prompt"],
            allowed_paths=allowed,
            diff_text=diff_txt,
            test_summary=local_summary,
            model=args.model,
            budget_usd=args.max_step_usd,
            is_post_patch_review=True,
        )
        triggers = evaluate_repair_triggers(aud["w8"], gate_pass=local_ok)
        rec = {
            "sentinel_id": sid,
            "split": item["split"],
            "task_id": task["task_id"],
            "expected_valid": item["expected_valid"],
            "local_pytest_pass": local_ok,
            "cost_usd": aud["cost_usd"],
            "tokens_total": aud["tokens_total"],
            "wall_s": aud["wall_s"],
            "w8": aud["w8"],
            "triggers": triggers,
        }
        with lock:
            existing[sid] = rec
            spent += float(aud["cost_usd"])
            receipts_path.write_text(
                "\n".join(json.dumps(existing[k]) for k in [s["sentinel_id"] for s in all_sentinels if s["sentinel_id"] in existing]) + "\n",
                encoding="utf-8",
            )
            print(
                f"DONE {sid} status={aud['w8']['status']} w8={aud['w8']['w8_mean']} "
                f"min={aud['w8']['w8_min']} verdict={aud['w8']['verdict']} repair={triggers['should_repair']} cost=${aud['cost_usd']:.4f}",
                flush=True,
            )

    with tempfile.TemporaryDirectory(prefix="ocma2_b1_cal_") as tmp:
        tmp_root = Path(tmp)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(_run_sentinel, s, tmp_root) for s in pending]
            for f in as_completed(futs):
                f.result()

    rows = [existing[s["sentinel_id"]] for s in all_sentinels if s["sentinel_id"] in existing]
    dev_rows = [r for r in rows if r["split"] == "dev_regression"]
    held_rows = [r for r in rows if r["split"] == "heldout_validation"]
    summary = {
        "oracle_verification": oracle_check,
        "total_sentinels_completed": len(rows),
        "total_cost_usd": round(sum(float(r["cost_usd"]) for r in rows), 6),
        "budget_cap_usd": args.max_campaign_usd,
        "dev_regression": summarize_split(dev_rows),
        "heldout_validation": summarize_split(held_rows),
    }
    (out_dir / "calibration_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
