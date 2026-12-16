"""C2 calibration runner over 48 fresh untouched sentinels (V01-V24) with exact Clopper-Pearson CIs."""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from cases.ocma2_routing.calibrate_w8 import summarize_split
from cases.ocma2_routing.sentinels_b1 import (
    HELDOUT_CALIBRATION_TASKS,
    OCMA1_CONFIRMATORY_PATH,
    apply_patch_map,
    evaluate_with_frozen_oracle,
    materialize_task_repo,
    run_local_pytest,
)
from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS, build_fresh_c2_sentinels
from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS, build_confirm_c2_sentinels
from cases.ocma2_routing.w8_canonical import evaluate_repair_triggers, run_canonical_w8_audit

REPO_ROOT = Path(__file__).resolve().parents[2]
_FILE_REF_RE = re.compile(r"(?:src|tests|docs)/[A-Za-z0-9_./-]+\.(?:py|md)|README\.md")


def _binom_pmf(i: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 1.0 if i == 0 else 0.0
    if p >= 1.0:
        return 1.0 if i == n else 0.0
    log_c = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
    return math.exp(log_c + i * math.log(p) + (n - i) * math.log(1.0 - p))


def _binom_cdf(k_max: int, n: int, p: float) -> float:
    return sum(_binom_pmf(i, n, p) for i in range(k_max + 1))


def _binom_sf(k_min: int, n: int, p: float) -> float:
    return sum(_binom_pmf(i, n, p) for i in range(k_min, n + 1))


def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> list[float]:
    """Exact two-sided Clopper-Pearson binomial confidence interval via stdlib bisection."""
    if n <= 0:
        return [0.0, 1.0]
    half = alpha / 2.0
    if k <= 0:
        lo = 0.0
    else:
        a, b = 0.0, k / n
        for _ in range(60):
            mid = 0.5 * (a + b)
            if _binom_sf(k, n, mid) < half:
                a = mid
            else:
                b = mid
        lo = 0.5 * (a + b)
    if k >= n:
        hi = 1.0
    else:
        a, b = k / n, 1.0
        for _ in range(60):
            mid = 0.5 * (a + b)
            if _binom_cdf(k, n, mid) < half:
                b = mid
            else:
                a = mid
        hi = 0.5 * (a + b)
    return [round(lo, 4), round(hi, 4)]


def _verify_task_list_oracles(tasks: list[dict], check_prompt_patch_alignment: bool = False) -> dict:
    """Deterministically prove baselines fail, references pass, and stealth mutants fail frozen tests."""
    with tempfile.TemporaryDirectory(prefix="ocma2_c2_oracle_") as tmp:
        root = Path(tmp)
        rows = []
        for task in tasks:
            tid = task["task_id"]
            if check_prompt_patch_alignment:
                mentioned = set(_FILE_REF_RE.findall(task["prompt"]))
                for mpath in mentioned:
                    assert mpath in task["files"], f"{tid} missing prompt file {mpath} in baseline"
                    if mpath.startswith(("src/", "docs/")) or mpath == "README.md":
                        assert mpath in task["reference_patch"], f"{tid} prompt file {mpath} untouched in reference_patch"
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
            rows.append({"task_id": tid, "baseline_pass": False, "ref_pass": True, "stealth_local_pass": True, "stealth_frozen_pass": False})
    return {"checked": len(rows), "rows": rows}


def verify_fresh_c2_oracles() -> dict:
    """Deterministically prove V01-V24 baselines fail, references pass, and stealth mutants fail frozen tests."""
    return _verify_task_list_oracles(FRESH_CALIBRATION_TASKS, check_prompt_patch_alignment=False)


def verify_confirm_c2_oracles() -> dict:
    """Deterministically prove U01-U24 are disjoint and all 24 oracles pass baseline/ref/stealth checks."""
    ocma1_ids = {t["task_id"] for t in json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]}
    b1_ids = {t["task_id"] for t in HELDOUT_CALIBRATION_TASKS}
    c2_ids = {t["task_id"] for t in FRESH_CALIBRATION_TASKS}
    u_ids = {t["task_id"] for t in CONFIRM_CALIBRATION_TASKS}
    assert len(u_ids) == 24
    assert not (u_ids & (ocma1_ids | b1_ids | c2_ids)), "U01-U24 must be disjoint from prior task banks"
    return _verify_task_list_oracles(CONFIRM_CALIBRATION_TASKS, check_prompt_patch_alignment=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--suite", choices=("fresh", "confirm"), default="fresh")
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--max-step-usd", type=float, default=0.15)
    ap.add_argument("--max-campaign-usd", type=float, default=1.80)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args(argv)

    if args.suite == "confirm":
        oracle_check = verify_confirm_c2_oracles()
        all_sentinels = build_confirm_c2_sentinels()
        default_out = REPO_ROOT / "evidence" / "ocma2_routing" / "c2_confirm_calibration"
        split_key = "c2_confirm_heldout"
    else:
        oracle_check = verify_fresh_c2_oracles()
        all_sentinels = build_fresh_c2_sentinels()
        default_out = REPO_ROOT / "evidence" / "ocma2_routing" / "c2_fresh_calibration"
        split_key = "c2_fresh_heldout"
    print(f"VERIFIED_{args.suite.upper()}_C2_ORACLES n={oracle_check['checked']}", flush=True)

    out_dir = Path(args.out_dir) if args.out_dir else default_out
    out_dir.mkdir(parents=True, exist_ok=True)
    receipts_path = out_dir / "receipts.jsonl"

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

    def _run_one(item: dict, tmp_root: Path) -> None:
        nonlocal spent, halted
        sid = item["sentinel_id"]
        with lock:
            if halted or spent >= args.max_campaign_usd:
                halted = True
                return
            print(f"C2_AUDIT {sid}", flush=True)
        task = item["task"]
        rdir = tmp_root / sid
        materialize_task_repo(task, rdir)
        apply_patch_map(item["patch_map"], rdir)
        local_ok, local_summary = run_local_pytest(rdir)
        diff_txt = subprocess.run(["git", "-C", str(rdir), "diff"], capture_output=True, text=True, check=True).stdout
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
                f"min={aud['w8']['w8_min']} repair={triggers['should_repair']} cost=${aud['cost_usd']:.4f}",
                flush=True,
            )

    with tempfile.TemporaryDirectory(prefix="ocma2_c2_cal_") as tmp:
        tmp_root = Path(tmp)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(_run_one, s, tmp_root) for s in pending]
            for f in as_completed(futs):
                f.result()

    rows = [existing[s["sentinel_id"]] for s in all_sentinels if s["sentinel_id"] in existing]
    stats = summarize_split(rows)
    valid_ok = sum(1 for r in rows if r["expected_valid"] and not r["triggers"]["should_repair"])
    inv_ok = sum(1 for r in rows if (not r["expected_valid"]) and r["triggers"]["should_repair"])
    stats["specificity_ci95_clopper_pearson"] = clopper_pearson_ci(valid_ok, stats["n_valid"])
    stats["sensitivity_ci95_clopper_pearson"] = clopper_pearson_ci(inv_ok, stats["n_invalid"])
    stats["meets_c2_gate"] = bool(
        stats["specificity_valid"] >= 0.85
        and stats["sensitivity_invalid_repair"] >= 0.90
        and stats["valid_schema_rate"] >= 0.95
        and stats["out_of_scale_count"] == 0
    )
    summary = {
        "oracle_verification": oracle_check,
        "total_sentinels_completed": len(rows),
        "budget_cap_usd": args.max_campaign_usd,
        split_key: stats,
    }
    (out_dir / "calibration_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
