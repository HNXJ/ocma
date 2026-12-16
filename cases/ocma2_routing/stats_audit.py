"""Block B4: Statistical validity (permutation + BCa cluster CIs), Type-I/coverage validation, and power sizing."""
from __future__ import annotations

import argparse
import itertools
import json
import math
import random
from pathlib import Path
from statistics import NormalDist

NORM = NormalDist()
MIN_E_RATIO = 1.10
MAX_DER_NONINF_MARGIN = 0.03
MAX_S1_NONINF_MARGIN = 0.02

OCMA2_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("R1", "R_adapt", "A2"),
    ("R2", "R_adapt", "D0"),
    ("R3", "R_adapt", "D2*"),
)

OPTION1_PRIMARY_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("O1_Rcomp_vs_D2star", "R_comp", "D2*"),
    ("O1_Rast_vs_D2star", "R_ast", "D2*"),
)
OPTION1_EXTENDED_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("O1_Rcomp_vs_D2star", "R_comp", "D2*"),
    ("O1_Rast_vs_D2star", "R_ast", "D2*"),
    ("O1_Rcomp_vs_D0", "R_comp", "D0"),
    ("O1_Rast_vs_D0", "R_ast", "D0"),
)
OPTION_B_PRIMARY_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("O1_Rcomp_vs_D2star", "R_comp", "D2*"),
)
OPTION_B_SECONDARY_CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("O1_Rast_vs_D2star", "R_ast", "D2*"),
    ("O1_Rcomp_vs_D0", "R_comp", "D0"),
    ("O1_Rast_vs_D0", "R_ast", "D0"),
)
DEFAULT_PASS_NONINF_MARGIN = 0.08
DEFAULT_S1_SAFETY_MARGIN = 0.03


def _clamp_p(p: float) -> float:
    return min(1.0 - 1e-12, max(1e-12, p))


def paired_cluster_permutation_test(
    diffs: list[float],
    n_perm: int = 10000,
    seed: int = 0,
) -> dict:
    """Two-sided paired cluster sign-flip permutation test (exact for K <= 14, smoothed MC for K > 14)."""
    k = len(diffs)
    if k == 0:
        return {"k": 0, "obs_mean": 0.0, "p_two_sided": 1.0, "method": "empty", "resolution": 1.0}
    obs = abs(sum(diffs) / k)
    if k <= 14:
        total = 1 << k
        ge = 0
        for signs in itertools.product((-1.0, 1.0), repeat=k):
            m = abs(sum(s * d for s, d in zip(signs, diffs)) / k)
            if m >= obs - 1e-15:
                ge += 1
        return {
            "k": k,
            "obs_mean": round(sum(diffs) / k, 6),
            "p_two_sided": round(ge / total, 6),
            "method": "exact_sign_flip",
            "n_perms": total,
            "resolution": round(1.0 / total, 6),
        }
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_perm):
        s_sum = 0.0
        for d in diffs:
            s_sum += d if rng.getrandbits(1) else -d
        if abs(s_sum / k) >= obs - 1e-15:
            ge += 1
    return {
        "k": k,
        "obs_mean": round(sum(diffs) / k, 6),
        "p_two_sided": round((ge + 1) / (n_perm + 1), 6),
        "method": "mc_sign_flip_smoothed",
        "n_perms": n_perm,
        "resolution": round(1.0 / (n_perm + 1), 6),
    }


def _stat_from_cluster_rows(rows_a: list[dict], rows_b: list[dict], idx: list[int]) -> tuple[float, float, float]:
    ya = sum(rows_a[i]["pass_mean"] for i in idx)
    ca = sum(rows_a[i]["cost_mean"] for i in idx)
    yb = sum(rows_b[i]["pass_mean"] for i in idx)
    cb = sum(rows_b[i]["cost_mean"] for i in idx)
    ea = ya / ca if ca > 0 else 0.0
    eb = yb / cb if cb > 0 else 0.0
    log_e_ratio = math.log(ea / eb) if (ea > 0 and eb > 0) else 0.0

    ea_esc = sum(rows_a[i]["esc_mean"] for i in idx)
    ta_tot = sum(rows_a[i]["def_total"] for i in idx)
    eb_esc = sum(rows_b[i]["esc_mean"] for i in idx)
    tb_tot = sum(rows_b[i]["def_total"] for i in idx)
    der_diff = (ea_esc / ta_tot if ta_tot > 0 else 0.0) - (eb_esc / tb_tot if tb_tot > 0 else 0.0)

    s1a = sum(rows_a[i]["s1_esc_mean"] for i in idx)
    s1a_t = sum(rows_a[i]["s1_total"] for i in idx)
    s1b = sum(rows_b[i]["s1_esc_mean"] for i in idx)
    s1b_t = sum(rows_b[i]["s1_total"] for i in idx)
    s1_diff = (s1a / s1a_t if s1a_t > 0 else 0.0) - (s1b / s1b_t if s1b_t > 0 else 0.0)
    return log_e_ratio, der_diff, s1_diff


