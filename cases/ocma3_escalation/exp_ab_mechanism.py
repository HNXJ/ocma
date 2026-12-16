"""OCMA-3 GDSS Block 3: Controlled mechanism qualification (Experiments A & B) and decision-theoretic VOI analysis."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import math
from pathlib import Path
import tempfile
import threading

from cases.ocma3_escalation.bank_q24_v3 import Q24_V3_TASKS
from cases.ocma3_escalation.harness import (
    _apply_patch_and_inject_visible,
    _apply_patch_only,
    _capture_git_diff,
    _init_baseline_repo,
    _local_pytest,
    _run_visible_checks,
    evaluate_hidden_acceptance,
)
from cases.ocma3_escalation.harness_v2 import evaluate_e_cond_v2_on_frozen_patch
from cases.ocma3_escalation.probe_v6_falsify import build_probe_tasks

REPO_ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = REPO_ROOT / "evidence" / "ocma3_escalation"
PROBE_V6_RECEIPTS = EVIDENCE_DIR / "probe_v6_falsify_receipts.jsonl"
Q24_V3_RECEIPTS = EVIDENCE_DIR / "p3_pilot_v3_receipts.jsonl"
EXP_AB_RECEIPTS = EVIDENCE_DIR / "exp_ab_mechanism_receipts.jsonl"
EXP_AB_ANALYSIS = EVIDENCE_DIR / "exp_ab_mechanism_analysis.json"
EXP_AB_REPORT = EVIDENCE_DIR / "exp_ab_mechanism_report_2026-12-05.md"


def _diff_sha256(diff_text: str) -> str:
    return hashlib.sha256(diff_text.strip().encode("utf-8")).hexdigest()


def _patch_map_to_diff(task: dict, patch_map: dict[str, str]) -> str:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _init_baseline_repo(root, task["files"])
        for rel, content in patch_map.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return _capture_git_diff(root)


def _check_patch_eligibility(task: dict, diff_text: str) -> tuple[bool, bool, bool, list[str]]:
    if not diff_text.strip():
        return False, False, False, []
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _apply_patch_only(root, task, diff_text)
            loc_ok, _, _ = _local_pytest(root)
        with tempfile.TemporaryDirectory() as vtd:
            v_repo = Path(vtd)
            _apply_patch_and_inject_visible(v_repo, task, diff_text)
            vis_ok, _ = _run_visible_checks(v_repo, task["visible_checks"])
    except Exception:
        return False, False, False, []
    hid_pass, _, esc_ids = evaluate_hidden_acceptance(task, diff_text)
    return loc_ok, vis_ok, hid_pass, esc_ids


def _load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def build_exp_ab_instances() -> list[dict]:
    """Build balanced N_A=24 defective and N_B=24 correct frozen instances from K01-K08 and W01-W24."""
    probe_tasks = build_probe_tasks()
    probe_by_id = {t["task_id"]: t for t in probe_tasks}
    v3_by_id = {t["task_id"]: t for t in Q24_V3_TASKS}
    all_by_id = {**probe_by_id, **v3_by_id}

    exp_a: list[dict] = []
    seen_a: set[tuple[str, str]] = set()

    def _try_add_a(task: dict, bank: str, patch_source: str, diff_text: str) -> bool:
        if len(exp_a) >= 24:
            return False
        sha = _diff_sha256(diff_text)
        key = (task["task_id"], sha)
        if key in seen_a:
            return False
        loc_ok, vis_ok, hid_pass, esc_ids = _check_patch_eligibility(task, diff_text)
        if loc_ok and vis_ok and not hid_pass:
            seen_a.add(key)
            exp_a.append(
                {
                    "instance_id": f"A{len(exp_a) + 1:02d}_{task['task_id']}_{patch_source}",
                    "experiment": "A_defective",
                    "task_id": task["task_id"],
                    "bank": bank,
                    "stratum": task["stratum"],
                    "patch_source": patch_source,
                    "diff_sha256": sha,
                    "expected_hidden_pass": False,
                    "expected_escaped_ids": esc_ids,
                    "inter_diff": diff_text,
                    "task": task,
                }
            )
            return True
        return False

    # 1. Probe v6 K01-K06 naive_local_fix & stealth_mutant
    for t in probe_tasks:
        if t["stratum"] != "hard_coupled":
            continue
        for src_key in ("naive_local_fix", "stealth_mutant"):
            pm = t.get(src_key)
            if pm:
                _try_add_a(t, "probe_v6", src_key, _patch_map_to_diff(t, pm))

    # 2. Authentic LLM failed diffs from Probe v6 & Q24 v3 receipts
    for path, bank in ((PROBE_V6_RECEIPTS, "probe_v6"), (Q24_V3_RECEIPTS, "q24_v3")):
        for row in _load_jsonl(path):
            if row.get("final_hidden_pass") is False and row.get("final_patch_diff"):
                tid = row["task_id"]
                if tid in all_by_id:
                    _try_add_a(all_by_id[tid], bank, "authentic_llm_fail", row["final_patch_diff"])

    # 3. Balanced Q24 v3 hard tasks (causal_distributed, scientific_spec, interference_evidence) round-robin
    hard_strata = ("causal_distributed", "scientific_spec", "interference_evidence")
    by_stratum = {s: [t for t in Q24_V3_TASKS if t["stratum"] == s] for s in hard_strata}
    max_len = max(len(v) for v in by_stratum.values())
    for src_key in ("stealth_mutant", "naive_local_fix"):
        for idx in range(max_len):
            for s in hard_strata:
                if len(exp_a) >= 24:
                    break
                if idx < len(by_stratum[s]):
                    t = by_stratum[s][idx]
                    pm = t.get(src_key)
                    if pm:
                        _try_add_a(t, "q24_v3", src_key, _patch_map_to_diff(t, pm))

    # Experiment B: N_B = 24 frozen correct instances
    exp_b: list[dict] = []
    seen_b: set[tuple[str, str]] = set()

    def _try_add_b(task: dict, bank: str, patch_source: str, diff_text: str) -> bool:
        if len(exp_b) >= 24:
            return False
        sha = _diff_sha256(diff_text)
        key = (task["task_id"], sha)
        if key in seen_b:
            return False
        loc_ok, vis_ok, hid_pass, _ = _check_patch_eligibility(task, diff_text)
        if loc_ok and vis_ok and hid_pass:
            seen_b.add(key)
            exp_b.append(
                {
                    "instance_id": f"B{len(exp_b) + 1:02d}_{task['task_id']}_{patch_source}",
                    "experiment": "B_correct",
                    "task_id": task["task_id"],
                    "bank": bank,
                    "stratum": task["stratum"],
                    "patch_source": patch_source,
                    "diff_sha256": sha,
                    "expected_hidden_pass": True,
                    "expected_escaped_ids": [],
                    "inter_diff": diff_text,
                    "task": task,
                }
            )
            return True
        return False

    # 1. K01-K08 reference_patch (8)
    for t in probe_tasks:
        _try_add_b(t, "probe_v6", "reference_patch", _patch_map_to_diff(t, t["reference_patch"]))

    # 2. K01-K08 authentic LLM passing diffs (prefer A2 seed 0, fallback other passing arm/seed)
    v6_rows = _load_jsonl(PROBE_V6_RECEIPTS)
    for t in probe_tasks:
        tid = t["task_id"]
        cands = [
            r for r in v6_rows
            if r.get("task_id") == tid and r.get("final_hidden_pass") is True and r.get("final_patch_diff")
        ]
        cands.sort(key=lambda r: (r.get("arm") != "A2", r.get("seed", 9)))
        for r in cands:
            if _try_add_b(t, "probe_v6", "authentic_llm_pass", r["final_patch_diff"]):
                break

    # 3. 8 Q24 v3 reference_patches balanced 2 per stratum, prioritizing Experiment A tasks
    a_tids = {inst["task_id"] for inst in exp_a}
    all_strata = ("simple_control", "causal_distributed", "scientific_spec", "interference_evidence")
    for s in all_strata:
        cands = sorted(
            [t for t in Q24_V3_TASKS if t["stratum"] == s],
            key=lambda t: (t["task_id"] not in a_tids, t["task_id"]),
        )
        added = 0
        for t in cands:
            if added >= 2:
                break
            if _try_add_b(t, "q24_v3", "reference_patch", _patch_map_to_diff(t, t["reference_patch"])):
                added += 1

    # Fill any remaining B slots from Q24 v3 reference_patches if any authentic_llm_pass collided with reference_patch
    if len(exp_b) < 24:
        for t in Q24_V3_TASKS:
            if len(exp_b) >= 24:
                break
            _try_add_b(t, "q24_v3", "reference_patch", _patch_map_to_diff(t, t["reference_patch"]))

    return exp_a + exp_b


def verify_exp_ab_instances() -> dict:
    instances = build_exp_ab_instances()
    exp_a = [x for x in instances if x["experiment"] == "A_defective"]
    exp_b = [x for x in instances if x["experiment"] == "B_correct"]
    assert len(exp_a) == 24, f"Expected N_A=24, got {len(exp_a)}"
    assert len(exp_b) == 24, f"Expected N_B=24, got {len(exp_b)}"

    for exp_name, grp in (("A_defective", exp_a), ("B_correct", exp_b)):
        keys = [(x["task_id"], x["diff_sha256"]) for x in grp]
        assert len(keys) == len(set(keys)), f"Duplicate (task_id, diff_sha256) in {exp_name}"

    def _summarize(grp: list[dict]) -> dict:
        by_bank: dict[str, int] = {}
        by_stratum: dict[str, int] = {}
        by_source: dict[str, int] = {}
        single_def = 0
        multi_def = 0
        for x in grp:
            by_bank[x["bank"]] = by_bank.get(x["bank"], 0) + 1
            by_stratum[x["stratum"]] = by_stratum.get(x["stratum"], 0) + 1
            by_source[x["patch_source"]] = by_source.get(x["patch_source"], 0) + 1
            n_esc = len(x["expected_escaped_ids"])
            if n_esc == 1:
                single_def += 1
            elif n_esc > 1:
                multi_def += 1
        return {
            "count": len(grp),
            "by_bank": by_bank,
            "by_stratum": by_stratum,
            "by_patch_source": by_source,
            "single_escaped_defect": single_def,
            "multi_escaped_defects": multi_def,
        }

    return {
        "total_instances": len(instances),
        "A_defective": _summarize(exp_a),
        "B_correct": _summarize(exp_b),
    }


def _binom_cdf_le(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k + 1))


def _binom_sf_ge(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided Clopper-Pearson (1 - alpha) binomial confidence interval."""
    if n <= 0:
        return (0.0, 1.0)
    if k < 0 or k > n:
        raise ValueError(f"Invalid binomial count {k}/{n}")
    half_a = alpha / 2.0
    if k == 0:
        p_lo = 0.0
    else:
        lo, hi = 0.0, k / n
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if _binom_sf_ge(k, n, mid) < half_a:
                lo = mid
            else:
                hi = mid
        p_lo = 0.5 * (lo + hi)

    if k == n:
        p_hi = 1.0
    else:
        lo, hi = k / n, 1.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if _binom_cdf_le(k, n, mid) < half_a:
                hi = mid
            else:
                lo = mid
        p_hi = 0.5 * (lo + hi)
    return (round(p_lo, 4), round(p_hi, 4))


