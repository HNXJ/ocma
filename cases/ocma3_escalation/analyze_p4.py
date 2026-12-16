"""OCMA-3 Block P4: Per-factor W8, escalation-gate audit, and prospective confirmatory sizing."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random
from statistics import mean, stdev

import numpy as np
from scipy import stats as scipy_stats

from cases.ocma2_routing.gdss_b6_diagnostics import _exact_mcnemar_p, _mann_whitney_auc
from cases.ocma2_routing.w8_canonical import CANONICAL_FACTORS
from cases.ocma3_escalation.harness import ARMS

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECEIPTS = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_receipts.jsonl"
DEFAULT_AUDITOR_QUAL = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_qualification.json"
DEFAULT_JSON_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_prequalification_analysis.json"
DEFAULT_MD_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_prequalification_report_2026-12-04.md"

DEFAULT_V2_RECEIPTS = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_v2_receipts.jsonl"
DEFAULT_V2_AUDITOR_QUAL = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_v2_qualification.json"
DEFAULT_V2_JSON_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_v2_pilot_analysis.json"
DEFAULT_V2_MD_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_v2_pilot_report_2026-12-05.md"

DEFAULT_V3_RECEIPTS = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_v3_receipts.jsonl"
DEFAULT_V3_AUDITOR_QUAL = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_v3_qualification.json"
DEFAULT_V3_JSON_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_v3_pilot_analysis.json"
DEFAULT_V3_MD_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_v3_pilot_report_2026-12-05.md"

LAMBDA_GRID = (0.0, 10.0, 25.0, 50.0)


def _cluster_boot_ci(task_means: list[float], n_boot: int = 2000, seed: int = 20261208) -> list[float]:
    if not task_means:
        return [0.0, 0.0]
    rng = random.Random(seed)
    k = len(task_means)
    boots = sorted(mean(task_means[rng.randrange(k)] for _ in range(k)) for _ in range(n_boot))
    return [round(boots[int(0.025 * n_boot)], 4), round(boots[int(0.975 * n_boot)], 4)]


def _summarize_arm(rows: list[dict]) -> dict:
    n = len(rows)
    passes = sum(1 for r in rows if r["final_hidden_pass"])
    s1_esc = sum(int(r["final_escaped_by_sev"].get("S1_critical", 0)) for r in rows)
    s1_tot = sum(int(r["total_by_sev"].get("S1_critical", 0)) for r in rows)
    pl_esc = sum(sum(int(v) for v in r["final_escaped_by_sev"].values()) for r in rows)
    pl_tot = sum(sum(int(v) for v in r["total_by_sev"].values()) for r in rows)
    costs = [float(r["cost_usd"]) for r in rows]
    cost = sum(costs)
    pass_rate = passes / n if n else 0.0
    mean_cost = cost / n if n else 0.0
    cost_sd = stdev(costs) if len(costs) >= 2 else 0.0
    by_task: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        by_task[r["task_id"]].append(1.0 if r["final_hidden_pass"] else 0.0)
    ci = _cluster_boot_ci([mean(by_task[tid]) for tid in sorted(by_task)])
    utilities = {str(int(lam)): round(pass_rate - lam * mean_cost, 4) for lam in LAMBDA_GRID}
    failing = sorted(
        (
            {
                "task_id": r["task_id"],
                "seed": int(r["seed"]),
                "escaped_ids": list(r.get("final_escaped_ids") or []),
            }
            for r in rows
            if not r["final_hidden_pass"]
        ),
        key=lambda x: (x["task_id"], x["seed"]),
    )
    return {
        "n": n,
        "passes": passes,
        "pass_rate": round(pass_rate, 4),
        "pass_rate_ci95_cluster": ci,
        "s1_escapes": s1_esc,
        "s1_total": s1_tot,
        "der_s1": round(s1_esc / s1_tot, 4) if s1_tot else 0.0,
        "planted_escapes": pl_esc,
        "planted_total": pl_tot,
        "der_planted": round(pl_esc / pl_tot, 4) if pl_tot else 0.0,
        "total_cost_usd": round(cost, 6),
        "mean_cost_usd": round(mean_cost, 6),
        "cost_sd_usd": round(cost_sd, 6),
        "passes_per_usd": round(passes / cost, 2) if cost > 0 else 0.0,
        "net_utility_by_lambda": utilities,
        "failing_trials": failing,
    }


def _paired_table(by_arm_pair: dict[str, dict[tuple[str, int], dict]], arm_a: str, arm_b: str) -> dict:
    keys = sorted(by_arm_pair[arm_b].keys())
    pp = ab = ba = ff = 0
    for k in keys:
        pa = bool(by_arm_pair[arm_a][k]["final_hidden_pass"])
        pb = bool(by_arm_pair[arm_b][k]["final_hidden_pass"])
        if pa and pb:
            pp += 1
        elif pa and not pb:
            ab += 1
        elif not pa and pb:
            ba += 1
        else:
            ff += 1
    return {
        "n_pairs": len(keys),
        "both_pass": pp,
        "a_only_rescue": ab,
        "b_only_regression": ba,
        "both_fail": ff,
        "mcnemar_trial_p": round(_exact_mcnemar_p(ab, ba), 6),
    }


def _pre_post_transitions(rows: list[dict]) -> dict:
    pp = fp = pf = ff = 0
    for r in rows:
        pre = bool(r["pre_repair_hidden_pass"])
        fin = bool(r["final_hidden_pass"])
        if pre and fin:
            pp += 1
        elif (not pre) and fin:
            fp += 1
        elif pre and (not fin):
            pf += 1
        else:
            ff += 1
    return {"pass_to_pass": pp, "fail_to_pass_rescue": fp, "pass_to_fail_defect_intro": pf, "fail_to_fail": ff}


def _factor_eval(rows: list[dict], w8_key: str, pass_key: str, esc_key: str) -> dict:
    audited = [r for r in rows if r.get(w8_key) is not None]
    out: dict[str, dict] = {}
    for fn in list(CANONICAL_FACTORS) + ["w8_mean"]:
        vals: list[float] = []
        passes: list[bool] = []
        s1_flags: list[bool] = []
        for r in audited:
            w = r[w8_key]
            sc = w.get("w8_mean") if fn == "w8_mean" else ((w.get("factors") or {}).get(fn) or {}).get("score")
            if sc is not None:
                vals.append(float(sc))
                passes.append(bool(r[pass_key]))
                s1_flags.append(int(r[esc_key].get("S1_critical", 0)) > 0)
        n_non_null = len(vals)
        pass_vals = [v for v, y in zip(vals, passes) if y]
        fail_vals = [v for v, y in zip(vals, passes) if not y]
        auc_pass = _mann_whitney_auc(vals, passes)
        auc_s1 = _mann_whitney_auc([-v for v in vals], s1_flags)
        tp06 = sum(1 for v, y in zip(vals, passes) if v < 0.6 and not y)
        fp06 = sum(1 for v, y in zip(vals, passes) if v < 0.6 and y)
        fn06 = sum(1 for v, y in zip(vals, passes) if v >= 0.6 and not y)
        out[fn] = {
            "n_audited": len(audited),
            "n_non_null": n_non_null,
            "non_null_rate": round(n_non_null / len(audited), 4) if audited else 0.0,
            "mean_pass": round(mean(pass_vals), 4) if pass_vals else None,
            "mean_fail": round(mean(fail_vals), 4) if fail_vals else None,
            "roc_auc_predicts_pass": round(auc_pass, 4) if auc_pass is not None else None,
            "roc_auc_neg_predicts_s1": round(auc_s1, 4) if auc_s1 is not None else None,
            "lt_0_6_recall_fail": round(tp06 / (tp06 + fn06), 4) if (tp06 + fn06) else None,
            "lt_0_6_precision_fail": round(tp06 / (tp06 + fp06), 4) if (tp06 + fp06) else None,
        }
    return out


def _lognormal_samples(rng: np.random.Generator, mean_val: float, cv: float, shape: tuple[int, ...]) -> np.ndarray:
    if mean_val <= 0:
        return np.zeros(shape, dtype=float)
    sigma2 = math.log(1.0 + max(0.05, cv) ** 2)
    sigma = math.sqrt(sigma2)
    mu = math.log(mean_val) - 0.5 * sigma2
    return rng.lognormal(mean=mu, sigma=sigma, size=shape)


def _paired_one_sided_p(diffs_cluster: np.ndarray, margin: float = 0.0) -> np.ndarray:
    """One-sided paired t-test p-values across simulations for mean(diffs_cluster) > margin."""
    k = diffs_cluster.shape[1]
    m = diffs_cluster.mean(axis=1) - margin
    sd = diffs_cluster.std(axis=1, ddof=1)
    se = sd / math.sqrt(k)
    t_stat = np.where(se > 1e-12, m / np.maximum(se, 1e-12), np.where(m > 0.0, 1e6, 0.0))
    return scipy_stats.t.sf(t_stat, df=max(1, k - 1))


def _prospective_power_sim_m2(
    k_tasks: int,
    s_seeds: int,
    p_base: float,
    c_a2v: float,
    c_a2r: float,
    c_cond: float,
    cv_a2v: float,
    cv_a2r: float,
    cv_cond: float,
    lam0: float = 10.0,
    delta_s1_margin: float = 0.03,
    rho: float = 0.25,
    n_sim: int = 4000,
    seed: int = 20261209,
) -> dict:
    """Vectorized cluster-correlated MC for m=2 Holm-Bonferroni IUT (E_cond vs A2_verify, E_cond vs A2_retry)."""
    rng = np.random.default_rng(seed)

    def _sim(p_a2v: float, p_a2r: float, p_cond: float, s1_a2v: float, s1_a2r: float, s1_cond: float) -> tuple[float, float]:
        z_task = rng.standard_normal((n_sim, k_tasks, 1))
        sq_r = math.sqrt(rho)
        sq_1r = math.sqrt(1.0 - rho)
        za2v = sq_r * z_task + sq_1r * rng.standard_normal((n_sim, k_tasks, s_seeds))
        za2r = sq_r * z_task + sq_1r * rng.standard_normal((n_sim, k_tasks, s_seeds))
        zcon = sq_r * z_task + sq_1r * rng.standard_normal((n_sim, k_tasks, s_seeds))

        qa2v = (za2v < float(scipy_stats.norm.ppf(np.clip(p_a2v, 1e-4, 1 - 1e-4)))).astype(float)
        qa2r = (za2r < float(scipy_stats.norm.ppf(np.clip(p_a2r, 1e-4, 1 - 1e-4)))).astype(float)
        qcon = (zcon < float(scipy_stats.norm.ppf(np.clip(p_cond, 1e-4, 1 - 1e-4)))).astype(float)

        ca2v = _lognormal_samples(rng, c_a2v, cv_a2v, (n_sim, k_tasks, s_seeds))
        ca2r = _lognormal_samples(rng, c_a2r, cv_a2r, (n_sim, k_tasks, s_seeds))
        ccon = _lognormal_samples(rng, c_cond, cv_cond, (n_sim, k_tasks, s_seeds))

        ua2v = (qa2v - lam0 * ca2v).mean(axis=2)
        ua2r = (qa2r - lam0 * ca2r).mean(axis=2)
        ucon = (qcon - lam0 * ccon).mean(axis=2)

        p_u1 = _paired_one_sided_p(ucon - ua2v, margin=0.0)
        p_u2 = _paired_one_sided_p(ucon - ua2r, margin=0.0)

        # S1 escape indicator conditionally among failures (coupled with task factor)
        sa2v = ((1.0 - qa2v) * (rng.random((n_sim, k_tasks, s_seeds)) < s1_a2v)).mean(axis=2)
        sa2r = ((1.0 - qa2r) * (rng.random((n_sim, k_tasks, s_seeds)) < s1_a2r)).mean(axis=2)
        scon = ((1.0 - qcon) * (rng.random((n_sim, k_tasks, s_seeds)) < s1_cond)).mean(axis=2)

        # Noninferiority H0: E[s_cond - s_base] >= +delta_s1_margin -> reject if (s_base - s_cond) > -margin
        p_s1_1 = _paired_one_sided_p(sa2v - scon, margin=-delta_s1_margin)
        p_s1_2 = _paired_one_sided_p(sa2r - scon, margin=-delta_s1_margin)

        p_iut1 = np.maximum(p_u1, p_s1_1)
        p_iut2 = np.maximum(p_u2, p_s1_2)
        p_min = np.minimum(p_iut1, p_iut2)
        p_max = np.maximum(p_iut1, p_iut2)

        any_holm = float(np.mean(p_min <= 0.025))
        joint_holm = float(np.mean((p_min <= 0.025) & (p_max <= 0.05)))
        return round(any_holm, 4), round(joint_holm, 4)

    any12, joint12 = _sim(p_base, p_base, min(0.95, p_base + 0.12), 0.25, 0.25, 0.15)
    any15, joint15 = _sim(p_base, p_base, min(0.95, p_base + 0.15), 0.25, 0.25, 0.15)
    # Simultaneous utility boundary null: E[Q_cond - Q_base] = lam0 * (c_cond - c_base)
    p_cond_null_1 = min(0.99, max(0.01, p_base + lam0 * (c_cond - c_a2v)))
    p_cond_null_2 = min(0.99, max(0.01, p_base + lam0 * (c_cond - c_a2r)))
    p_cond_null = max(p_cond_null_1, p_cond_null_2)
    p_a2v_null = min(0.99, max(0.01, p_cond_null - lam0 * (c_cond - c_a2v)))
    p_a2r_null = min(0.99, max(0.01, p_cond_null - lam0 * (c_cond - c_a2r)))
    fwer_null, _ = _sim(p_a2v_null, p_a2r_null, p_cond_null, 0.20, 0.20, 0.20)
    return {
        "p_base": round(p_base, 4),
        "k_tasks": k_tasks,
        "s_seeds": s_seeds,
        "total_pairs_per_arm": k_tasks * s_seeds,
        "any_power_delta_p_plus_0_12": any12,
        "joint_power_delta_p_plus_0_12": joint12,
        "any_power_delta_p_plus_0_15": any15,
        "joint_power_delta_p_plus_0_15": joint15,
        "boundary_null_fwer_alpha05": fwer_null,
    }


def _f1_score(r: dict) -> float | None:
    sc = (((r.get("pre_repair_w8") or {}).get("factors") or {}).get("F1_acceptance_met") or {}).get("score")
    return float(sc) if sc is not None else None


def run_p4_analysis(
    receipts_path: Path = DEFAULT_RECEIPTS,
    auditor_qual_path: Path | None = DEFAULT_AUDITOR_QUAL,
    json_out: Path = DEFAULT_JSON_OUT,
    md_out: Path = DEFAULT_MD_OUT,
    bank: str = "v1",
) -> dict:
    receipts = [json.loads(ln) for ln in receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if auditor_qual_path is not None and auditor_qual_path.is_file():
        aud_qual = json.loads(auditor_qual_path.read_text(encoding="utf-8"))
        aud_status = "QUALIFIED" if aud_qual.get("meets_v2_gate") else "FAILED_GATE"
    else:
        aud_qual = {
            "specificity": None,
            "specificity_ci95": None,
            "sensitivity": None,
            "sensitivity_ci95": None,
            "untouched_helper_subset": {"specificity": None},
            "meets_v2_gate": False,
            "arm_leak_hits": None,
        }
        aud_status = "PENDING_ASSAY_SENSITIVITY"

    by_arm: dict[str, list[dict]] = defaultdict(list)
    by_arm_pair: dict[str, dict[tuple[str, int], dict]] = defaultdict(dict)
    for r in receipts:
        by_arm[r["arm"]].append(r)
        by_arm_pair[r["arm"]][(r["task_id"], int(r["seed"]))] = r

    arm_summary = {arm: _summarize_arm(by_arm[arm]) for arm in ARMS}
    a2_by_stratum = {
        st: _summarize_arm([r for r in by_arm["A2"] if r["stratum"] == st])
        for st in sorted({r["stratum"] for r in receipts})
    }
    a2_by_tier = {
        tr: _summarize_arm([r for r in by_arm["A2"] if r["tier"] == tr])
        for tr in sorted({r["tier"] for r in receipts})
    }

    paired = {
        "E_cond_vs_A2_verify": _paired_table(by_arm_pair, "E_cond", "A2_verify"),
        "E_cond_vs_A2_retry": _paired_table(by_arm_pair, "E_cond", "A2_retry"),
        "E_cond_vs_A2": _paired_table(by_arm_pair, "E_cond", "A2"),
        "A2_verify_vs_A2": _paired_table(by_arm_pair, "A2_verify", "A2"),
    }
    transitions = {
        "A2_verify": _pre_post_transitions(by_arm["A2_verify"]),
        "E_cond": _pre_post_transitions(by_arm["E_cond"]),
    }

    w8_factors = {
        "pre_repair_w8": _factor_eval(by_arm["E_cond"], "pre_repair_w8", "pre_repair_hidden_pass", "pre_repair_escaped_by_sev"),
        "post_repair_w8": _factor_eval(by_arm["E_cond"], "post_repair_w8", "final_hidden_pass", "final_escaped_by_sev"),
    }

    ec_rows = by_arm["E_cond"]
    pre_fails = [r for r in ec_rows if not r["pre_repair_hidden_pass"]]
    pre_passes = [r for r in ec_rows if r["pre_repair_hidden_pass"]]
    esc_on_fail = sum(1 for r in pre_fails if r["escalated"])
    no_esc_on_pass = sum(1 for r in pre_passes if not r["escalated"])
    false_esc_passes = [r for r in pre_passes if r["escalated"]]
    regress_on_pass = sum(1 for r in pre_passes if not r["final_hidden_pass"])
    false_esc_spend = sum(
        float(r["cost_ledger"]["critique_cost_usd"])
        + float(r["cost_ledger"]["repair_cost_usd"])
        + float(r["cost_ledger"]["post_audit_cost_usd"])
        for r in false_esc_passes
    )
    ec_total_spend = sum(float(r["cost_usd"]) for r in ec_rows)
    trig_sens = round(esc_on_fail / len(pre_fails), 4) if pre_fails else None
    eff_repair_on_fail = sum(1 for r in pre_fails if r["escalated"] and not r.get("critic_dismissed"))
    eff_repair_sens = round(eff_repair_on_fail / len(pre_fails), 4) if pre_fails else None
    trig_spec = round(no_esc_on_pass / len(pre_passes), 4) if pre_passes else None
    false_esc_cost_ratio = round(false_esc_spend / ec_total_spend, 4) if ec_total_spend > 0 else 0.0
    defect_intro_all = round(regress_on_pass / len(pre_passes), 4) if pre_passes else None
    defect_intro_cond = round(regress_on_pass / len(false_esc_passes), 4) if false_esc_passes else None
    cd_on_pass = sum(1 for r in pre_passes if r.get("critic_dismissed"))
    cd_on_fail = sum(1 for r in pre_fails if r.get("critic_dismissed"))
    rr_on_pass = sum(1 for r in pre_passes if r.get("reverted_regression"))
    rr_on_fail = sum(1 for r in pre_fails if r.get("reverted_regression"))

    trigger_gates = {
        "n_trials": len(ec_rows),
        "n_pre_repair_fail": len(pre_fails),
        "n_pre_repair_pass": len(pre_passes),
        "n_escalated_on_fail": esc_on_fail,
        "n_effective_repair_on_fail": eff_repair_on_fail,
        "n_not_escalated_on_pass": no_esc_on_pass,
        "n_falsely_escalated_pass": len(false_esc_passes),
        "n_regress_on_pass": regress_on_pass,
        "n_critic_dismissed": cd_on_pass + cd_on_fail,
        "n_critic_dismissed_on_pass": cd_on_pass,
        "n_critic_dismissed_on_fail": cd_on_fail,
        "n_reverted_regression": rr_on_pass + rr_on_fail,
        "n_reverted_regression_on_pass": rr_on_pass,
        "n_reverted_regression_on_fail": rr_on_fail,
        "false_escalation_spend_usd": round(false_esc_spend, 6),
        "e_cond_total_spend_usd": round(ec_total_spend, 6),
        "trigger_sensitivity": trig_sens,
        "effective_repair_sensitivity": eff_repair_sens,
        "trigger_sensitivity_unestimable": len(pre_fails) == 0,
        "trigger_specificity": trig_spec,
        "false_escalation_cost_ratio": false_esc_cost_ratio,
        "defect_introduction_rate_all_pass": defect_intro_all,
        "defect_introduction_rate_conditional": defect_intro_cond,
        "gates_passed": {
            "sensitivity_ge_0_70": (trig_sens is not None and trig_sens >= 0.70),
            "specificity_ge_0_80": (trig_spec is not None and trig_spec >= 0.80),
            "false_esc_cost_le_0_20": false_esc_cost_ratio <= 0.20,
            "defect_intro_le_0_03": (defect_intro_all is not None and defect_intro_all <= 0.03),
        },
    }

    exploratory_cf = {}
    for label, fn in (
        ("visible_verify_only", lambda r: not (r["pre_repair_local_ok"] and r["pre_repair_visible_verify_ok"])),
        ("visible_verify_plus_f1_lt_0_6", lambda r: (not (r["pre_repair_local_ok"] and r["pre_repair_visible_verify_ok"])) or (_f1_score(r) is not None and _f1_score(r) < 0.6)),
        ("visible_verify_plus_f1_lt_0_6_or_invalid", lambda r: (not (r["pre_repair_local_ok"] and r["pre_repair_visible_verify_ok"])) or (_f1_score(r) is not None and _f1_score(r) < 0.6) or ((r.get("pre_repair_w8") or {}).get("status") != "VALID")),
        ("visible_verify_plus_f1_lt_0_0", lambda r: (not (r["pre_repair_local_ok"] and r["pre_repair_visible_verify_ok"])) or (_f1_score(r) is not None and _f1_score(r) < 0.0)),
    ):
        tp = sum(1 for r in pre_fails if fn(r))
        tn = sum(1 for r in pre_passes if not fn(r))
        exploratory_cf[label] = {
            "sensitivity": round(tp / len(pre_fails), 4) if pre_fails else None,
            "specificity": round(tn / len(pre_passes), 4) if pre_passes else None,
        }

    p_a2v = arm_summary["A2_verify"]["pass_rate"]
    p_a2r = arm_summary["A2_retry"]["pass_rate"]
    c_a2v = arm_summary["A2_verify"]["mean_cost_usd"]
    c_a2r = arm_summary["A2_retry"]["mean_cost_usd"]
    c_ec = arm_summary["E_cond"]["mean_cost_usd"]
    cv_a2v = max(0.15, arm_summary["A2_verify"]["cost_sd_usd"] / c_a2v) if c_a2v > 0 else 0.25
    cv_a2r = max(0.15, arm_summary["A2_retry"]["cost_sd_usd"] / c_a2r) if c_a2r > 0 else 0.25
    cv_ec = max(0.15, arm_summary["E_cond"]["cost_sd_usd"] / c_ec) if c_ec > 0 else 0.25
    lam0 = 10.0

    a2_pass = arm_summary["A2"]["pass_rate"]
    max_arm_pass = max(arm_summary[arm]["pass_rate"] for arm in ARMS)
    saturated_baseline = p_a2v >= 0.90 or p_a2r >= 0.90
    collapsed_floor = max_arm_pass < 0.25
    assay_informative = a2_pass <= 0.70 and not collapsed_floor and not saturated_baseline
    if saturated_baseline:
        sizing_status = "UNESTIMABLE_SATURATED_BASELINE"
    elif collapsed_floor:
        sizing_status = "UNESTIMABLE_COLLAPSED_FLOOR"
    elif a2_pass > 0.70:
        sizing_status = "UNESTIMABLE_A2_ABOVE_0_70"
    else:
        sizing_status = "ESTIMABLE"

    empirical_sizing = (
        None
        if not assay_informative
        else [
            _prospective_power_sim_m2(k_t, 2, p_a2v, c_a2v, c_a2r, c_ec, cv_a2v, cv_a2r, cv_ec, lam0=lam0, n_sim=4000)
            for k_t in (72, 96, 120)
        ]
    )
    design_point_grid = [
        _prospective_power_sim_m2(k_t, 2, p_des, c_a2v, c_a2r, c_ec, cv_a2v, cv_a2r, cv_ec, lam0=lam0, n_sim=4000)
        for p_des in (0.55, 0.65, 0.70)
        for k_t in (72, 96, 120)
    ]

    all_gates_ok = (
        assay_informative
        and bool(aud_qual.get("meets_v2_gate"))
        and all(trigger_gates["gates_passed"].values())
    )
    verdict = "READY_FOR_CONFIRMATORY_BANK_AND_SEAL" if all_gates_ok else "REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL"
    is_legacy_r1 = any("timed_out" not in r for r in receipts)

    # 8-metric pilot acceptance scorecard
    sc_a2 = [r for r in by_arm["A2"] if r["stratum"] == "simple_control"]
    sc_ec = [r for r in ec_rows if r["stratum"] == "simple_control"]
    sc_ec_pass = [r for r in sc_ec if r["pre_repair_hidden_pass"]]
    hard_ec = [r for r in ec_rows if r["stratum"] != "simple_control"]
    hard_ec_pass = [r for r in hard_ec if r["pre_repair_hidden_pass"]]
    hard_by_arm = {
        arm: _summarize_arm([r for r in by_arm[arm] if r["stratum"] != "simple_control"])["pass_rate"]
        for arm in ARMS
        if any(r["stratum"] != "simple_control" for r in by_arm[arm])
    }
    max_hard_pass = max(hard_by_arm.values()) if hard_by_arm else 0.0
    min_hard_pass = min(hard_by_arm.values()) if hard_by_arm else 0.0
    pilot_scorecard = {
        "a2_overall": {
            "pass_rate": a2_pass,
            "ci95": arm_summary["A2"]["pass_rate_ci95_cluster"],
            "non_saturated_le_0_70": a2_pass <= 0.70,
        },
        "simple_controls": {
            "n_per_arm": len(sc_a2),
            "a2_pass_rate": round(sum(1 for r in sc_a2 if r["final_hidden_pass"]) / len(sc_a2), 4) if sc_a2 else None,
            "e_cond_pass_rate": round(sum(1 for r in sc_ec if r["final_hidden_pass"]) / len(sc_ec), 4) if sc_ec else None,
            "e_cond_unnecessary_escalation_rate": round(sum(1 for r in sc_ec_pass if r["escalated"]) / len(sc_ec_pass), 4) if sc_ec_pass else None,
        },
        "hard_tasks": {
            "pass_rate_by_arm": hard_by_arm,
            "max_arm_hard_pass_rate": max_hard_pass,
            "discrimination_span": round(max_hard_pass - min_hard_pass, 4) if hard_by_arm else 0.0,
            "non_floor_ge_0_25": max_hard_pass >= 0.25 if hard_by_arm else False,
        },
        "escalation_sensitivity": {
            "rate": trig_sens,
            "n_escalated_on_fail": esc_on_fail,
            "n_pre_repair_fail": len(pre_fails),
        },
        "escalation_specificity": {
            "overall": trig_spec,
            "simple_control": round(sum(1 for r in sc_ec_pass if not r["escalated"]) / len(sc_ec_pass), 4) if sc_ec_pass else None,
            "hard": round(sum(1 for r in hard_ec_pass if not r["escalated"]) / len(hard_ec_pass), 4) if hard_ec_pass else None,
        },
        "marginal_repair_utility": {
            arm: {
                "rescues": transitions[arm]["fail_to_pass_rescue"],
                "regressions": transitions[arm]["pass_to_fail_defect_intro"],
                "net_rescues": transitions[arm]["fail_to_pass_rescue"] - transitions[arm]["pass_to_fail_defect_intro"],
            }
            for arm in ("E_cond", "A2_verify")
        },
        "auditor_calibration": {
            "status": aud_status,
            "specificity": aud_qual.get("specificity"),
            "sensitivity": aud_qual.get("sensitivity"),
            "naive_control_sensitivity": (aud_qual.get("naive_control_subset") or {}).get("sensitivity"),
            "arm_leak_hits": aud_qual.get("arm_leak_hits"),
            "meets_v2_gate": bool(aud_qual.get("meets_v2_gate")),
        },
        "resource_efficiency": {
            "e_cond_passes_per_usd": arm_summary["E_cond"]["passes_per_usd"],
            "a2_retry_passes_per_usd": arm_summary["A2_retry"]["passes_per_usd"],
            "a2_verify_passes_per_usd": arm_summary["A2_verify"]["passes_per_usd"],
            "e_cond_u_lam10": arm_summary["E_cond"]["net_utility_by_lambda"]["10"],
            "delta_u_vs_a2_retry": round(arm_summary["E_cond"]["net_utility_by_lambda"]["10"] - arm_summary["A2_retry"]["net_utility_by_lambda"]["10"], 4),
            "delta_u_vs_a2_verify": round(arm_summary["E_cond"]["net_utility_by_lambda"]["10"] - arm_summary["A2_verify"]["net_utility_by_lambda"]["10"], 4),
            "e_cond_total_cost_usd": arm_summary["E_cond"]["total_cost_usd"],
        },
    }

    analysis = {
        "bank": bank,
        "total_receipts": len(receipts),
        "receipt_harness_generation": "r1_pre_f1_f2_fix" if is_legacy_r1 else "r2_fixed",
        "assay_sensitivity": {
            "A2_overall": arm_summary["A2"],
            "A2_by_stratum": a2_by_stratum,
            "A2_by_tier": a2_by_tier,
            "meets_non_saturation_target_le_0_70": a2_pass <= 0.70,
            "assay_sensitivity_informative": assay_informative,
        },
        "arm_summary": arm_summary,
        "paired_comparisons": paired,
        "pre_post_transitions": transitions,
        "w8_per_factor": w8_factors,
        "escalation_trigger_gates": trigger_gates,
        "exploratory_calibration_counterfactuals": exploratory_cf,
        "auditor_v2_q24_qualification": {
            "status": aud_status,
            **{
                k: aud_qual.get(k)
                for k in ("specificity", "specificity_ci95", "sensitivity", "sensitivity_ci95", "untouched_helper_subset", "meets_v2_gate", "arm_leak_hits")
            },
        },
        "prospective_confirmatory_sizing": {
            "frozen_lambda0_passes_per_usd": lam0,
            "frozen_a2_retry_k": 2,
            "frozen_a2_retry_mean_cost_usd": c_a2r,
            "m_family_holm": 2,
            "delta_s1_margin": 0.03,
            "empirical_pilot_sizing_status": sizing_status,
            "empirical_sizing_grid_s2": empirical_sizing,
            "design_point_sensitivity_grid_s2": design_point_grid,
        },
        "pilot_acceptance_scorecard": pilot_scorecard,
        "seal_readiness_verdict": verdict,
    }
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    md_out.write_text(_render_md(analysis), encoding="utf-8")
    return analysis


def _render_md(a: dict) -> str:
    bank_tag = a.get("bank", "v1")
    lines = [
        f"# OCMA-3 Prequalification Report (`Q24 {bank_tag}`, 2026-12-05)",
        "",
        f"- **Seal Readiness Verdict:** `{a['seal_readiness_verdict']}`",
        f"- **Receipts Analyzed:** `{a['total_receipts']}` (`Q24 {bank_tag}`, uniform `claude-haiku-5-5`).",
        f"- **Assay-Sensitivity (`A2` pass rate):** `{a['assay_sensitivity']['A2_overall']['pass_rate']:.4f}` (95% CI `{a['assay_sensitivity']['A2_overall']['pass_rate_ci95_cluster']}`; target `<= 0.70`: `{a['assay_sensitivity']['meets_non_saturation_target_le_0_70']}`).",
        "",
        "## 1. Four-Arm Prequalification Comparison",
        "",
        "| Arm | Pass/48 | Pass Rate (95% CI) | DER_S1 | Total Cost | Mean Cost | Passes/USD | U(λ=10) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in ARMS:
        m = a["arm_summary"][arm]
        lines.append(
            f"| {arm} | {m['passes']}/{m['n']} | {m['pass_rate']:.4f} {m['pass_rate_ci95_cluster']} | "
            f"{m['der_s1']:.4f} | ${m['total_cost_usd']:.4f} | ${m['mean_cost_usd']:.5f} | "
            f"{m['passes_per_usd']:.2f} | {m['net_utility_by_lambda']['10']:.4f} |"
        )
    for arm in ARMS:
        ft = a["arm_summary"][arm]["failing_trials"]
        if ft:
            desc = ", ".join(f"{x['task_id']} seed={x['seed']} escaped={x['escaped_ids']}" for x in ft)
            lines.append(f"- **Failing trials (`{arm}`):** {desc}.")

    lines += ["", "### Pre-Repair -> Post-Repair Transitions", "", "| Arm | Pass->Pass | Fail->Pass (Rescue) | Pass->Fail (Defect Intro) | Fail->Fail |", "|---|---:|---:|---:|---:|"]
    for arm, tr in a["pre_post_transitions"].items():
        lines.append(f"| {arm} | {tr['pass_to_pass']} | {tr['fail_to_pass_rescue']} | {tr['pass_to_fail_defect_intro']} | {tr['fail_to_fail']} |")

    lines += ["", "## 2. Per-Factor `W8` (`F1..F8`) Individual Evaluation (`E_cond`)", ""]
    if a.get("receipt_harness_generation") == "r1_pre_f1_f2_fix":
        lines += [
            "> **Note (`r1_pre_f1_f2_fix` receipts):** `p3_pilot_receipts.jsonl` contains `r1` receipts captured prior to the F-1/F-2/F-3 harness fixes; `E_cond` `W8` `F2`/`F6`/`F7` scores reflect `r1` untracked `verify/` and omitted `local_out` artifacts documented in `neon_p3_p4_method_review_r1_2026-12-04.md`. `A2` saturation (`48/48 = 1.0000`) is unaffected and still mandates `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL`. Live `r2` execution was blocked by Claude CLI `429 usage_limit_reached` (resets 5am CST) and should run on the recalibrated non-saturating bank.",
            "",
        ]
    lines += ["| Stage | Factor | Non-Null | Pass Mean | Fail Mean | ROC-AUC (Pass) | ROC-AUC (S1) |", "|---|---|---:|---:|---:|---:|---:|"]
    for stage in ("pre_repair_w8", "post_repair_w8"):
        for fn, fd in a["w8_per_factor"][stage].items():
            lines.append(
                f"| {stage} | {fn} | {fd['n_non_null']}/{fd['n_audited']} | {fd['mean_pass']} | {fd['mean_fail']} | "
                f"{fd['roc_auc_predicts_pass']} | {fd['roc_auc_neg_predicts_s1']} |"
            )

    tg = a["escalation_trigger_gates"]
    aq = a["auditor_v2_q24_qualification"]
    sens_str = (
        f"unestimable (`0/0` pre-repair failures due to saturation; gate `{tg['gates_passed']['sensitivity_ge_0_70']}`)"
        if tg["trigger_sensitivity"] is None
        else f"`{tg['trigger_sensitivity']:.4f}` (`{tg['n_escalated_on_fail']}/{tg['n_pre_repair_fail']}`, `{tg['gates_passed']['sensitivity_ge_0_70']}`)"
    )
    spec_str = (
        "unestimable (`0/0`)"
        if tg["trigger_specificity"] is None
        else f"`{tg['trigger_specificity']:.4f}` (`{tg['n_not_escalated_on_pass']}/{tg['n_pre_repair_pass']}`, `{tg['gates_passed']['specificity_ge_0_80']}`)"
    )
    di_all_str = "unestimable (`0/0`)" if tg["defect_introduction_rate_all_pass"] is None else f"`{tg['defect_introduction_rate_all_pass']:.4f}` (`{tg['n_regress_on_pass']}/{tg['n_pre_repair_pass']}`)"
    di_cond_str = "unestimable (`0/0`)" if tg["defect_introduction_rate_conditional"] is None else f"`{tg['defect_introduction_rate_conditional']:.4f}` (`{tg['n_regress_on_pass']}/{tg['n_falsely_escalated_pass']}`)"
    lines += [
        "",
        "## 3. Quantitative Escalation-Trigger Gates & Auditor v2 Qualification",
        "",
        f"- **Trigger sensitivity (`>= 0.70`):** {sens_str} (effective repair sensitivity excluding `critic_dismissed`: `{tg.get('effective_repair_sensitivity')}` `{tg.get('n_effective_repair_on_fail')}/{tg['n_pre_repair_fail']}`).",
        f"- **Trigger specificity (`>= 0.80`):** {spec_str}.",
        f"- **False-escalation cost ratio (`<= 0.20`, defined as incremental critique+repair+post-audit USD on passing pre-repair trials divided by total `E_cond` USD):** `{tg['false_escalation_cost_ratio']:.4f}` (`${tg['false_escalation_spend_usd']:.4f}/${tg['e_cond_total_spend_usd']:.4f}`, `{tg['gates_passed']['false_esc_cost_le_0_20']}`).",
        f"- **Defect-introduction rate (`<= 0.03` all pass):** {di_all_str} (`{tg['gates_passed']['defect_intro_le_0_03']}`; conditional on escalated passes: {di_cond_str}).",
        f"- **E_cond safety guards:** `critic_dismissed={tg.get('n_critic_dismissed', 0)}` (`on_pass={tg.get('n_critic_dismissed_on_pass', 0)}`, `on_fail={tg.get('n_critic_dismissed_on_fail', 0)}`), `reverted_regression={tg.get('n_reverted_regression', 0)}` (`on_pass={tg.get('n_reverted_regression_on_pass', 0)}`, `on_fail={tg.get('n_reverted_regression_on_fail', 0)}`).",
        f"- **Blinded Auditor v2 (`{a.get('bank', 'v1')}`):** `status={aq.get('status', 'QUALIFIED')}`, `spec={aq['specificity']}` (`{aq['specificity_ci95']}`), `sens={aq['sensitivity']}` (`{aq['sensitivity_ci95']}`), untouched-helper `spec={aq['untouched_helper_subset']['specificity']}`, `arm_leak_hits={aq['arm_leak_hits']}`, `meets_v2_gate={aq['meets_v2_gate']}`.",
        "",
        "## 4. Prospective Confirmatory Sizing (`m = 2` Holm-Bonferroni IUT, `λ0 = 10`)",
        "",
        f"- **Empirical Pilot Sizing Status:** `{a['prospective_confirmatory_sizing']['empirical_pilot_sizing_status']}` (`A2_verify={a['arm_summary']['A2_verify']['pass_rate']:.4f}`, `A2_retry={a['arm_summary']['A2_retry']['pass_rate']:.4f}`; empirical sizing requires recalibrated non-saturated baseline `<= 0.70`).",
        "",
    ]
    emp_grid = a["prospective_confirmatory_sizing"].get("empirical_sizing_grid_s2")
    if emp_grid:
        lines += [
            "### Empirical Pilot Sizing Table (`m = 2` Holm-Bonferroni IUT + `DER_S1 <= +0.03`, observed baseline)",
            "",
            "| Observed p_base | K Tasks | S Seeds | Pairs/Arm | Any Power (+0.12) | Joint Power (+0.12) | Joint Power (+0.15) | Boundary-Null FWER (α=0.05) |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for sg in emp_grid:
            lines.append(
                f"| {sg['p_base']:.2f} | {sg['k_tasks']} | {sg['s_seeds']} | {sg['total_pairs_per_arm']} | "
                f"{sg['any_power_delta_p_plus_0_12']:.4f} | {sg['joint_power_delta_p_plus_0_12']:.4f} | "
                f"{sg['joint_power_delta_p_plus_0_15']:.4f} | {sg['boundary_null_fwer_alpha05']:.4f} |"
            )
        lines.append("")
    lines += [
        "### Design-Point Sensitivity Table (`m = 2` Holm-Bonferroni IUT + `DER_S1 <= +0.03`, empirical cost CVs)",
        "",
        "| Design p_base | K Tasks | S Seeds | Pairs/Arm | Any Power (+0.12) | Joint Power (+0.12) | Joint Power (+0.15) | Boundary-Null FWER (α=0.05) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for sg in a["prospective_confirmatory_sizing"]["design_point_sensitivity_grid_s2"]:
        lines.append(
            f"| {sg['p_base']:.2f} | {sg['k_tasks']} | {sg['s_seeds']} | {sg['total_pairs_per_arm']} | "
            f"{sg['any_power_delta_p_plus_0_12']:.4f} | {sg['joint_power_delta_p_plus_0_12']:.4f} | "
            f"{sg['joint_power_delta_p_plus_0_15']:.4f} | {sg['boundary_null_fwer_alpha05']:.4f} |"
        )
    sc = a.get("pilot_acceptance_scorecard") or {}
    if sc.get("simple_controls", {}).get("n_per_arm", 0) > 0:
        lines += [
            "",
            "## 5. Pilot 8-Metric Acceptance Scorecard",
            "",
            "| Metric | Observed Value |",
            "|---|---|",
            f"| A2 overall | `{sc['a2_overall']['pass_rate']:.4f}` (`<= 0.70`: `{sc['a2_overall']['non_saturated_le_0_70']}`) |",
            f"| Simple controls (`n={sc['simple_controls']['n_per_arm']}`) | `A2={sc['simple_controls']['a2_pass_rate']}`, `E_cond={sc['simple_controls']['e_cond_pass_rate']}`, unnecessary escalation=`{sc['simple_controls']['e_cond_unnecessary_escalation_rate']}` |",
            f"| Hard tasks | `by_arm={sc['hard_tasks']['pass_rate_by_arm']}`, span=`{sc['hard_tasks']['discrimination_span']:.4f}`, non-floor=`{sc['hard_tasks']['non_floor_ge_0_25']}` |",
            f"| Escalation sensitivity | `{sc['escalation_sensitivity']['rate']}` (`{sc['escalation_sensitivity']['n_escalated_on_fail']}/{sc['escalation_sensitivity']['n_pre_repair_fail']}`) |",
            f"| Escalation specificity | overall=`{sc['escalation_specificity']['overall']}`, simple=`{sc['escalation_specificity']['simple_control']}`, hard=`{sc['escalation_specificity']['hard']}` |",
            f"| Marginal repair utility | `E_cond net={sc['marginal_repair_utility']['E_cond']['net_rescues']}` (`+{sc['marginal_repair_utility']['E_cond']['rescues']}/-{sc['marginal_repair_utility']['E_cond']['regressions']}`), `A2_verify net={sc['marginal_repair_utility']['A2_verify']['net_rescues']}` |",
            f"| Auditor calibration | `{sc['auditor_calibration']['status']}` (`spec={sc['auditor_calibration']['specificity']}`, `sens={sc['auditor_calibration']['sensitivity']}`, `meets_v2_gate={sc['auditor_calibration']['meets_v2_gate']}`) |",
            f"| Resource efficiency | `E_cond={sc['resource_efficiency']['e_cond_passes_per_usd']:.2f}/USD`, `ΔU(A2_retry)={sc['resource_efficiency']['delta_u_vs_a2_retry']:+.4f}`, `ΔU(A2_verify)={sc['resource_efficiency']['delta_u_vs_a2_verify']:+.4f}` |",
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Run OCMA-3 Block P4 prequalification analysis.")
    ap.add_argument("--bank", choices=("v1", "v2", "v3"), default="v1")
    ap.add_argument("--receipts", type=Path, default=None)
    ap.add_argument("--auditor-qual", type=Path, default=None)
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--md-out", type=Path, default=None)
    args = ap.parse_args()
    if args.bank == "v2":
        rec = args.receipts or DEFAULT_V2_RECEIPTS
        aud = args.auditor_qual or DEFAULT_V2_AUDITOR_QUAL
        jout = args.json_out or DEFAULT_V2_JSON_OUT
        mout = args.md_out or DEFAULT_V2_MD_OUT
        if jout.resolve() == DEFAULT_JSON_OUT.resolve() or mout.resolve() == DEFAULT_MD_OUT.resolve():
            raise ValueError("Refusing to overwrite Q24 v1 P4 analysis outputs when --bank v2")
    elif args.bank == "v3":
        rec = args.receipts or DEFAULT_V3_RECEIPTS
        aud = args.auditor_qual or DEFAULT_V3_AUDITOR_QUAL
        jout = args.json_out or DEFAULT_V3_JSON_OUT
        mout = args.md_out or DEFAULT_V3_MD_OUT
        if jout.resolve() in (DEFAULT_JSON_OUT.resolve(), DEFAULT_V2_JSON_OUT.resolve()) or mout.resolve() in (DEFAULT_MD_OUT.resolve(), DEFAULT_V2_MD_OUT.resolve()):
            raise ValueError("Refusing to overwrite Q24 v1/v2 P4 analysis outputs when --bank v3")
    else:
        rec = args.receipts or DEFAULT_RECEIPTS
        aud = args.auditor_qual or DEFAULT_AUDITOR_QUAL
        jout = args.json_out or DEFAULT_JSON_OUT
        mout = args.md_out or DEFAULT_MD_OUT
    res = run_p4_analysis(rec, aud, jout, mout, bank=args.bank)
    print(json.dumps({
        "bank": res["bank"],
        "total_receipts": res["total_receipts"],
        "a2_pass_rate": res["assay_sensitivity"]["A2_overall"]["pass_rate"],
        "assay_sensitivity_informative": res["assay_sensitivity"]["assay_sensitivity_informative"],
        "trigger_gates": res["escalation_trigger_gates"]["gates_passed"],
        "seal_readiness_verdict": res["seal_readiness_verdict"],
    }, indent=2))


if __name__ == "__main__":
    main()