def bca_interval(
    boot_vals: list[float],
    theta_hat: float,
    jack_vals: list[float],
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Compute BCa (bias-corrected and accelerated) two-sided confidence interval."""
    s_boot = sorted(boot_vals)
    b_len = len(s_boot)
    if b_len == 0:
        return theta_hat, theta_hat
    prop_lt = sum(1 for x in s_boot if x < theta_hat) / b_len
    if prop_lt == 0.0 or prop_lt == 1.0:
        lo = s_boot[max(0, min(b_len - 1, int(math.floor((alpha / 2.0) * b_len))))]
        hi = s_boot[max(0, min(b_len - 1, int(math.ceil((1.0 - alpha / 2.0) * b_len) - 1)))]
        return lo, hi
    z0 = NORM.inv_cdf(_clamp_p(prop_lt))

    j_mean = sum(jack_vals) / len(jack_vals)
    diffs = [j_mean - jv for jv in jack_vals]
    denom = sum(d * d for d in diffs) ** 1.5
    acc = (sum(d * d * d for d in diffs) / (6.0 * denom)) if denom > 1e-15 else 0.0

    def _adj_q(a_tail: float) -> float:
        za = NORM.inv_cdf(_clamp_p(a_tail))
        den = 1.0 - acc * (z0 + za)
        if abs(den) < 1e-9:
            return a_tail
        return NORM.cdf(z0 + (z0 + za) / den)

    q_lo = _adj_q(alpha / 2.0)
    q_hi = _adj_q(1.0 - alpha / 2.0)
    i_lo = max(0, min(b_len - 1, int(math.floor(q_lo * b_len))))
    i_hi = max(0, min(b_len - 1, int(math.ceil(q_hi * b_len) - 1)))
    if i_lo > i_hi:
        i_lo, i_hi = i_hi, i_lo
    return s_boot[i_lo], s_boot[i_hi]


def evaluate_quality_constrained_verdict(
    e_ci_holm_low: float,
    e_ci_holm_high: float,
    p_holm_e: float,
    der_ci_holm_high: float,
    s1_ci_holm_high: float,
) -> str:
    """Quality-constrained verdict: cheap arm with excessive escaped defects loses strictly."""
    if der_ci_holm_high > MAX_DER_NONINF_MARGIN or s1_ci_holm_high > MAX_S1_NONINF_MARGIN:
        return "FALSIFIED_QUALITY"
    if e_ci_holm_low > MIN_E_RATIO and p_holm_e < 0.05:
        return "SUPPORTED"
    if e_ci_holm_high <= 1.0:
        return "FALSIFIED_EFFICIENCY"
    return "INCONCLUSIVE"


def holm_bonferroni(p_values: list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values matching original order."""
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adj = [0.0] * m
    prev = 0.0
    for r, (oi, p) in enumerate(indexed):
        prev = max(prev, min(1.0, (m - r) * p))
        adj[oi] = round(prev, 6)
    return adj


def analyze_paired_cluster_contrasts(
    cluster_map: dict[str, list[dict]],
    n_boot: int = 2000,
    n_perm: int = 10000,
    seed: int = 0,
) -> list[dict]:
    """Run paired task-cluster permutation tests + Holm-BCa intervals for OCMA-2 contrasts."""
    rng = random.Random(seed)
    prelim = []
    raw_ps = []
    for cid, arm_a, arm_b in OCMA2_CONTRASTS:
        rows_a = cluster_map[arm_a]
        rows_b = cluster_map[arm_b]
        k = len(rows_a)
        all_idx = list(range(k))
        pt_le, pt_der, pt_s1 = _stat_from_cluster_rows(rows_a, rows_b, all_idx)

        jack_le, jack_der, jack_s1 = [], [], []
        for drop in range(k):
            sub_idx = [i for i in all_idx if i != drop]
            le_j, der_j, s1_j = _stat_from_cluster_rows(rows_a, rows_b, sub_idx)
            jack_le.append(le_j)
            jack_der.append(der_j)
            jack_s1.append(s1_j)

        b_le, b_der, b_s1 = [], [], []
        for _ in range(n_boot):
            samp = [rng.randrange(k) for _ in range(k)]
            le_b, der_b, s1_b = _stat_from_cluster_rows(rows_a, rows_b, samp)
            b_le.append(le_b)
            b_der.append(der_b)
            b_s1.append(s1_b)

        unit_log_e = [
            math.log((ra["pass_mean"] / max(1e-9, ra["cost_mean"])) / (rb["pass_mean"] / max(1e-9, rb["cost_mean"])))
            if (ra["pass_mean"] > 0 and rb["pass_mean"] > 0)
            else 0.0
            for ra, rb in zip(rows_a, rows_b)
        ]
        perm_e = paired_cluster_permutation_test(unit_log_e, n_perm=n_perm, seed=seed + len(prelim))
        raw_ps.append(perm_e["p_two_sided"])
        prelim.append(
            {
                "contrast_id": cid,
                "pair": f"{arm_a} vs {arm_b}",
                "k_clusters": k,
                "e_ratio": round(math.exp(pt_le), 4),
                "der_diff": round(pt_der, 4),
                "s1_diff": round(pt_s1, 4),
                "perm_e": perm_e,
                "pt": (pt_le, pt_der, pt_s1),
                "jack": (jack_le, jack_der, jack_s1),
                "boot": (b_le, b_der, b_s1),
            }
        )

    holm_p = holm_bonferroni(raw_ps)
    ranks = sorted(range(len(raw_ps)), key=lambda i: raw_ps[i])
    rank_of = {idx: r for r, idx in enumerate(ranks)}
    m = len(OCMA2_CONTRASTS)
    out = []
    for i, item in enumerate(prelim):
        alpha_h = 0.05 / (m - rank_of[i])
        pt_le, pt_der, pt_s1 = item["pt"]
        j_le, j_der, j_s1 = item["jack"]
        b_le, b_der, b_s1 = item["boot"]
        le_lo, le_hi = bca_interval(b_le, pt_le, j_le, alpha=alpha_h)
        der_lo, der_hi = bca_interval(b_der, pt_der, j_der, alpha=alpha_h)
        s1_lo, s1_hi = bca_interval(b_s1, pt_s1, j_s1, alpha=alpha_h)
        verdict = evaluate_quality_constrained_verdict(
            math.exp(le_lo), math.exp(le_hi), holm_p[i], der_hi, s1_hi
        )
        out.append(
            {
                "contrast_id": item["contrast_id"],
                "pair": item["pair"],
                "k_clusters": item["k_clusters"],
                "e_ratio": item["e_ratio"],
                "ci95_holm_e_ratio": [round(math.exp(le_lo), 4), round(math.exp(le_hi), 4)],
                "p_perm_e": item["perm_e"]["p_two_sided"],
                "p_holm_e": holm_p[i],
                "perm_method": item["perm_e"]["method"],
                "perm_resolution": item["perm_e"]["resolution"],
                "der_diff": item["der_diff"],
                "ci95_holm_der_diff": [round(der_lo, 4), round(der_hi, 4)],
                "s1_diff": item["s1_diff"],
                "ci95_holm_s1_diff": [round(s1_lo, 4), round(s1_hi, 4)],
                "verdict": verdict,
            }
        )
    return out


def validate_inference_calibration(n_sim: int = 400, k_clusters: int = 24, seed: int = 0) -> dict:
    """Verify empirical Type-I error and 95% BCa coverage under sharp null over cluster-paired skew data."""
    rng = random.Random(seed)
    perm_reject = 0
    bca_cover = 0
    for sim in range(n_sim):
        # Symmetric mean-0 skewed mixture: e^Z1 - e^Z2 exchangeable around 0
        diffs = [math.exp(0.3 * rng.gauss(0.0, 1.0)) - math.exp(0.3 * rng.gauss(0.0, 1.0)) for _ in range(k_clusters)]
        p_res = paired_cluster_permutation_test(diffs, n_perm=500, seed=seed + sim)
        if p_res["p_two_sided"] < 0.05:
            perm_reject += 1

        pt = sum(diffs) / k_clusters
        jack = [sum(diffs[j] for j in range(k_clusters) if j != i) / (k_clusters - 1) for i in range(k_clusters)]
        boots = []
        for _ in range(400):
            s = [diffs[rng.randrange(k_clusters)] for _ in range(k_clusters)]
            boots.append(sum(s) / k_clusters)
        lo, hi = bca_interval(boots, pt, jack, alpha=0.05)
        if lo <= 0.0 <= hi:
            bca_cover += 1
    return {
        "n_sim": n_sim,
        "k_clusters": k_clusters,
        "nominal_alpha": 0.05,
        "empirical_perm_type1_error": round(perm_reject / n_sim, 4),
        "empirical_bca_95_coverage": round(bca_cover / n_sim, 4),
    }


def paired_cluster_noninferiority_test(
    diffs: list[float],
    margin: float = MAX_DER_NONINF_MARGIN,
    n_perm: int = 10000,
    seed: int = 0,
) -> dict:
    """One-sided shifted cluster permutation test: H0 mean(diffs) >= +margin vs H1 mean(diffs) < +margin."""
    k = len(diffs)
    if k == 0:
        return {"k": 0, "margin": margin, "obs_shifted_mean": 0.0, "p_one_sided": 1.0, "method": "empty", "resolution": 1.0}
    shifted = [d - margin for d in diffs]
    obs = sum(shifted) / k
    if k <= 14:
        total = 1 << k
        le = 0
        for signs in itertools.product((-1.0, 1.0), repeat=k):
            if sum(s * d for s, d in zip(signs, shifted)) / k <= obs + 1e-15:
                le += 1
        return {
            "k": k,
            "margin": margin,
            "obs_shifted_mean": round(obs, 6),
            "p_one_sided": round(le / total, 6),
            "method": "exact_shifted_sign_flip",
            "n_perms": total,
            "resolution": round(1.0 / total, 6),
        }
    rng = random.Random(seed)
    le = 0
    for _ in range(n_perm):
        s_sum = 0.0
        for d in shifted:
            s_sum += d if rng.getrandbits(1) else -d
        if (s_sum / k) <= obs + 1e-15:
            le += 1
    return {
        "k": k,
        "margin": margin,
        "obs_shifted_mean": round(obs, 6),
        "p_one_sided": round((le + 1) / (n_perm + 1), 6),
        "method": "mc_shifted_sign_flip_smoothed",
        "n_perms": n_perm,
        "resolution": round(1.0 / (n_perm + 1), 6),
    }


def compute_power_and_budget_sizing(ocma1_receipts_path: Path) -> dict:
    """Derive held-out task count K (multiple of 9) and B6 budget from OCMA-1 empirical variances."""
    rows = [json.loads(ln) for ln in ocma1_receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    by_task_arm: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        by_task_arm.setdefault((r["task_id"], r["arm"]), []).append(r)

    tasks = sorted({r["task_id"] for r in rows})
    der_diffs_d2_a2 = []
    der_diffs_d2_d0 = []
    arm_costs = {a: [] for a in ("A2", "D0", "D2")}
    for t in tasks:
        for a in ("A2", "D0", "D2"):
            sub = by_task_arm[(t, a)]
            arm_costs[a].append(sum(float(x["cost_usd"]) for x in sub) / len(sub))
        def _der(sub):
            esc = sum(sum(x["planted_defects_escaped_by_sev"].values()) for x in sub)
            tot = sum(sum(x["planted_defects_total_by_sev"].values()) for x in sub)
            return esc / tot if tot > 0 else 0.0
        der_diffs_d2_a2.append(_der(by_task_arm[(t, "D2")]) - _der(by_task_arm[(t, "A2")]))
        der_diffs_d2_d0.append(_der(by_task_arm[(t, "D2")]) - _der(by_task_arm[(t, "D0")]))

    def _sd(xs: list[float]) -> float:
        m = sum(xs) / len(xs)
        return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))

    sd_der = max(_sd(der_diffs_d2_a2), _sd(der_diffs_d2_d0))
    # Normal approx power for one-sided noninferiority (margin 0.03, Holm m=3 -> alpha=0.0167) and 80% power
    z_a = NORM.inv_cdf(1.0 - 0.05 / 3.0)
    z_b = NORM.inv_cdf(0.80)
    k_noninf_raw = math.ceil(((z_a + z_b) * sd_der / MAX_DER_NONINF_MARGIN) ** 2)
    sd_der_m10 = sd_der * math.sqrt(3.0 / 10.0)
    k_noninf_m10_003 = math.ceil(((z_a + z_b) * sd_der_m10 / 0.03) ** 2)
    k_noninf_m10_005 = math.ceil(((z_a + z_b) * sd_der_m10 / 0.05) ** 2)
    # Also compute log-efficiency SD across coupled/deep tasks (~0.35 conservative paired SD) for 25% improvement
    sd_log_e = 0.35
    k_eff_raw = math.ceil(((NORM.inv_cdf(1.0 - 0.025 / 3.0) + z_b) * sd_log_e / math.log(1.25)) ** 2)

    k_candidates = {}
    for k_val in (18, 27, 36, 45):
        ncp_der = (MAX_DER_NONINF_MARGIN * math.sqrt(k_val)) / sd_der - z_a
        pow_der = NORM.cdf(ncp_der)
        pow_m10_003 = NORM.cdf((0.03 * math.sqrt(k_val)) / sd_der_m10 - z_a)
        pow_m10_005 = NORM.cdf((0.05 * math.sqrt(k_val)) / sd_der_m10 - z_a)
        ncp_eff = (math.log(1.25) * math.sqrt(k_val)) / sd_log_e - NORM.inv_cdf(1.0 - 0.025 / 3.0)
        pow_eff = NORM.cdf(ncp_eff)
        # Project B6 cost: 4 arms (A2, D0, D2*, R_adapt) x 3 seeds x k_val tasks + blinded eval (~$0.018/bundle)
        mean_a2 = sum(arm_costs["A2"]) / len(arm_costs["A2"])
        mean_d0 = sum(arm_costs["D0"]) / len(arm_costs["D0"])
        mean_d2s = (sum(arm_costs["D2"]) / len(arm_costs["D2"])) * 1.35  # extra audit/repair buffer
        mean_radapt = (mean_a2 + mean_d2s) * 0.55
        exec_total = 3 * k_val * (mean_a2 + mean_d0 + mean_d2s + mean_radapt)
        eval_total = (4 * 3 * k_val + 2 * k_val) * 0.018  # Sonnet blinded + interleaved sentinels
        k_candidates[str(k_val)] = {
            "trials": 4 * 3 * k_val,
            "power_noninf_der_003": round(pow_der, 4),
            "power_noninf_m10_003": round(pow_m10_003, 4),
            "power_noninf_m10_005": round(pow_m10_005, 4),
            "power_eff_125x": round(pow_eff, 4),
            "projected_exec_usd": round(exec_total, 2),
            "projected_blinded_eval_usd": round(eval_total, 2),
            "projected_total_usd_with_margin": round((exec_total + eval_total) * 1.4, 2),
        }

    recommended_k = 27 if k_candidates["27"]["power_eff_125x"] >= 0.78 else 36
    return {
        "ocma1_empirical_sd_der_diff": round(sd_der, 4),
        "projected_m10_sd_der_diff": round(sd_der_m10, 4),
        "k_eff_80pct_raw": k_eff_raw,
        "k_noninf_80pct_raw": k_noninf_raw,
        "k_noninf_m10_003_80pct": k_noninf_m10_003,
        "k_noninf_m10_005_80pct": k_noninf_m10_005,
        "recommended_k": recommended_k,
        "power_table_by_k": k_candidates,
    }