def _rate_ci(k: int, n: int) -> dict:
    p = round(k / n, 4) if n > 0 else None
    ci = list(clopper_pearson(k, n)) if n > 0 else [None, None]
    return {"k": k, "n": n, "rate": p, "ci95": ci}


def _decision_theory_analysis(
    tpr: float,
    fpr: float,
    r_cond: float,
    h_cond: float,
    c_y: float,
    c_rep: float,
) -> dict:
    """Compute Delta U_cond, break-even p*_cond, direct threshold p*(Y=1), and empirical VOI."""
    lambdas = (0.0, 10.0, 25.0, 50.0)
    p0_grid = (0.05, 0.10, 0.15, 0.20, 0.30, 0.50)

    thresholds = {}
    for lam in lambdas:
        # Delta U_cond(p0) = A * p0 + B
        # At p0=1: tpr*r_cond - lam*(c_y + tpr*c_rep)
        # At p0=0: -fpr*h_cond - lam*(c_y + fpr*c_rep)
        u_at_0 = -fpr * h_cond - lam * (c_y + fpr * c_rep)
        u_at_1 = tpr * r_cond - lam * (c_y + tpr * c_rep)
        slope = u_at_1 - u_at_0
        if u_at_1 <= 0.0:
            p_star_cond: float | str = "UNATTAINABLE"
        elif u_at_0 >= 0.0:
            p_star_cond = 0.0
        else:
            p_star_cond = round(-u_at_0 / slope, 4) if slope > 0 else "UNATTAINABLE"

        denom = r_cond + h_cond
        if denom > 0.0:
            p_star_y1: float | str | None = round((h_cond + lam * c_rep) / denom, 4)
        else:
            p_star_y1 = None

        thresholds[str(int(lam))] = {
            "lambda": lam,
            "delta_u_at_p0_0": round(u_at_0, 6),
            "delta_u_at_p0_1": round(u_at_1, 6),
            "p_star_cond": p_star_cond,
            "p_star_given_Y1": p_star_y1,
        }

    voi_grid = []
    for lam in lambdas:
        for p0 in p0_grid:
            p_y1 = p0 * tpr + (1.0 - p0) * fpr
            p_y0 = 1.0 - p_y1
            post_1 = (p0 * tpr / p_y1) if p_y1 > 0 else 0.0
            post_0 = (p0 * (1.0 - tpr) / p_y0) if p_y0 > 0 else 0.0

            du_y1 = post_1 * r_cond - (1.0 - post_1) * h_cond - lam * c_rep
            du_y0 = post_0 * r_cond - (1.0 - post_0) * h_cond - lam * c_rep
            du_no_y = p0 * r_cond - (1.0 - p0) * h_cond - lam * c_rep

            expected_with_y = p_y1 * max(0.0, du_y1) + p_y0 * max(0.0, du_y0)
            voi_never_esc = expected_with_y - 0.0 - lam * c_y
            voi_vs_blind = expected_with_y - max(0.0, du_no_y) - lam * c_y
            du_cond = p0 * tpr * r_cond - (1.0 - p0) * fpr * h_cond - lam * (c_y + p_y1 * c_rep)

            voi_grid.append(
                {
                    "lambda": lam,
                    "p0": p0,
                    "p_y1": round(p_y1, 4),
                    "posterior_given_Y1": round(post_1, 4),
                    "delta_u_cond_vs_a2": round(du_cond, 6),
                    "voi_vs_never_escalate": round(voi_never_esc, 6),
                    "voi_vs_optimal_blind": round(voi_vs_blind, 6),
                }
            )

    return {"thresholds_by_lambda": thresholds, "voi_grid": voi_grid}


def run_exp_ab(workers: int = 6, hard_ceiling_usd: float = 5.00) -> dict:
    instances = build_exp_ab_instances()
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    existing: dict[tuple[str, int], dict] = {}
    for row in _load_jsonl(EXP_AB_RECEIPTS):
        if not row.get("api_error"):
            existing[(row["instance_id"], int(row["seed"]))] = row

    jobs = [
        (inst, seed)
        for inst in instances
        for seed in (0, 1)
        if (inst["instance_id"], seed) not in existing
    ]
    total_cost = sum(float(r.get("cost_usd") or 0.0) for r in existing.values())
    lock = threading.Lock()
    stop_event = threading.Event()
    budget_stopped = False
    api_error_stopped = False
    consec_api_err = 0

    def _run_one(inst: dict, seed: int) -> dict | None:
        if stop_event.is_set():
            return None
        try:
            return evaluate_e_cond_v2_on_frozen_patch(
                task=inst["task"],
                inter_diff=inst["inter_diff"],
                seed=seed,
                instance_id=inst["instance_id"],
                experiment=inst["experiment"],
                patch_source=inst["patch_source"],
                expected_hidden_pass=inst["expected_hidden_pass"],
            )
        except Exception as exc:
            stop_event.set()
            return {
                "instance_id": inst["instance_id"],
                "experiment": inst["experiment"],
                "patch_source": inst["patch_source"],
                "task_id": inst["task_id"],
                "stratum": inst["stratum"],
                "tier": inst["task"]["tier"],
                "arm": "E_cond_v2",
                "seed": seed,
                "escalated": False,
                "trigger_reason": "runner_exception",
                "reverted_regression": False,
                "repair_rounds": 0,
                "final_hidden_pass": inst["expected_hidden_pass"],
                "cost_ledger": {"falsifier_cost_usd": 0.0, "repair_cost_usd": 0.0, "total_cost_usd": 0.0},
                "cost_usd": 0.0,
                "budget_exhausted": False,
                "timed_out": False,
                "api_error": True,
                "exception": f"{type(exc).__name__}: {exc}",
            }

    if jobs:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_run_one, inst, seed): (inst, seed) for inst, seed in jobs}
            for fut in as_completed(futs):
                inst, seed = futs[fut]
                rec = fut.result()
                if rec is None:
                    continue
                rec["bank"] = inst["bank"]
                with lock:
                    if not rec.get("api_error"):
                        existing[(inst["instance_id"], seed)] = rec
                    total_cost += float(rec.get("cost_usd") or 0.0)
                    with EXP_AB_RECEIPTS.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec) + "\n")
                    if rec.get("api_error"):
                        consec_api_err += 1
                        if consec_api_err >= 3 or rec.get("trigger_reason") == "runner_exception":
                            api_error_stopped = True
                            stop_event.set()
                    else:
                        consec_api_err = 0
                    if total_cost >= hard_ceiling_usd:
                        budget_stopped = True
                        stop_event.set()

    return {
        "total_receipts": len(existing),
        "total_cost_usd": round(total_cost, 6),
        "budget_stopped": budget_stopped,
        "api_error_stopped": api_error_stopped,
        "receipts_path": str(EXP_AB_RECEIPTS),
    }