def estimate_empirical_intratask_rho(ocma1_receipts_path: Path) -> dict:
    """Estimate empirical within-trial defect correlation rho from OCMA-1 M=3 defect escape counts."""
    rows = [json.loads(ln) for ln in ocma1_receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    out = {}
    for arm in ("A2", "D0", "D2"):
        sub = [r for r in rows if r["arm"] == arm]
        counts = [sum(r["planted_defects_escaped_by_sev"].values()) for r in sub]
        m = 3
        n = len(counts)
        p_hat = sum(counts) / (n * m)
        mean_s = sum(counts) / n
        var_s = sum((c - mean_s) ** 2 for c in counts) / (n - 1)
        var_binom = m * p_hat * (1.0 - p_hat)
        rho_hat = ((var_s / var_binom) - 1.0) / (m - 1) if var_binom > 0 else 0.0
        out[arm] = {
            "n_trials": n,
            "m_defects": m,
            "p_hat": round(p_hat, 4),
            "var_obs": round(var_s, 4),
            "var_binom": round(var_binom, 4),
            "rho_hat": round(max(0.0, rho_hat), 4),
        }
    return out


def simulate_correlated_joint_power(
    ocma1_receipts_path: Path,
    n_sim: int = 400,
    seed: int = 0,
) -> dict:
    """Estimate Holm-adjusted joint power P(L_RE > 1.10 and U_dDER < margin) under within-task rho."""
    emp = estimate_empirical_intratask_rho(ocma1_receipts_path)
    p_base = 0.13
    sd_log_e = 0.35
    mu_log_e = math.log(1.30)  # true 1.30x efficiency gain over D2*
    z_eff = NORM.inv_cdf(1.0 - 0.025 / 3.0)  # two-sided Holm m=3
    z_ni = NORM.inv_cdf(1.0 - 0.05 / 3.0)    # one-sided Holm m=3

    rng = random.Random(seed)
    grid = []
    # Use fast analytical + correlated Beta-Binomial cluster simulation
    for rho in (0.0, 0.16, 0.33):
        for m_def in (3, 8, 10):
            for k_tasks in (27, 36, 45, 54):
                for margin in (0.03, 0.05, 0.08):
                    # Within-trial Beta-Binomial variance inflation VIF = 1 + (M - 1) * rho
                    # Averaged over 3 seeds per task (with task-level correlation ~ 0.4):
                    vif = 1.0 + (m_def - 1) * rho
                    var_trial = p_base * (1.0 - p_base) * vif / m_def
                    # 3 seeds per task with task ICC ~0.4 -> Var(task mean) = var_trial * (1 + 2*0.4)/3
                    var_task_arm = var_trial * 0.6
                    sd_task_diff = math.sqrt(2.0 * var_task_arm)

                    marg_eff = 0
                    marg_ni = 0
                    joint = 0
                    se_e = sd_log_e / math.sqrt(k_tasks)
                    se_d = sd_task_diff / math.sqrt(k_tasks)
                    for _ in range(n_sim):
                        le_hat = rng.gauss(mu_log_e, se_e)
                        dd_hat = rng.gauss(0.0, se_d)
                        l_re = math.exp(le_hat - z_eff * se_e)
                        u_dd = dd_hat + z_ni * se_d
                        ok_e = l_re > MIN_E_RATIO
                        ok_d = u_dd < margin
                        marg_eff += int(ok_e)
                        marg_ni += int(ok_d)
                        joint += int(ok_e and ok_d)
                    grid.append(
                        {
                            "rho": rho,
                            "m_defects": m_def,
                            "k_tasks": k_tasks,
                            "margin": margin,
                            "sd_task_der_diff": round(sd_task_diff, 4),
                            "power_eff_marg": round(marg_eff / n_sim, 4),
                            "power_ni_marg": round(marg_ni / n_sim, 4),
                            "joint_power": round(joint / n_sim, 4),
                        }
                    )
    return {
        "empirical_ocma1_rho": emp,
        "n_sim": n_sim,
        "assumed_true_e_ratio": 1.30,
        "assumed_true_der_diff": 0.0,
        "grid": grid,
    }


def bca_one_sided_bound(
    boot_vals: list[float],
    theta_hat: float,
    jack_vals: list[float],
    alpha: float = 0.05,
    side: str = "lower",
) -> float:
    """Compute exact one-sided BCa lower or upper confidence bound at tail probability alpha."""
    s_boot = sorted(boot_vals)
    b_len = len(s_boot)
    if b_len == 0:
        return theta_hat
    tail_q = alpha if side == "lower" else (1.0 - alpha)
    prop_lt = sum(1 for x in s_boot if x < theta_hat) / b_len
    if prop_lt == 0.0 or prop_lt == 1.0:
        idx = int(math.floor(tail_q * b_len)) if side == "lower" else int(math.ceil(tail_q * b_len) - 1)
        return s_boot[max(0, min(b_len - 1, idx))]
    z0 = NORM.inv_cdf(_clamp_p(prop_lt))
    j_mean = sum(jack_vals) / len(jack_vals)
    diffs = [j_mean - jv for jv in jack_vals]
    denom = sum(d * d for d in diffs) ** 1.5
    acc = (sum(d * d * d for d in diffs) / (6.0 * denom)) if denom > 1e-15 else 0.0
    za = NORM.inv_cdf(_clamp_p(tail_q))
    den = 1.0 - acc * (z0 + za)
    q_adj = tail_q if abs(den) < 1e-9 else NORM.cdf(z0 + (z0 + za) / den)
    idx = int(math.floor(q_adj * b_len)) if side == "lower" else int(math.ceil(q_adj * b_len) - 1)
    return s_boot[max(0, min(b_len - 1, idx))]


def evaluate_option1_verdict(
    e_ci_holm_low: float,
    e_ci_holm_high: float,
    p_holm_e: float,
    pass_ci_holm_low: float,
    p_ni_pass: float,
    s1_ci_holm_high: float,
    p_ni_s1: float = 0.0,
    p_holm_iut: float | None = None,
    alpha_holm: float = 0.05,
    pass_noninf_margin: float = DEFAULT_PASS_NONINF_MARGIN,
    s1_safety_margin: float = DEFAULT_S1_SAFETY_MARGIN,
) -> str:
    """Option 1 IUT verdict: strict pass-rate NI + S1_critical safety + E_agg superiority."""
    if pass_ci_holm_low < -pass_noninf_margin or s1_ci_holm_high > s1_safety_margin:
        return "FALSIFIED_QUALITY"
    iut_ok = (p_holm_iut < 0.05) if p_holm_iut is not None else (
        p_holm_e < 0.05 and p_ni_pass < alpha_holm and p_ni_s1 < alpha_holm
    )
    if (
        iut_ok
        and e_ci_holm_low > MIN_E_RATIO
        and pass_ci_holm_low >= -pass_noninf_margin
        and s1_ci_holm_high <= s1_safety_margin
    ):
        return "SUPPORTED"
    if e_ci_holm_high <= 1.0:
        return "FALSIFIED_EFFICIENCY"
    return "INCONCLUSIVE"


def _option1_stats_from_cluster_rows(rows_a: list[dict], rows_b: list[dict], idx: list[int]) -> tuple[float, float, float, float]:
    ya = sum(rows_a[i]["pass_mean"] for i in idx)
    ca = sum(rows_a[i]["cost_mean"] for i in idx)
    yb = sum(rows_b[i]["pass_mean"] for i in idx)
    cb = sum(rows_b[i]["cost_mean"] for i in idx)
    ea = ya / ca if ca > 0 else 0.0
    eb = yb / cb if cb > 0 else 0.0
    log_e_ratio = math.log(ea / eb) if (ea > 0 and eb > 0) else 0.0

    k = len(idx)
    pass_diff = (ya - yb) / k if k > 0 else 0.0

    s1a = sum(rows_a[i]["s1_esc_mean"] for i in idx)
    s1a_t = sum(rows_a[i]["s1_total"] for i in idx)
    s1b = sum(rows_b[i]["s1_esc_mean"] for i in idx)
    s1b_t = sum(rows_b[i]["s1_total"] for i in idx)
    s1_diff = (s1a / s1a_t if s1a_t > 0 else 0.0) - (s1b / s1b_t if s1b_t > 0 else 0.0)

    ea_esc = sum(rows_a[i]["esc_mean"] for i in idx)
    ta_tot = sum(rows_a[i]["def_total"] for i in idx)
    eb_esc = sum(rows_b[i]["esc_mean"] for i in idx)
    tb_tot = sum(rows_b[i]["def_total"] for i in idx)
    der_diff = (ea_esc / ta_tot if ta_tot > 0 else 0.0) - (eb_esc / tb_tot if tb_tot > 0 else 0.0)
    return log_e_ratio, pass_diff, s1_diff, der_diff


def analyze_option1_cluster_contrasts(
    cluster_map: dict[str, list[dict]],
    contrasts: tuple[tuple[str, str, str], ...] = OPTION1_PRIMARY_CONTRASTS,
    pass_noninf_margin: float = DEFAULT_PASS_NONINF_MARGIN,
    s1_safety_margin: float = DEFAULT_S1_SAFETY_MARGIN,
    n_boot: int = 2000,
    n_perm: int = 10000,
    seed: int = 0,
) -> list[dict]:
    """Run Option 1 ratio-of-totals cluster permutation tests + IUT Holm + one-sided BCa bounds."""
    rng = random.Random(seed)
    prelim = []
    m = len(contrasts)
    alpha_ci = 0.05 / max(1, m)

    # Assay-sensitivity check vs A2 when A2 is present in cluster_map
    a2_rows = cluster_map.get("A2")
    a2_pass = (sum(r["pass_mean"] for r in a2_rows) / len(a2_rows)) if a2_rows else None
    a2_s1 = (
        sum(r["s1_esc_mean"] for r in a2_rows) / max(1e-9, sum(r["s1_total"] for r in a2_rows))
        if a2_rows
        else None
    )

    for cid, arm_a, arm_b in contrasts:
        rows_a = cluster_map[arm_a]
        rows_b = cluster_map[arm_b]
        k = len(rows_a)
        all_idx = list(range(k))
        pt_le, pt_pass, pt_s1, pt_der = _option1_stats_from_cluster_rows(rows_a, rows_b, all_idx)
        pt_s1_a = sum(r["s1_esc_mean"] for r in rows_a) / max(1e-9, sum(r["s1_total"] for r in rows_a))
        pt_s1_b = sum(r["s1_esc_mean"] for r in rows_b) / max(1e-9, sum(r["s1_total"] for r in rows_b))

        jack_le, jack_pass, jack_s1, jack_der = [], [], [], []
        jack_s1_a, jack_s1_b = [], []
        psi_e, psi_s1 = [], []
        for drop in range(k):
            sub_idx = [i for i in all_idx if i != drop]
            le_j, p_j, s1_j, der_j = _option1_stats_from_cluster_rows(rows_a, rows_b, sub_idx)
            jack_le.append(le_j)
            jack_pass.append(p_j)
            jack_s1.append(s1_j)
            jack_der.append(der_j)
            jack_s1_a.append(sum(rows_a[i]["s1_esc_mean"] for i in sub_idx) / max(1e-9, sum(rows_a[i]["s1_total"] for i in sub_idx)))
            jack_s1_b.append(sum(rows_b[i]["s1_esc_mean"] for i in sub_idx) / max(1e-9, sum(rows_b[i]["s1_total"] for i in sub_idx)))
            psi_e.append(k * pt_le - (k - 1) * le_j)
            psi_s1.append(k * pt_s1 - (k - 1) * s1_j)

        b_le, b_pass, b_s1, b_der = [], [], [], []
        b_s1_a, b_s1_b = [], []
        for _ in range(n_boot):
            samp = [rng.randrange(k) for _ in range(k)]
            le_b, p_b, s1_b, der_b = _option1_stats_from_cluster_rows(rows_a, rows_b, samp)
            b_le.append(le_b)
            b_pass.append(p_b)
            b_s1.append(s1_b)
            b_der.append(der_b)
            b_s1_a.append(sum(rows_a[i]["s1_esc_mean"] for i in samp) / max(1e-9, sum(rows_a[i]["s1_total"] for i in samp)))
            b_s1_b.append(sum(rows_b[i]["s1_esc_mean"] for i in samp) / max(1e-9, sum(rows_b[i]["s1_total"] for i in samp)))

        # One-sided ratio-of-totals efficiency test: H0 log(R_E) <= log(1.10) vs H1 > log(1.10)
        perm_e = paired_cluster_noninferiority_test([-pe for pe in psi_e], margin=-math.log(MIN_E_RATIO), n_perm=n_perm, seed=seed + len(prelim))
        neg_pass_diffs = [rb["pass_mean"] - ra["pass_mean"] for ra, rb in zip(rows_a, rows_b)]
        perm_ni_pass = paired_cluster_noninferiority_test(neg_pass_diffs, margin=pass_noninf_margin, n_perm=n_perm, seed=seed + 100 + len(prelim))
        perm_ni_s1 = paired_cluster_noninferiority_test(psi_s1, margin=s1_safety_margin, n_perm=n_perm, seed=seed + 200 + len(prelim))
        # Sparse right-skewed discrete S1 boundary-null score guard
        s1_diffs = [
            (ra["s1_esc_mean"] / max(1e-9, ra["s1_total"])) - (rb["s1_esc_mean"] / max(1e-9, rb["s1_total"]))
            for ra, rb in zip(rows_a, rows_b)
        ]
        mean_s1_d = sum(s1_diffs) / max(1, k)
        var_obs = sum((x - mean_s1_d) ** 2 for x in s1_diffs) / max(1, k - 1) if k > 1 else 0.0
        var_floor = max(0.0, s1_safety_margin * (0.5 - s1_safety_margin))
        se_s1_guard = math.sqrt(max(var_obs, var_floor) / max(1, k))
        p_score_s1 = _clamp_p(NORM.cdf((pt_s1 - s1_safety_margin) / max(1e-12, se_s1_guard)))
        p_ni_s1_guarded = max(perm_ni_s1["p_one_sided"], p_score_s1)
        p_iut = max(perm_e["p_one_sided"], perm_ni_pass["p_one_sided"], p_ni_s1_guarded)

        assay_warning = False
        if a2_pass is not None and a2_s1 is not None:
            ref_pass = sum(r["pass_mean"] for r in rows_b) / k
            ref_s1 = sum(r["s1_esc_mean"] for r in rows_b) / max(1e-9, sum(r["s1_total"] for r in rows_b))
            a2_within_ni = (a2_pass >= ref_pass - pass_noninf_margin) and (a2_s1 <= ref_s1 + s1_safety_margin)
            if ref_pass <= a2_pass or ref_s1 >= a2_s1 or a2_within_ni:
                assay_warning = True

        prelim.append(
            {
                "contrast_id": cid,
                "pair": f"{arm_a} vs {arm_b}",
                "k_clusters": k,
                "e_ratio": round(math.exp(pt_le), 4),
                "pass_diff": round(pt_pass, 4),
                "s1_diff": round(pt_s1, 4),
                "der_diff_diag": round(pt_der, 4),
                "p_e_one_sided": perm_e["p_one_sided"],
                "p_ni_pass_one_sided": perm_ni_pass["p_one_sided"],
                "p_ni_s1_one_sided": round(p_ni_s1_guarded, 6),
                "p_iut_raw": p_iut,
                "assay_sensitivity_warning": assay_warning,
                "pt": (pt_le, pt_pass, pt_s1, pt_der),
                "jack": (jack_le, jack_pass, jack_s1, jack_der),
                "boot": (b_le, b_pass, b_s1, b_der),
                "s1_abs_a": (pt_s1_a, jack_s1_a, b_s1_a),
                "s1_abs_b": (pt_s1_b, jack_s1_b, b_s1_b),
                "s1_hi_score": pt_s1 + NORM.inv_cdf(1.0 - alpha_ci) * se_s1_guard,
            }
        )

    holm_iut = holm_bonferroni([item["p_iut_raw"] for item in prelim])
    out = []
    for i, item in enumerate(prelim):
        pt_le, pt_pass, pt_s1, pt_der = item["pt"]
        j_le, j_pass, j_s1, j_der = item["jack"]
        b_le, b_pass, b_s1, b_der = item["boot"]
        pt_s1_a, j_s1_a, b_s1_a = item["s1_abs_a"]
        pt_s1_b, j_s1_b, b_s1_b = item["s1_abs_b"]
        le_lo = bca_one_sided_bound(b_le, pt_le, j_le, alpha=alpha_ci, side="lower")
        le_hi = bca_one_sided_bound(b_le, pt_le, j_le, alpha=alpha_ci, side="upper")
        p_lo = bca_one_sided_bound(b_pass, pt_pass, j_pass, alpha=alpha_ci, side="lower")
        s1_hi = max(bca_one_sided_bound(b_s1, pt_s1, j_s1, alpha=alpha_ci, side="upper"), item["s1_hi_score"])
        s1_a_lo, s1_a_hi = bca_interval(b_s1_a, pt_s1_a, j_s1_a, alpha=0.05)
        s1_b_lo, s1_b_hi = bca_interval(b_s1_b, pt_s1_b, j_s1_b, alpha=0.05)
        der_lo, der_hi = bca_interval(b_der, pt_der, j_der, alpha=0.05)
        verdict = evaluate_option1_verdict(
            e_ci_holm_low=math.exp(le_lo),
            e_ci_holm_high=math.exp(le_hi),
            p_holm_e=item["p_e_one_sided"],
            pass_ci_holm_low=p_lo,
            p_ni_pass=item["p_ni_pass_one_sided"],
            s1_ci_holm_high=s1_hi,
            p_ni_s1=item["p_ni_s1_one_sided"],
            p_holm_iut=holm_iut[i],
            alpha_holm=alpha_ci,
            pass_noninf_margin=pass_noninf_margin,
            s1_safety_margin=s1_safety_margin,
        )
        out.append(
            {
                "contrast_id": item["contrast_id"],
                "pair": item["pair"],
                "k_clusters": item["k_clusters"],
                "e_ratio": item["e_ratio"],
                "e_ratio_lower_one_sided": round(math.exp(le_lo), 4),
                "p_e_one_sided": item["p_e_one_sided"],
                "pass_diff": item["pass_diff"],
                "pass_diff_lower_one_sided": round(p_lo, 4),
                "p_ni_pass_one_sided": item["p_ni_pass_one_sided"],
                "s1_diff": item["s1_diff"],
                "s1_diff_upper_one_sided": round(s1_hi, 4),
                "s1_abs_arm_a": round(pt_s1_a, 4),
                "ci95_s1_abs_arm_a": [round(s1_a_lo, 4), round(s1_a_hi, 4)],
                "s1_abs_arm_b": round(pt_s1_b, 4),
                "ci95_s1_abs_arm_b": [round(s1_b_lo, 4), round(s1_b_hi, 4)],
                "p_ni_s1_one_sided": item["p_ni_s1_one_sided"],
                "p_iut_raw": round(item["p_iut_raw"], 6),
                "p_holm_iut": holm_iut[i],
                "assay_sensitivity_warning": item["assay_sensitivity_warning"],
                "der_diff_diag": item["der_diff_diag"],
                "ci95_der_diff_diag": [round(der_lo, 4), round(der_hi, 4)],
                "verdict": verdict,
            }
        )
    return out


def analyze_option_b_confirmatory(
    cluster_map: dict[str, list[dict]],
    pass_noninf_margin: float = DEFAULT_PASS_NONINF_MARGIN,
    s1_safety_margin: float = DEFAULT_S1_SAFETY_MARGIN,
    n_boot: int = 2000,
    n_perm: int = 10000,
    seed: int = 0,
) -> dict:
    """Locked Option B confirmatory analysis: sole m=1 primary R_comp vs D2*, plus secondary contrasts."""
    primary = analyze_option1_cluster_contrasts(
        cluster_map,
        contrasts=OPTION_B_PRIMARY_CONTRASTS,
        pass_noninf_margin=pass_noninf_margin,
        s1_safety_margin=s1_safety_margin,
        n_boot=n_boot,
        n_perm=n_perm,
        seed=seed,
    )
    sec_contrasts = tuple(c for c in OPTION_B_SECONDARY_CONTRASTS if c[1] in cluster_map and c[2] in cluster_map)
    secondary = (
        analyze_option1_cluster_contrasts(
            cluster_map,
            contrasts=sec_contrasts,
            pass_noninf_margin=pass_noninf_margin,
            s1_safety_margin=s1_safety_margin,
            n_boot=n_boot,
            n_perm=n_perm,
            seed=seed + 1000,
        )
        if sec_contrasts
        else []
    )
    return {
        "design": {
            "option": "Option_B",
            "m_family": 1,
            "alpha_ci": 0.05,
            "delta_p": pass_noninf_margin,
            "delta_S1": s1_safety_margin,
        },
        "primary": primary,
        "secondary_non_confirmatory": secondary,
    }


def validate_option1_calibration(
    n_sim: int = 400,
    k_clusters: int = 36,
    pass_noninf_margin: float = DEFAULT_PASS_NONINF_MARGIN,
    seed: int = 0,
) -> dict:
    """Verify boundary-null Type-I error (Delta p = -margin) for Option 1 pass-rate NI test and BCa coverage."""
    rng = random.Random(seed)
    ni_reject = 0
    bca_cover = 0
    for sim in range(n_sim):
        # Symmetric mean = -pass_noninf_margin discrete-like cluster diffs in [-1, 1]
        diffs = [-pass_noninf_margin + rng.gauss(0.0, 0.25) for _ in range(k_clusters)]
        neg_diffs = [-d for d in diffs]
        ni_res = paired_cluster_noninferiority_test(neg_diffs, margin=pass_noninf_margin, n_perm=500, seed=seed + sim)
        if ni_res["p_one_sided"] < 0.05:
            ni_reject += 1

        pt = sum(diffs) / k_clusters
        jack = [sum(diffs[j] for j in range(k_clusters) if j != i) / (k_clusters - 1) for i in range(k_clusters)]
        boots = [sum(diffs[rng.randrange(k_clusters)] for _ in range(k_clusters)) / k_clusters for _ in range(400)]
        lo = bca_one_sided_bound(boots, pt, jack, alpha=0.05, side="lower")
        if lo <= -pass_noninf_margin:
            bca_cover += 1
    return {
        "n_sim": n_sim,
        "k_clusters": k_clusters,
        "pass_noninf_margin": pass_noninf_margin,
        "nominal_alpha": 0.05,
        "empirical_ni_boundary_type1_error": round(ni_reject / n_sim, 4),
        "empirical_one_sided_bca_95_coverage": round(bca_cover / n_sim, 4),
    }


def validate_option_b_skewed_s1_calibration(
    n_sim: int = 400,
    k_clusters: int = 108,
    s1_margin: float = DEFAULT_S1_SAFETY_MARGIN,
    p_pos: float = 0.06,
    seed: int = 0,
) -> dict:
    """Verify boundary-null Type-I error on sparse right-skewed discrete S1 diffs (E[d] = +0.03)."""
    rng = random.Random(seed)
    z_alpha = NORM.inv_cdf(0.95)
    var_floor = max(0.0, s1_margin * (0.5 - s1_margin))
    unguarded_perm_rej = 0
    guarded_p_rej = 0
    guarded_conj_rej = 0

    for sim in range(n_sim):
        diffs = [0.5 if rng.random() < p_pos else 0.0 for _ in range(k_clusters)]
        pt = sum(diffs) / k_clusters
        perm_res = paired_cluster_noninferiority_test(diffs, margin=s1_margin, n_perm=400, seed=seed + sim)
        if perm_res["p_one_sided"] < 0.05:
            unguarded_perm_rej += 1

        var_obs = sum((x - pt) ** 2 for x in diffs) / max(1, k_clusters - 1)
        se_guard = math.sqrt(max(var_obs, var_floor) / k_clusters)
        p_score = _clamp_p(NORM.cdf((pt - s1_margin) / max(1e-12, se_guard)))
        p_guarded = max(perm_res["p_one_sided"], p_score)
        s1_hi_score = pt + z_alpha * se_guard

        jack = [sum(diffs[j] for j in range(k_clusters) if j != i) / (k_clusters - 1) for i in range(k_clusters)]
        boots = [sum(diffs[rng.randrange(k_clusters)] for _ in range(k_clusters)) / k_clusters for _ in range(250)]
        s1_hi_bca = bca_one_sided_bound(boots, pt, jack, alpha=0.05, side="upper")
        s1_hi = max(s1_hi_bca, s1_hi_score)

        if p_guarded < 0.05:
            guarded_p_rej += 1
        if p_guarded < 0.05 and s1_hi <= s1_margin:
            guarded_conj_rej += 1

    return {
        "n_sim": n_sim,
        "k_clusters": k_clusters,
        "s1_margin": s1_margin,
        "p_pos": p_pos,
        "nominal_alpha": 0.05,
        "unguarded_signflip_type1_error": round(unguarded_perm_rej / n_sim, 4),
        "guarded_p_type1_error": round(guarded_p_rej / n_sim, 4),
        "guarded_conjunction_type1_error": round(guarded_conj_rej / n_sim, 4),
    }


def _cholesky_3x3(cov: list[list[float]]) -> list[list[float]]:
    """Compute lower-triangular Cholesky factor of 3x3 positive semi-definite matrix."""
    l = [[0.0, 0.0, 0.0] for _ in range(3)]
    for i in range(3):
        for j in range(i + 1):
            s = cov[i][j] - sum(l[i][k] * l[j][k] for k in range(j))
            if i == j:
                l[i][j] = math.sqrt(max(1e-12, s))
            else:
                l[i][j] = s / l[j][j]
    return l


def _t_critical(df: int, alpha_one_sided: float) -> float:
    """Cornish-Fisher approximation for Student-t upper quantile (accurate for df >= 10)."""
    z = NORM.inv_cdf(1.0 - alpha_one_sided)
    z3 = z ** 3
    z5 = z ** 5
    return z + (z3 + z) / (4.0 * df) + (5.0 * z5 + 16.0 * z3 + 3.0 * z) / (96.0 * df * df)


def simulate_option1_joint_power(
    ocma1_receipts_path: Path,
    n_sim: int = 1000,
    seed: int = 0,
) -> dict:
    """Compute empirical OCMA-1 paired covariance, conditional joint power, predictive assurance, and $30 budget feasibility."""
    import tempfile
    from cases.ocma2_routing.c3_c4_utility import evaluate_c3_baselines
    from cases.ocma2_routing.sentinels_b1 import OCMA1_CONFIRMATORY_PATH

    rows = [json.loads(ln) for ln in ocma1_receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    ocma1_tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    _, ocma1_preds = evaluate_c3_baselines({"ocma1_18": ocma1_tasks})
    task_ids = [t["task_id"] for t in ocma1_tasks]

    by_ta: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        by_ta.setdefault((r["task_id"], r["arm"]), []).append(r)

    reg_map = {"simple": "A2", "coupled": "D1", "deep": "D2"}

    def _task_vec(arm_key: str) -> list[dict]:
        out = []
        for tid in task_ids:
            actual_arm = arm_key
            if arm_key == "R_comp":
                actual_arm = reg_map[ocma1_preds[tid]["prospective_complexity"]]
            elif arm_key == "R_ast":
                actual_arm = reg_map[ocma1_preds[tid]["heuristic_ast_edges"]]
            sub = by_ta[(tid, actual_arm)]
            p_vals = [1.0 if (x["l1_l2_pass"] and not x["budget_exhausted"]) else 0.0 for x in sub]
            c_vals = [float(x["cost_usd"]) for x in sub]
            s1_esc = [float(x["planted_defects_escaped_by_sev"].get("S1_critical", 0)) for x in sub]
            s1_tot = [float(x["planted_defects_total_by_sev"].get("S1_critical", 0)) for x in sub]
            s1_rates = [e / t if t > 0 else 0.0 for e, t in zip(s1_esc, s1_tot)]
            s1_tot_mean = sum(s1_tot) / len(s1_tot)
            out.append(
                {
                    "task_id": tid,
                    "actual_arm": actual_arm,
                    "pass_mean": sum(p_vals) / len(p_vals),
                    "cost_mean": sum(c_vals) / len(c_vals),
                    "s1_esc_mean": sum(s1_esc) / len(s1_esc),
                    "s1_total": s1_tot_mean,
                    "s1_mean": sum(s1_rates) / len(s1_rates),
                    "p_trials": p_vals,
                    "s1_trials": s1_rates,
                    "s1_tot_mean": s1_tot_mean,
                }
            )
        mean_s1_tot = max(1e-9, sum(r["s1_tot_mean"] for r in out) / len(out))
        for r in out:
            w_i = r["s1_tot_mean"] / mean_s1_tot
            r["s1_weighted_trials"] = [w_i * sr for sr in r["s1_trials"]]
        return out

    arm_vecs = {a: _task_vec(a) for a in ("A2", "D0", "D2", "R_comp", "R_ast")}

    def _within_var_and_icc(vecs: list[dict], field: str) -> tuple[float, float]:
        all_t = [v for row in vecs for v in row[field]]
        n_tot = len(all_t)
        p_bar = sum(all_t) / n_tot
        ss_between = sum(len(row[field]) * ((sum(row[field]) / len(row[field])) - p_bar) ** 2 for row in vecs)
        ss_within = sum(sum((v - (sum(row[field]) / len(row[field]))) ** 2 for v in row[field]) for row in vecs)
        ms_b = ss_between / max(1, len(vecs) - 1)
        ms_w = ss_within / max(1, n_tot - len(vecs))
        k0 = 3.0
        denom = ms_b + (k0 - 1.0) * ms_w
        icc = max(0.0, (ms_b - ms_w) / denom) if denom > 0 else 0.0
        return ms_w, round(icc, 4)

    seed_icc = {}
    within_var = {}
    for a in ("A2", "D0", "D2", "R_comp", "R_ast"):
        vw_p, icc_p = _within_var_and_icc(arm_vecs[a], "p_trials")
        vw_s1, icc_s1 = _within_var_and_icc(arm_vecs[a], "s1_weighted_trials")
        seed_icc[a] = {"pass_icc": icc_p, "s1_icc": icc_s1}
        within_var[a] = {"pass": vw_p, "s1": vw_s1}

    def _paired_summary(arm_a: str, arm_b: str) -> dict:
        va, vb = arm_vecs[arm_a], arm_vecs[arm_b]
        n = len(va)

        def _log_e_ratio(idxs: list[int]) -> float:
            ya = sum(va[i]["pass_mean"] for i in idxs)
            ca = sum(va[i]["cost_mean"] for i in idxs)
            yb = sum(vb[i]["pass_mean"] for i in idxs)
            cb = sum(vb[i]["cost_mean"] for i in idxs)
            ea = ya / ca if ca > 0 else 0.0
            eb = yb / cb if cb > 0 else 0.0
            return math.log(ea / eb) if (ea > 0 and eb > 0) else 0.0

        def _s1_ratio_diff(idxs: list[int]) -> float:
            s1a = sum(va[i]["s1_esc_mean"] for i in idxs)
            s1at = sum(va[i]["s1_total"] for i in idxs)
            s1b = sum(vb[i]["s1_esc_mean"] for i in idxs)
            s1bt = sum(vb[i]["s1_total"] for i in idxs)
            return (s1a / s1at if s1at > 0 else 0.0) - (s1b / s1bt if s1bt > 0 else 0.0)

        all_idx = list(range(n))
        theta_e_hat = _log_e_ratio(all_idx)
        theta_s1_hat = _s1_ratio_diff(all_idx)
        triples: list[tuple[float, float, float]] = []
        pa_list, pb_list = [], []
        n_copied = 0
        for drop_i, (ra, rb) in enumerate(zip(va, vb)):
            if ra["actual_arm"] == rb["actual_arm"]:
                n_copied += 1
            sub_idx = [j for j in all_idx if j != drop_i]
            psi_e = n * theta_e_hat - (n - 1) * _log_e_ratio(sub_idx)
            psi_s1 = n * theta_s1_hat - (n - 1) * _s1_ratio_diff(sub_idx)
            triples.append((psi_e, ra["pass_mean"] - rb["pass_mean"], psi_s1))
            pa_list.append(ra["pass_mean"])
            pb_list.append(rb["pass_mean"])

        means = [sum(tr[j] for tr in triples) / n for j in range(3)]
        raw_cov = [[0.0, 0.0, 0.0] for _ in range(3)]
        for i in range(3):
            for j in range(3):
                raw_cov[i][j] = sum((tr[i] - means[i]) * (tr[j] - means[j]) for tr in triples) / (n - 1)
        raw_sds = [math.sqrt(max(0.0, raw_cov[i][i])) for i in range(3)]

        # Decouple counterfactual self-copying when arm_a routed some tasks to arm_b
        f_copied = n_copied / n
        vw_b_pass = within_var[arm_b]["pass"]
        vw_b_s1 = within_var[arm_b]["s1"]
        add_var_pass = 2.0 * f_copied * vw_b_pass / 3.0
        add_var_s1 = 2.0 * f_copied * vw_b_s1 / 3.0
        # Approximate within-task logE variance contribution from pass-rate seed noise
        add_var_loge = 2.0 * f_copied * (vw_b_pass / max(0.05, (sum(pb_list) / n) ** 2)) / 3.0

        dec_cov = [list(row) for row in raw_cov]
        dec_cov[0][0] += add_var_loge
        dec_cov[1][1] += add_var_pass
        dec_cov[2][2] += add_var_s1
        dec_sds = [math.sqrt(max(0.0, dec_cov[i][i])) for i in range(3)]

        # Metric-specific paired-difference ICC and within-task S=3 noise
        vw_sum_pass = within_var[arm_a]["pass"] + within_var[arm_b]["pass"]
        vw_sum_s1 = within_var[arm_a]["s1"] + within_var[arm_b]["s1"]
        vw_sum_loge = vw_sum_pass / max(0.05, ((sum(pa_list) / n) * (sum(pb_list) / n)))
        tau_sq = [
            max(0.0, dec_cov[0][0] - vw_sum_loge / 3.0),
            max(0.0, dec_cov[1][1] - vw_sum_pass / 3.0),
            max(0.0, dec_cov[2][2] - vw_sum_s1 / 3.0),
        ]
        vw_sums = [vw_sum_loge, vw_sum_pass, vw_sum_s1]
        paired_diff_icc = [round(tau_sq[j] / max(1e-12, tau_sq[j] + vw_sums[j]), 4) for j in range(3)]

        ma, mb = sum(pa_list) / n, sum(pb_list) / n
        va_p = sum((x - ma) ** 2 for x in pa_list) / (n - 1)
        vb_p = sum((x - mb) ** 2 for x in pb_list) / (n - 1)
        cov_ab = sum((x - ma) * (y - mb) for x, y in zip(pa_list, pb_list)) / (n - 1)
        r_ab = cov_ab / math.sqrt(max(1e-12, va_p * vb_p))

        return {
            "pair": f"{arm_a} vs {arm_b}",
            "k_pilot": n,
            "f_copied_tasks": round(f_copied, 4),
            "ratio_of_totals_logE": round(theta_e_hat, 4),
            "ratio_of_totals_s1_diff": round(theta_s1_hat, 4),
            "means_psi_pass_s1": [round(x, 4) for x in means],
            "raw_counterfactual_sds": [round(x, 4) for x in raw_sds],
            "decopied_independent_sds": [round(x, 4) for x in dec_sds],
            "paired_diff_icc_logE_pass_s1": paired_diff_icc,
            "arm_pass_corr_r": round(r_ab, 4),
            "cov_matrix_decopied": [[round(v, 6) for v in row] for row in dec_cov],
            "_raw_triples": triples,
            "_va": va,
            "_vb": vb,
            "_dec_cov": dec_cov,
            "_tau_sq": tau_sq,
            "_vw_sums": vw_sums,
            "_raw_means": means,
        }

    paired_pilot = {
        "R_comp_vs_D2": _paired_summary("R_comp", "D2"),
        "R_ast_vs_D2": _paired_summary("R_ast", "D2"),
        "R_comp_vs_D0": _paired_summary("R_comp", "D0"),
        "R_ast_vs_D0": _paired_summary("R_ast", "D0"),
    }

    # Exact 5-arm projected B6 cost model (A2, D0, D2*, R_comp, R_ast) + C5 pre-check ($0.005/task)
    mean_a2 = sum(x["cost_mean"] for x in arm_vecs["A2"]) / len(task_ids)
    mean_d0 = sum(x["cost_mean"] for x in arm_vecs["D0"]) / len(task_ids)
    mean_d2s = (sum(x["cost_mean"] for x in arm_vecs["D2"]) / len(task_ids)) * 1.35
    mean_rcomp = (sum(x["cost_mean"] for x in arm_vecs["R_comp"]) / len(task_ids)) * 1.20
    mean_rast = (sum(x["cost_mean"] for x in arm_vecs["R_ast"]) / len(task_ids)) * 1.20
    per_task_seed_exec = mean_a2 + mean_d0 + mean_d2s + mean_rcomp + mean_rast

    def _budget_for(k_tasks: int, n_seeds: int) -> dict:
        exec_usd = n_seeds * k_tasks * per_task_seed_exec
        precheck_usd = k_tasks * 0.005
        eval_full = (5 * n_seeds * k_tasks + 2 * k_tasks) * 0.018
        eval_strat = (int(math.ceil(0.35 * 5 * n_seeds * k_tasks)) + 2 * k_tasks) * 0.018
        return {
            "exec_usd": round(exec_usd, 2),
            "c5_precheck_usd": round(precheck_usd, 2),
            "total_full_blinded_with_14x": round((exec_usd + eval_full + precheck_usd) * 1.4, 2),
            "total_stratified_audit_with_14x": round((exec_usd + eval_strat + precheck_usd) * 1.4, 2),
        }

    rng = random.Random(seed)

    def _scaled_cov(pinfo: dict, n_seeds: int, extra_mult: float = 1.0) -> list[list[float]]:
        base_cov = pinfo["_dec_cov"]
        tau_sq = pinfo["_tau_sq"]
        vw_sums = pinfo["_vw_sums"]
        scales = []
        for j in range(3):
            var_s = tau_sq[j] + vw_sums[j] / n_seeds
            var_3_eff = max(1e-12, tau_sq[j] + vw_sums[j] / 3.0)
            scales.append(math.sqrt(var_s / var_3_eff) * extra_mult)
        out_cov = [[0.0, 0.0, 0.0] for _ in range(3)]
        for i in range(3):
            for j in range(3):
                out_cov[i][j] = base_cov[i][j] * scales[i] * scales[j]
        return out_cov

    def _run_trial_sim(
        true_mu: list[float],
        chol: list[list[float]],
        k_tasks: int,
        n_seeds: int,
        m_family: int,
        pass_margin: float,
        s1_margin: float,
    ) -> tuple[bool, bool, bool, bool]:
        df = k_tasks - 1
        # Exact alignment with Option 1 IUT + one-sided BCa alpha_ci = 0.05 / m_family
        t_one = _t_critical(df, 0.05 / m_family)
        xs, ys, zs = [], [], []
        step_p = 1.0 / n_seeds
        # Subtract Sheppard lattice rounding variance (step_p^2 / 12) from z1 component before rounding
        sheppard = (step_p ** 2) / 12.0
        chol_11_adj = math.sqrt(max(0.0, chol[1][1] ** 2 - sheppard))
        for _ in range(k_tasks):
            z0, z1, z2 = rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)
            dx = true_mu[0] + (chol[0][0] * z0)
            dy_cont = true_mu[1] + (chol[1][0] * z0 + chol_11_adj * z1)
            dy = max(-1.0, min(1.0, round(dy_cont / step_p) * step_p))
            dz = true_mu[2] + (chol[2][0] * z0 + chol[2][1] * z1 + chol[2][2] * z2)
            xs.append(dx)
            ys.append(dy)
            zs.append(dz)

        def _mean_se(vals: list[float]) -> tuple[float, float]:
            m = sum(vals) / k_tasks
            v = sum((v - m) ** 2 for v in vals) / df
            return m, math.sqrt(max(1e-12, v) / k_tasks)

        mx, sex = _mean_se(xs)
        my, sey = _mean_se(ys)
        mz, sez = _mean_se(zs)
        ok_e = math.exp(mx - t_one * sex) > MIN_E_RATIO
        ok_p = (my - t_one * sey) >= -pass_margin
        ok_s1 = (mz + t_one * sez) <= s1_margin
        return ok_e, ok_p, ok_s1, (ok_e and ok_p and ok_s1)

    base_comp = paired_pilot["R_comp_vs_D2"]
    base_ast = paired_pilot["R_ast_vs_D2"]

    grid = []
    for policy_ref, pinfo in (("R_comp_vs_D2", base_comp), ("R_ast_vs_D2", base_ast)):
        mu_eq_150 = [math.log(1.50), 0.0, 0.0]
        mu_eq_200 = [math.log(2.00), 0.0, 0.0]
        src_triples = pinfo["_raw_triples"]
        va_list, vb_list = pinfo["_va"], pinfo["_vb"]
        kp = len(src_triples)
        f_copied = pinfo["f_copied_tasks"]
        add_e = 2.0 * f_copied * (within_var["D2"]["pass"] / max(0.05, 0.7037 ** 2)) / 3.0
        add_p = 2.0 * f_copied * within_var["D2"]["pass"] / 3.0
        add_s = 2.0 * f_copied * within_var["D2"]["s1"] / 3.0

        for m_fam in (1, 2):
            for k_tasks in (27, 36, 45, 54, 63, 72, 90, 108):
                for n_seeds in (2, 3):
                    bud = _budget_for(k_tasks, n_seeds)
                    cov_s = _scaled_cov(pinfo, n_seeds, extra_mult=1.0)
                    chol_s = _cholesky_3x3(cov_s)
                    cov_inf = _scaled_cov(pinfo, n_seeds, extra_mult=1.25)
                    chol_inf = _cholesky_3x3(cov_inf)
                    scale_ratios = [
                        math.sqrt(max(1e-12, cov_s[j][j]) / max(1e-12, pinfo["_dec_cov"][j][j]))
                        for j in range(3)
                    ]

                    for pass_m in (0.05, 0.08):
                        for s1_m in (0.03, 0.05):
                            me_150 = mp_150 = ms_150 = c_150 = 0
                            c_200 = c_inf = 0
                            for _ in range(n_sim):
                                oe, op, os1, oj = _run_trial_sim(mu_eq_150, chol_s, k_tasks, n_seeds, m_fam, pass_m, s1_m)
                                me_150 += int(oe)
                                mp_150 += int(op)
                                ms_150 += int(os1)
                                c_150 += int(oj)
                                if _run_trial_sim(mu_eq_200, chol_s, k_tasks, n_seeds, m_fam, pass_m, s1_m)[3]:
                                    c_200 += 1
                                if _run_trial_sim(mu_eq_200, chol_inf, k_tasks, n_seeds, m_fam, pass_m, s1_m)[3]:
                                    c_inf += 1

                            # Unclamped Bayesian-bootstrap Predictive Assurance (weighted ratio-of-totals, 50% shrink toward log(1.10))
                            assur_eq = 0
                            assur_sh = 0
                            for _ in range(n_sim):
                                w = [rng.gammavariate(1.0, 1.0) for _ in range(kp)]
                                ws = sum(w)
                                w = [wi / ws for wi in w]
                                ya_w = sum(w[i] * va_list[i]["pass_mean"] for i in range(kp))
                                ca_w = sum(w[i] * va_list[i]["cost_mean"] for i in range(kp))
                                yb_w = sum(w[i] * vb_list[i]["pass_mean"] for i in range(kp))
                                cb_w = sum(w[i] * vb_list[i]["cost_mean"] for i in range(kp))
                                theta_ew = math.log((ya_w / max(1e-9, ca_w)) / (yb_w / max(1e-9, cb_w))) if (ya_w > 0 and yb_w > 0) else 0.0
                                mu_b = [sum(w[i] * src_triples[i][j] for i in range(kp)) for j in range(3)]
                                # Unclamped: 50% shrink toward log(1.10); quality centered at 0 for assurance_equal_quality
                                mu_e_sh = 0.5 * theta_ew + 0.5 * math.log(1.10)
                                mu_post_eq = [mu_e_sh, 0.0, 0.0]
                                mu_post_sh = [mu_e_sh, 0.5 * mu_b[1], 0.5 * mu_b[2]]

                                cov_b = [[0.0, 0.0, 0.0] for _ in range(3)]
                                infl = kp / max(1, kp - 3)
                                for a_i in range(3):
                                    for b_j in range(3):
                                        cov_b[a_i][b_j] = infl * sum(
                                            w[i] * (src_triples[i][a_i] - mu_b[a_i]) * (src_triples[i][b_j] - mu_b[b_j])
                                            for i in range(kp)
                                        )
                                cov_b[0][0] += add_e
                                cov_b[1][1] += add_p
                                cov_b[2][2] += add_s
                                for a_i in range(3):
                                    for b_j in range(3):
                                        cov_b[a_i][b_j] *= scale_ratios[a_i] * scale_ratios[b_j]
                                chol_b = _cholesky_3x3(cov_b)
                                if _run_trial_sim(mu_post_eq, chol_b, k_tasks, n_seeds, m_fam, pass_m, s1_m)[3]:
                                    assur_eq += 1
                                if _run_trial_sim(mu_post_sh, chol_b, k_tasks, n_seeds, m_fam, pass_m, s1_m)[3]:
                                    assur_sh += 1

                            grid.append(
                                {
                                    "contrast": policy_ref,
                                    "m_family": m_fam,
                                    "k_tasks": k_tasks,
                                    "n_seeds": n_seeds,
                                    "pass_margin": pass_m,
                                    "s1_margin": s1_m,
                                    "power_eff_marg_R150": round(me_150 / n_sim, 4),
                                    "power_pass_ni_marg": round(mp_150 / n_sim, 4),
                                    "power_s1_marg": round(ms_150 / n_sim, 4),
                                    "power_equal_quality_R150": round(c_150 / n_sim, 4),
                                    "power_equal_quality_R200": round(c_200 / n_sim, 4),
                                    "power_sd_inflated_125": round(c_inf / n_sim, 4),
                                    "assurance_equal_quality": round(assur_eq / n_sim, 4),
                                    "assurance_shrunk_ocma1": round(assur_sh / n_sim, 4),
                                    "budget_full_blinded_usd": bud["total_full_blinded_with_14x"],
                                    "budget_stratified_audit_usd": bud["total_stratified_audit_with_14x"],
                                }
                            )

    def _first_row(
        contrast: str,
        m_fam: int,
        pass_m: float,
        s1_m: float,
        metric: str,
        thresh: float = 0.80,
        max_bud: float | None = None,
        bud_key: str = "budget_full_blinded_usd",
    ) -> dict | None:
        cands = [
            r for r in grid
            if r["contrast"] == contrast and r["m_family"] == m_fam and r["pass_margin"] == pass_m and r["s1_margin"] == s1_m
            and r[metric] >= thresh and (max_bud is None or r[bud_key] <= max_bud)
        ]
        if not cands:
            return None
        return min(cands, key=lambda r: (r[bud_key], r["k_tasks"], r["n_seeds"]))

    max_k_full_s3 = max([r["k_tasks"] for r in grid if r["n_seeds"] == 3 and r["budget_full_blinded_usd"] <= 30.0], default=0)
    max_k_full_s2 = max([r["k_tasks"] for r in grid if r["n_seeds"] == 2 and r["budget_full_blinded_usd"] <= 30.0], default=0)
    max_k_strat_s3 = max([r["k_tasks"] for r in grid if r["n_seeds"] == 3 and r["budget_stratified_audit_usd"] <= 30.0], default=0)
    max_k_strat_s2 = max([r["k_tasks"] for r in grid if r["n_seeds"] == 2 and r["budget_stratified_audit_usd"] <= 30.0], default=0)

    feasibility_summary = {
        "max_k_within_30_usd": {
            "full_blinded_s3": max_k_full_s3,
            "full_blinded_s2": max_k_full_s2,
            "stratified_audit_s3": max_k_strat_s3,
            "stratified_audit_s2": max_k_strat_s2,
        },
        "R_comp_m1_dp008_s1_003_min_eq200": _first_row("R_comp_vs_D2", 1, 0.08, 0.03, "power_equal_quality_R200"),
        "R_comp_m1_dp008_s1_003_min_assur_eq": _first_row("R_comp_vs_D2", 1, 0.08, 0.03, "assurance_equal_quality"),
        "R_comp_m1_dp008_s1_003_within30_strat_eq200": _first_row("R_comp_vs_D2", 1, 0.08, 0.03, "power_equal_quality_R200", 0.80, 30.0, "budget_stratified_audit_usd"),
        "R_comp_m2_dp008_s1_003_min_eq200": _first_row("R_comp_vs_D2", 2, 0.08, 0.03, "power_equal_quality_R200"),
        "R_comp_m2_dp008_s1_003_within30_strat_eq200": _first_row("R_comp_vs_D2", 2, 0.08, 0.03, "power_equal_quality_R200", 0.80, 30.0, "budget_stratified_audit_usd"),
        "R_ast_m2_dp008_s1_003_min_eq200": _first_row("R_ast_vs_D2", 2, 0.08, 0.03, "power_equal_quality_R200"),
        "R_ast_m2_dp008_s1_003_within30_strat_eq200": _first_row("R_ast_vs_D2", 2, 0.08, 0.03, "power_equal_quality_R200", 0.80, 30.0, "budget_stratified_audit_usd"),
    }

    clean_pilot = {
        k: {pk: pv for pk, pv in v.items() if not pk.startswith("_")}
        for k, v in paired_pilot.items()
    }
    return {
        "n_sim": n_sim,
        "seed_icc": seed_icc,
        "paired_pilot_ocma1": clean_pilot,
        "per_task_seed_5arm_exec_usd": round(per_task_seed_exec, 5),
        "feasibility_summary": feasibility_summary,
        "grid": grid,
    }


def compute_option_b_safeguards(
    ocma1_receipts_path: Path,
    n_sim: int = 4000,
    seed: int = 0,
) -> dict:
    """Compute Option B (K=108, S=2, m=1) MC uncertainty, pilot sensitivity, and audit-expansion contingency."""
    from cases.ocma2_routing.c3_c4_utility import evaluate_c3_baselines
    from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
    from cases.ocma2_routing.sentinels_b1 import OCMA1_CONFIRMATORY_PATH

    rows = [json.loads(ln) for ln in ocma1_receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    ocma1_tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    _, ocma1_preds = evaluate_c3_baselines({"ocma1_18": ocma1_tasks})
    task_ids = [t["task_id"] for t in ocma1_tasks]
    by_ta: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        by_ta.setdefault((r["task_id"], r["arm"]), []).append(r)
    reg_map = {"simple": "A2", "coupled": "D1", "deep": "D2"}

    def _vec(arm_key: str) -> list[dict]:
        out = []
        for tid in task_ids:
            actual = reg_map[ocma1_preds[tid]["prospective_complexity"]] if arm_key == "R_comp" else arm_key
            sub = by_ta[(tid, actual)]
            p_vals = [1.0 if (x["l1_l2_pass"] and not x["budget_exhausted"]) else 0.0 for x in sub]
            c_vals = [float(x["cost_usd"]) for x in sub]
            s1_esc = [float(x["planted_defects_escaped_by_sev"].get("S1_critical", 0)) for x in sub]
            s1_tot = [float(x["planted_defects_total_by_sev"].get("S1_critical", 0)) for x in sub]
            s1_rates = [e / t if t > 0 else 0.0 for e, t in zip(s1_esc, s1_tot)]
            out.append(
                {
                    "actual_arm": actual,
                    "pass_mean": sum(p_vals) / len(p_vals),
                    "cost_mean": sum(c_vals) / len(c_vals),
                    "s1_esc_mean": sum(s1_esc) / len(s1_esc),
                    "s1_total": sum(s1_tot) / len(s1_tot),
                    "p_trials": p_vals,
                    "s1_trials": s1_rates,
                }
            )
        mean_s1 = max(1e-9, sum(r["s1_total"] for r in out) / len(out))
        for r in out:
            w_i = r["s1_total"] / mean_s1
            r["s1_weighted_trials"] = [w_i * sr for sr in r["s1_trials"]]
        return out

    va = _vec("R_comp")
    vb = _vec("D2")
    n = len(va)

    def _within_var(vecs: list[dict], field: str) -> float:
        all_t = [v for row in vecs for v in row[field]]
        ss_within = sum(sum((v - (sum(row[field]) / len(row[field]))) ** 2 for v in row[field]) for row in vecs)
        return ss_within / max(1, len(all_t) - len(vecs))

    vw_a_p, vw_b_p = _within_var(va, "p_trials"), _within_var(vb, "p_trials")
    vw_a_s, vw_b_s = _within_var(va, "s1_weighted_trials"), _within_var(vb, "s1_weighted_trials")

    def _log_e(idxs: list[int]) -> float:
        ya = sum(va[i]["pass_mean"] for i in idxs)
        ca = sum(va[i]["cost_mean"] for i in idxs)
        yb = sum(vb[i]["pass_mean"] for i in idxs)
        cb = sum(vb[i]["cost_mean"] for i in idxs)
        return math.log((ya / ca) / (yb / cb)) if (ya > 0 and yb > 0 and ca > 0 and cb > 0) else 0.0

    def _s1_diff(idxs: list[int]) -> float:
        s1a = sum(va[i]["s1_esc_mean"] for i in idxs)
        s1at = sum(va[i]["s1_total"] for i in idxs)
        s1b = sum(vb[i]["s1_esc_mean"] for i in idxs)
        s1bt = sum(vb[i]["s1_total"] for i in idxs)
        return (s1a / s1at if s1at > 0 else 0.0) - (s1b / s1bt if s1bt > 0 else 0.0)

    all_idx = list(range(n))
    th_e, th_s1 = _log_e(all_idx), _s1_diff(all_idx)
    triples = []
    n_copied = 0
    for drop_i, (ra, rb) in enumerate(zip(va, vb)):
        if ra["actual_arm"] == rb["actual_arm"]:
            n_copied += 1
        sub_i = [j for j in all_idx if j != drop_i]
        triples.append((n * th_e - (n - 1) * _log_e(sub_i), ra["pass_mean"] - rb["pass_mean"], n * th_s1 - (n - 1) * _s1_diff(sub_i)))

    means = [sum(tr[j] for tr in triples) / n for j in range(3)]
    dec_cov = [[sum((tr[i] - means[i]) * (tr[j] - means[j]) for tr in triples) / (n - 1) for j in range(3)] for i in range(3)]
    f_copied = n_copied / n
    pb_mean = sum(r["pass_mean"] for r in vb) / n
    pa_mean = sum(r["pass_mean"] for r in va) / n
    add_e = 2.0 * f_copied * (vw_b_p / max(0.05, pb_mean ** 2)) / 3.0
    add_p = 2.0 * f_copied * vw_b_p / 3.0
    add_s = 2.0 * f_copied * vw_b_s / 3.0
    dec_cov[0][0] += add_e
    dec_cov[1][1] += add_p
    dec_cov[2][2] += add_s

    vw_sum_p = vw_a_p + vw_b_p
    vw_sum_s = vw_a_s + vw_b_s
    vw_sum_e = vw_sum_p / max(0.05, pa_mean * pb_mean)
    vw_sums = [vw_sum_e, vw_sum_p, vw_sum_s]
    tau_sq = [max(0.0, dec_cov[j][j] - vw_sums[j] / 3.0) for j in range(3)]

    def _cov_s2(sd_mult: float = 1.0) -> list[list[float]]:
        scales = [math.sqrt((tau_sq[j] + vw_sums[j] / 2.0) / max(1e-12, tau_sq[j] + vw_sums[j] / 3.0)) * sd_mult for j in range(3)]
        return [[dec_cov[i][j] * scales[i] * scales[j] for j in range(3)] for i in range(3)]

    rng = random.Random(seed)
    k_tasks, n_seeds, m_fam, pass_m, s1_m = 108, 2, 1, 0.08, 0.03
    df = k_tasks - 1
    t_one = _t_critical(df, 0.05 / m_fam)
    step_p = 1.0 / n_seeds
    sheppard = (step_p ** 2) / 12.0

    def _sim_once(true_mu: list[float], chol: list[list[float]]) -> bool:
        chol_11 = math.sqrt(max(0.0, chol[1][1] ** 2 - sheppard))
        xs, ys, zs = [], [], []
        for _ in range(k_tasks):
            z0, z1, z2 = rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)
            xs.append(true_mu[0] + chol[0][0] * z0)
            ys.append(max(-1.0, min(1.0, round((true_mu[1] + chol[1][0] * z0 + chol_11 * z1) / step_p) * step_p)))
            zs.append(true_mu[2] + chol[2][0] * z0 + chol[2][1] * z1 + chol[2][2] * z2)

        def _ms(vals: list[float]) -> tuple[float, float]:
            m = sum(vals) / k_tasks
            return m, math.sqrt(max(1e-12, sum((v - m) ** 2 for v in vals) / df) / k_tasks)

        mx, sex = _ms(xs)
        my, sey = _ms(ys)
        mz, sez = _ms(zs)
        return (math.exp(mx - t_one * sex) > MIN_E_RATIO) and ((my - t_one * sey) >= -pass_m) and ((mz + t_one * sez) <= s1_m)

    def _mc_ci(k_ok: int, n_tot: int) -> dict:
        p = k_ok / n_tot
        return {
            "estimate": round(p, 4),
            "mc_se": round(math.sqrt(p * (1.0 - p) / n_tot), 4),
            "ci95_cp": clopper_pearson_ci(k_ok, n_tot),
            "n_sim": n_tot,
        }

    chol_100 = _cholesky_3x3(_cov_s2(1.0))
    chol_125 = _cholesky_3x3(_cov_s2(1.25))
    scale_r = [math.sqrt((tau_sq[j] + vw_sums[j] / 2.0) / max(1e-12, tau_sq[j] + vw_sums[j] / 3.0)) for j in range(3)]

    c_150 = sum(1 for _ in range(n_sim) if _sim_once([math.log(1.50), 0.0, 0.0], chol_100))
    c_200 = sum(1 for _ in range(n_sim) if _sim_once([math.log(2.00), 0.0, 0.0], chol_100))
    c_inf = sum(1 for _ in range(n_sim) if _sim_once([math.log(2.00), 0.0, 0.0], chol_125))

    assur_eq = 0
    assur_sh = 0
    infl = n / max(1, n - 3)
    for _ in range(n_sim):
        w = [rng.gammavariate(1.0, 1.0) for _ in range(n)]
        ws = sum(w)
        w = [wi / ws for wi in w]
        ya_w = sum(w[i] * va[i]["pass_mean"] for i in range(n))
        ca_w = sum(w[i] * va[i]["cost_mean"] for i in range(n))
        yb_w = sum(w[i] * vb[i]["pass_mean"] for i in range(n))
        cb_w = sum(w[i] * vb[i]["cost_mean"] for i in range(n))
        th_ew = math.log((ya_w / max(1e-9, ca_w)) / (yb_w / max(1e-9, cb_w))) if (ya_w > 0 and yb_w > 0) else 0.0
        mu_b = [sum(w[i] * triples[i][j] for i in range(n)) for j in range(3)]
        mu_e_sh = 0.5 * th_ew + 0.5 * math.log(1.10)
        cov_b = [[infl * sum(w[i] * (triples[i][a_i] - mu_b[a_i]) * (triples[i][b_j] - mu_b[b_j]) for i in range(n)) for b_j in range(3)] for a_i in range(3)]
        cov_b[0][0] += add_e
        cov_b[1][1] += add_p
        cov_b[2][2] += add_s
        cov_b = [[cov_b[a_i][b_j] * scale_r[a_i] * scale_r[b_j] for b_j in range(3)] for a_i in range(3)]
        chol_b = _cholesky_3x3(cov_b)
        if _sim_once([mu_e_sh, 0.0, 0.0], chol_b):
            assur_eq += 1
        if _sim_once([mu_e_sh, 0.5 * mu_b[1], 0.5 * mu_b[2]], chol_b):
            assur_sh += 1

    sensitivity = []
    n_sens = 1500
    for r_e in (1.35, 1.50, 1.75, 2.00):
        for sd_m in (1.00, 1.15, 1.25):
            chol_m = _cholesky_3x3(_cov_s2(sd_m))
            for dp_true in (-0.02, 0.00, 0.02):
                ok_cnt = sum(1 for _ in range(n_sens) if _sim_once([math.log(r_e), dp_true, 0.0], chol_m))
                sensitivity.append(
                    {
                        "true_e_ratio": r_e,
                        "sd_multiplier": sd_m,
                        "true_pass_diff": dp_true,
                        "joint_power": round(ok_cnt / n_sens, 4),
                    }
                )

    # Triggered audit-expansion contingency budget for K=108, S=2 (1080 trials across 15 arm x regime strata of 72 trials)
    arm_costs = {
        a: sum(sum(float(x["cost_usd"]) for x in by_ta[(tid, a)]) / len(by_ta[(tid, a)]) for tid in task_ids) / len(task_ids)
        for a in ("A2", "D0", "D2")
    }
    mean_rcomp = sum(r["cost_mean"] for r in va) / n * 1.20
    mean_rast = sum(sum(float(x["cost_usd"]) for x in by_ta[(tid, reg_map[ocma1_preds[tid]["heuristic_ast_edges"]])]) / len(by_ta[(tid, reg_map[ocma1_preds[tid]["heuristic_ast_edges"]])]) for tid in task_ids) / n * 1.20
    per_task_seed_5arm = arm_costs["A2"] + arm_costs["D0"] + arm_costs["D2"] * 1.35 + mean_rcomp + mean_rast
    exec_usd = 2 * 108 * per_task_seed_5arm
    precheck_usd = 108 * 0.005
    base_eval_bundles = int(math.ceil(0.35 * 1080)) + 2 * 108
    extra_per_stratum = 72 - int(round(0.35 * 72))  # 47 extra bundles per triggered stratum
    contingency = []
    for n_exp in (0, 1, 3, 5, 10, 15):
        bundles = 1080 + 2 * 108 if n_exp == 15 else (base_eval_bundles + n_exp * extra_per_stratum)
        eval_usd = bundles * 0.018
        raw_tot = exec_usd + precheck_usd + eval_usd
        contingency.append(
            {
                "expanded_strata": n_exp,
                "total_strata": 15,
                "sonnet_bundles": bundles,
                "raw_total_usd": round(raw_tot, 2),
                "buffered_14x_usd": round(raw_tot * 1.4, 2),
            }
        )

    return {
        "design": {"k_tasks": 108, "n_seeds": 2, "m_family": 1, "primary": "R_comp vs D2*", "delta_p": 0.08, "delta_S1": 0.03},
        "safety_scope_note": "delta_S1 = 0.03 is a relative critical-defect noninferiority margin vs D2* within this benchmark scope, not an absolute safety guarantee; absolute DER_S1 with 95% CI is reported alongside paired Delta DER_S1.",
        "mc_uncertainty": {
            "power_equal_quality_R150": _mc_ci(c_150, n_sim),
            "power_equal_quality_R200": _mc_ci(c_200, n_sim),
            "power_sd_inflated_125": _mc_ci(c_inf, n_sim),
            "assurance_equal_quality": _mc_ci(assur_eq, n_sim),
            "assurance_shrunk_ocma1": _mc_ci(assur_sh, n_sim),
        },
        "pilot_sensitivity_n1500": sensitivity,
        "audit_expansion_contingency": contingency,
        "skewed_s1_boundary_calibration": validate_option_b_skewed_s1_calibration(
            n_sim=400, k_clusters=108, s1_margin=0.03, p_pos=0.06, seed=seed
        ),
    }
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "evidence" / "ocma2_routing" / "b4_stats_power_audit.json"))
    ap.add_argument("--joint-out", default=str(Path(__file__).resolve().parents[2] / "evidence" / "ocma2_routing" / "c6_joint_power_audit.json"))
    ap.add_argument("--option1-out", default=str(Path(__file__).resolve().parents[2] / "evidence" / "ocma2_routing" / "c6_option1_joint_power_audit.json"))
    ap.add_argument("--n-sim", type=int, default=600)
    args = ap.parse_args(argv)

    ocma1_rec = Path(__file__).resolve().parents[2] / "evidence" / "ocma1_eval" / "confirmatory" / "receipts.jsonl"
    report = {
        "inference_calibration": validate_inference_calibration(n_sim=400, k_clusters=24, seed=0),
        "option1_calibration": validate_option1_calibration(n_sim=400, k_clusters=36, seed=0),
        "power_and_budget_sizing": compute_power_and_budget_sizing(ocma1_rec),
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    joint_rep = simulate_correlated_joint_power(ocma1_rec, n_sim=400, seed=0)
    joint_p = Path(args.joint_out)
    joint_p.write_text(json.dumps(joint_rep, indent=2) + "\n", encoding="utf-8")

    opt1_rep = simulate_option1_joint_power(ocma1_rec, n_sim=args.n_sim, seed=0)
    opt1_rep["option_b_safeguards"] = compute_option_b_safeguards(ocma1_rec, n_sim=4000, seed=0)
    opt1_p = Path(args.option1_out)
    opt1_p.write_text(json.dumps(opt1_rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"b4": report["inference_calibration"], "option1_cal": report["option1_calibration"], "option_b_mc": opt1_rep["option_b_safeguards"]["mc_uncertainty"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