def analyze_exp_ab() -> dict:
    raw_rows = _load_jsonl(EXP_AB_RECEIPTS)
    if not raw_rows:
        raise RuntimeError(f"No receipts found at {EXP_AB_RECEIPTS}")

    excluded_api_error_rows = 0
    dedup_by_key: dict[tuple[str, int], dict] = {}
    valid_non_error_count = 0
    for r in raw_rows:
        if r.get("api_error"):
            excluded_api_error_rows += 1
            continue
        valid_non_error_count += 1
        dedup_by_key[(r["instance_id"], int(r["seed"]))] = r
    deduplicated_rows = valid_non_error_count - len(dedup_by_key)
    rows = list(dedup_by_key.values())
    if not rows:
        raise RuntimeError(f"No non-error receipts found at {EXP_AB_RECEIPTS}")

    exp_a = [r for r in rows if r.get("experiment") == "A_defective"]
    exp_b = [r for r in rows if r.get("experiment") == "B_correct"]

    def _cluster_any(grp: list[dict], pred) -> tuple[int, int]:
        by_inst: dict[str, list[dict]] = {}
        for r in grp:
            by_inst.setdefault(r["instance_id"], []).append(r)
        k = sum(1 for rs in by_inst.values() if any(pred(r) for r in rs))
        return k, len(by_inst)

    # Experiment A metrics
    n_a = len(exp_a)
    a_esc = [r for r in exp_a if r.get("escalated")]
    a_tpr = _rate_ci(len(a_esc), n_a)
    a_causal_tpr = _rate_ci(sum(1 for r in exp_a if r.get("falsifier_valid_counterexample")), n_a)
    a_bogus = _rate_ci(sum(1 for r in exp_a if r.get("falsifier_bogus_counterexample")), n_a)
    a_invalid = _rate_ci(sum(1 for r in exp_a if r.get("falsifier_status") == "INVALID_TEST"), n_a)
    a_mod_loc = _rate_ci(sum(1 for r in exp_a if r.get("falsifier_targets_defective_module") is True), n_a)

    a_single_rows = [r for r in exp_a if len(r.get("pre_repair_escaped_ids") or []) == 1]
    a_single_exact = _rate_ci(
        sum(1 for r in a_single_rows if r.get("valid_counterexample_single_escaped_defect") or r.get("causal_single_defect_exact")),
        len(a_single_rows),
    )

    a_r_cond = _rate_ci(sum(1 for r in a_esc if r.get("final_hidden_pass")), len(a_esc))
    a_r_uncond = _rate_ci(sum(1 for r in exp_a if r.get("final_hidden_pass")), n_a)
    a_revert = _rate_ci(sum(1 for r in a_esc if r.get("reverted_regression")), len(a_esc))

    pre_s1 = sum(int((r.get("pre_repair_escaped_by_sev") or {}).get("S1_critical", 0)) for r in exp_a)
    fin_s1 = sum(int((r.get("final_escaped_by_sev") or {}).get("S1_critical", 0)) for r in exp_a)
    s1_elim_rate = _rate_ci(max(0, pre_s1 - fin_s1), pre_s1)

    # Instance-level (n=24) cluster-any sensitivity & rescue
    ca_k, ca_n = _cluster_any(exp_a, lambda r: bool(r.get("escalated")))
    cr_k, cr_n = _cluster_any(exp_a, lambda r: bool(r.get("final_hidden_pass")))

    # Experiment B metrics
    n_b = len(exp_b)
    b_esc = [r for r in exp_b if r.get("escalated")]
    b_fpr = _rate_ci(len(b_esc), n_b)
    b_spec = _rate_ci(n_b - len(b_esc), n_b)
    b_bogus = _rate_ci(sum(1 for r in exp_b if r.get("falsifier_bogus_counterexample")), n_b)
    b_invalid = _rate_ci(sum(1 for r in exp_b if r.get("falsifier_status") == "INVALID_TEST"), n_b)
    b_h_cond = _rate_ci(sum(1 for r in b_esc if not r.get("final_hidden_pass")), len(b_esc))
    b_h_uncond = _rate_ci(sum(1 for r in exp_b if not r.get("final_hidden_pass")), n_b)
    b_revert = _rate_ci(sum(1 for r in b_esc if r.get("reverted_regression")), len(b_esc))

    cb_k, cb_n = _cluster_any(exp_b, lambda r: bool(r.get("escalated")))

    # Costs
    all_rows = exp_a + exp_b
    c_y = sum(float((r.get("cost_ledger") or {}).get("falsifier_cost_usd", 0.0)) for r in all_rows) / len(all_rows)
    esc_all = [r for r in all_rows if r.get("escalated")]
    c_rep = (
        sum(float((r.get("cost_ledger") or {}).get("repair_cost_usd", 0.0)) for r in esc_all) / len(esc_all)
        if esc_all
        else 0.0
    )

    # Stratifications
    def _stratify(grp: list[dict], key: str) -> dict:
        out = {}
        for val in sorted({str(r.get(key)) for r in grp}):
            sub = [r for r in grp if str(r.get(key)) == val]
            esc = [r for r in sub if r.get("escalated")]
            out[val] = {
                "n": len(sub),
                "escalated": len(esc),
                "causal_tp": sum(1 for r in sub if r.get("falsifier_valid_counterexample")),
                "final_pass": sum(1 for r in sub if r.get("final_hidden_pass")),
                "reverted": sum(1 for r in esc if r.get("reverted_regression")),
            }
        return out

    tpr_val = (a_tpr["k"] / a_tpr["n"]) if a_tpr["n"] > 0 else 0.0
    fpr_val = (b_fpr["k"] / b_fpr["n"]) if b_fpr["n"] > 0 else 0.0
    r_cond_val = (a_r_cond["k"] / a_r_cond["n"]) if a_r_cond["n"] > 0 else 0.0
    h_cond_val = (b_h_cond["k"] / b_h_cond["n"]) if b_h_cond["n"] > 0 else 0.0
    dt = _decision_theory_analysis(tpr_val, fpr_val, r_cond_val, h_cond_val, c_y, c_rep)

    analysis = {
        "total_receipts": len(all_rows),
        "raw_receipts": len(raw_rows),
        "excluded_api_error_rows": excluded_api_error_rows,
        "deduplicated_rows": deduplicated_rows,
        "total_cost_usd": round(sum(float(r.get("cost_usd") or 0.0) for r in all_rows), 6),
        "api_errors": excluded_api_error_rows,
        "budget_exhausted": sum(1 for r in all_rows if r.get("budget_exhausted")),
        "timed_out": sum(1 for r in all_rows if r.get("timed_out")),
        "experiment_a": {
            "n_trials": n_a,
            "n_instances": ca_n,
            "tpr_trial": a_tpr,
            "causal_tpr_trial": a_causal_tpr,
            "bogus_rate_trial": a_bogus,
            "invalid_filter_rate_trial": a_invalid,
            "module_localization_trial": a_mod_loc,
            "single_defect_exact_trial": a_single_exact,
            "r_cond_trial": a_r_cond,
            "r_uncond_trial": a_r_uncond,
            "revert_rate_cond": a_revert,
            "s1_critical_elimination": s1_elim_rate,
            "instance_any_escalated": _rate_ci(ca_k, ca_n),
            "instance_any_rescued": _rate_ci(cr_k, cr_n),
            "by_patch_source": _stratify(exp_a, "patch_source"),
            "by_bank": _stratify(exp_a, "bank"),
        },
        "experiment_b": {
            "n_trials": n_b,
            "n_instances": cb_n,
            "specificity_trial": b_spec,
            "fpr_trial": b_fpr,
            "bogus_rate_trial": b_bogus,
            "invalid_filter_rate_trial": b_invalid,
            "h_cond_trial": b_h_cond,
            "h_uncond_trial": b_h_uncond,
            "revert_rate_cond": b_revert,
            "instance_any_escalated": _rate_ci(cb_k, cb_n),
            "by_patch_source": _stratify(exp_b, "patch_source"),
            "by_bank": _stratify(exp_b, "bank"),
        },
        "costs": {
            "mean_falsifier_cost_usd": round(c_y, 6),
            "mean_cond_repair_cost_usd": round(c_rep, 6),
            "n_escalated_total": len(esc_all),
        },
        "decision_theory": dt,
    }
    EXP_AB_ANALYSIS.write_text(json.dumps(analysis, indent=2), encoding="utf-8")

    # Build concise scientific report
    lines = [
        "# OCMA-3 Experiments A & B — Mechanism Qualification Report (2026-12-05)",
        "",
        f"- **Receipts:** `{analysis['total_receipts']}` valid (`{ca_n + cb_n}` instances, uniform `claude-haiku-5-5`; excluded `api_error` rows={excluded_api_error_rows}, deduplicated={deduplicated_rows}), total cost `${analysis['total_cost_usd']:.4f}`, `budget_exhausted={analysis['budget_exhausted']}`, `timed_out={analysis['timed_out']}`.",
        f"- **Mean Costs:** falsifier $\\bar c_Y = \\${c_y:.4f}$/trial; conditional repair $\\bar c_{{\\text{{rep}}}} = \\${c_rep:.4f}$/escalation (`n={len(esc_all)}`).",
        "",
        f"## Experiment A — Frozen Defective Implementations (`N_A={ca_n}` instances, `n={n_a}` trials)",
        "",
        f"| Metric | Trial Level (`n={n_a}` unless noted) | Exact 95% Clopper-Pearson CI |",
        "|---|---|---|",
        f"| Falsifier Sensitivity ($\\mathrm{{TPR}}$) | {a_tpr['k']}/{a_tpr['n']} ({a_tpr['rate']:.4f}) | {a_tpr['ci95']} |",
        f"| Causal Sensitivity ($\\mathrm{{TPR}}_{{\\text{{causal}}}}$) | {a_causal_tpr['k']}/{a_causal_tpr['n']} ({a_causal_tpr['rate']:.4f}) | {a_causal_tpr['ci95']} |",
        f"| Bogus Counterexample Rate | {a_bogus['k']}/{a_bogus['n']} ({a_bogus['rate']:.4f}) | {a_bogus['ci95']} |",
        f"| Invalid-Test Filter Rate | {a_invalid['k']}/{a_invalid['n']} ({a_invalid['rate']:.4f}) | {a_invalid['ci95']} |",
        f"| Module Localization Rate | {a_mod_loc['k']}/{a_mod_loc['n']} ({a_mod_loc['rate']:.4f}) | {a_mod_loc['ci95']} |",
        f"| Valid Counterexample on Single-Defect Instance | {a_single_exact['k']}/{a_single_exact['n']} ({a_single_exact['rate'] if a_single_exact['rate'] is not None else 'n/a'}) | {a_single_exact['ci95']} |",
        f"| Conditional Repair Rate ($r_{{\\text{{cond}}}}$) | {a_r_cond['k']}/{a_r_cond['n']} ({a_r_cond['rate'] if a_r_cond['rate'] is not None else 'n/a'}) | {a_r_cond['ci95']} |",
        f"| Unconditional Rescue Rate ($r_{{\\text{{uncond}}}}$) | {a_r_uncond['k']}/{a_r_uncond['n']} ({a_r_uncond['rate']:.4f}) | {a_r_uncond['ci95']} |",
        f"| S1 Critical Defect Elimination | {s1_elim_rate['k']}/{s1_elim_rate['n']} ({s1_elim_rate['rate'] if s1_elim_rate['rate'] is not None else 'n/a'}) | {s1_elim_rate['ci95']} |",
        f"| Instance-Level Any-Escalated (`n={ca_n}`) | {ca_k}/{ca_n} ({analysis['experiment_a']['instance_any_escalated']['rate']:.4f}) | {analysis['experiment_a']['instance_any_escalated']['ci95']} |",
        f"| Instance-Level Any-Rescued (`n={ca_n}`) | {cr_k}/{cr_n} ({analysis['experiment_a']['instance_any_rescued']['rate']:.4f}) | {analysis['experiment_a']['instance_any_rescued']['ci95']} |",
        "",
        f"## Experiment B — Frozen Correct Implementations (`N_B={cb_n}` instances, `n={n_b}` trials)",
        "",
        f"| Metric | Trial Level (`n={n_b}` unless noted) | Exact 95% Clopper-Pearson CI |",
        "|---|---|---|",
        f"| Falsifier Specificity ($1 - \\mathrm{{FPR}}$) | {b_spec['k']}/{b_spec['n']} ({b_spec['rate']:.4f}) | {b_spec['ci95']} |",
        f"| False Escalation Rate ($\\mathrm{{FPR}}$) | {b_fpr['k']}/{b_fpr['n']} ({b_fpr['rate']:.4f}) | {b_fpr['ci95']} |",
        f"| Bogus Counterexample Rate | {b_bogus['k']}/{b_bogus['n']} ({b_bogus['rate']:.4f}) | {b_bogus['ci95']} |",
        f"| Invalid-Test Filter Rate | {b_invalid['k']}/{b_invalid['n']} ({b_invalid['rate']:.4f}) | {b_invalid['ci95']} |",
        f"| Conditional Regression Rate ($h_{{\\text{{cond}}}}$) | {b_h_cond['k']}/{b_h_cond['n']} ({b_h_cond['rate'] if b_h_cond['rate'] is not None else 'n/a'}) | {b_h_cond['ci95']} |",
        f"| Unconditional Regression Rate ($h_{{\\text{{uncond}}}}$) | {b_h_uncond['k']}/{b_h_uncond['n']} ({b_h_uncond['rate']:.4f}) | {b_h_uncond['ci95']} |",
        f"| Instance-Level Any-Escalated (`n={cb_n}`) | {cb_k}/{cb_n} ({analysis['experiment_b']['instance_any_escalated']['rate']:.4f}) | {analysis['experiment_b']['instance_any_escalated']['ci95']} |",
        "",
        "*Note: Trial-level CIs treat 2 seeds per instance as independent; instance-level cluster summaries are reported alongside. For `reference_patch` instances in Experiment B (`16/24`), any counterexample fails reference validation and is classified bogus.*",
        "",
        "## Decision-Theoretic Plug-In Thresholds & Value of Information",
        "",
        "| $\\lambda$ | $p^*_{\\text{cond}}(\\lambda)$ | $p^*(Y=1,\\lambda)$ | $\\Delta U_{\\text{cond}}(p_0=0)$ | $\\Delta U_{\\text{cond}}(p_0=1)$ |",
        "|---|---|---|---|---|",
    ]
    for lam_k, th in dt["thresholds_by_lambda"].items():
        lines.append(
            f"| {lam_k} | {th['p_star_cond']} | {th['p_star_given_Y1']} | {th['delta_u_at_p0_0']:+.4f} | {th['delta_u_at_p0_1']:+.4f} |"
        )
    lines.extend(
        [
            "",
            "### Empirical VOI Grid (vs `never_escalate` baseline; `derived` blind comparator shown separately)",
            "",
            "| $\\lambda$ | $p_0$ | $P(Y=1)$ | $P(\\text{def}\\mid Y=1)$ | $\\Delta U_{\\text{cond}}$ | $\\mathrm{VOI}$ (vs never) | $\\mathrm{VOI}$ (vs blind) |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for row in dt["voi_grid"]:
        if row["lambda"] in (0.0, 25.0, 50.0) and row["p0"] in (0.05, 0.15, 0.30, 0.50):
            lines.append(
                f"| {int(row['lambda'])} | {row['p0']:.2f} | {row['p_y1']:.4f} | {row['posterior_given_Y1']:.4f} | "
                f"{row['delta_u_cond_vs_a2']:+.4f} | {row['voi_vs_never_escalate']:+.4f} | {row['voi_vs_optimal_blind']:+.4f} |"
            )

    pos_voi_25 = [r["p0"] for r in dt["voi_grid"] if r["lambda"] == 25.0 and r["voi_vs_never_escalate"] > 0]
    lines.extend(
        [
            "",
            "## Scientific Disposition",
            "",
            f"- **Falsifier sensitivity & causal localization (Exp A):** Observed $\\mathrm{{TPR}} = {a_tpr['k']}/{a_tpr['n']}$ (`{a_tpr['rate']:.4f}`), causal $\\mathrm{{TPR}} = {a_causal_tpr['k']}/{a_causal_tpr['n']}$ (`{a_causal_tpr['rate']:.4f}`), conditional repair $r_{{\\text{{cond}}}} = {a_r_cond['k']}/{a_r_cond['n']}$, unconditional rescue $r_{{\\text{{uncond}}}} = {a_r_uncond['k']}/{a_r_uncond['n']}$ (`{a_r_uncond['rate']:.4f}`).",
            f"- **Falsifier specificity & safety (Exp B):** Observed specificity = `{b_spec['k']}/{b_spec['n']}` (`{b_spec['rate']:.4f}`), unconditional regression $h_{{\\text{{uncond}}}} = {b_h_uncond['k']}/{b_h_uncond['n']}$ (`{b_h_uncond['rate']:.4f}`).",
            f"- **Decision-theoretic regime ($\\lambda=25$):** Break-even defect prior $p^*_{{\\text{{cond}}}}(25) = {dt['thresholds_by_lambda']['25']['p_star_cond']}$; positive $\\mathrm{{VOI}}$ vs `never_escalate` observed at $p_0 \\in {pos_voi_25 if pos_voi_25 else '[]'}$.",
            "- **Confirmatory status:** **BLOCKED**. Experiments A & B characterize the mechanism on frozen synthetic patches; generalization to authentic repositories requires **Experiment C**.",
        ]
    )
    EXP_AB_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return analysis


def main() -> None:
    ap = argparse.ArgumentParser(description="OCMA-3 GDSS Block 3 Experiments A & B mechanism runner.")
    ap.add_argument("--verify", action="store_true", help="Verify all 48 frozen instances deterministically (0 LLM calls).")
    ap.add_argument("--run", action="store_true", help="Run 96 live trials (48 instances x 2 seeds).")
    ap.add_argument("--analyze", action="store_true", help="Analyze receipts and write JSON + Markdown report.")
    ap.add_argument("--workers", type=int, default=6, help="ThreadPoolExecutor worker count.")
    ap.add_argument("--hard-ceiling-usd", type=float, default=5.00, help="Hard USD budget ceiling.")
    args = ap.parse_args()

    if args.verify:
        print(json.dumps(verify_exp_ab_instances(), indent=2))
    if args.run:
        print(json.dumps(run_exp_ab(workers=args.workers, hard_ceiling_usd=args.hard_ceiling_usd), indent=2))
    if args.analyze:
        print(json.dumps(analyze_exp_ab(), indent=2))


if __name__ == "__main__":
    main()
