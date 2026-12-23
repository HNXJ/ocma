"""OCMA-2 verdicts, v2.

A zero-pass arm has no cost ratio (never 1), and FALSIFIED_QUALITY needs an interval wholly beyond its margin;
a non-inferiority test that merely fails is INCONCLUSIVE. Design-time power simulations are not carried over.
"""
from __future__ import annotations

import inspect
import math

from cases.ocma2_routing_v2 import load_sealed

_base = load_sealed("stats_audit")

OCMA2_CONTRASTS = _base.OCMA2_CONTRASTS
OPTION1_PRIMARY_CONTRASTS = _base.OPTION1_PRIMARY_CONTRASTS
OPTION_B_PRIMARY_CONTRASTS = _base.OPTION_B_PRIMARY_CONTRASTS
MAX_DER_NONINF_MARGIN = _base.MAX_DER_NONINF_MARGIN
MAX_S1_NONINF_MARGIN = _base.MAX_S1_NONINF_MARGIN
DEFAULT_PASS_NONINF_MARGIN = _base.DEFAULT_PASS_NONINF_MARGIN
DEFAULT_S1_SAFETY_MARGIN = _base.DEFAULT_S1_SAFETY_MARGIN

_sealed_legacy_verdict = _base.evaluate_quality_constrained_verdict
_sealed_option1_verdict = _base.evaluate_option1_verdict
_sealed_legacy_stats = _base._stat_from_cluster_rows
_sealed_option1_stats = _base._option1_stats_from_cluster_rows
_sealed_bound = _base.bca_one_sided_bound
_sealed_noninferiority = _base.paired_cluster_noninferiority_test
_sealed_legacy_analysis = _base.analyze_paired_cluster_contrasts
_sealed_option1_analysis = _base.analyze_option1_cluster_contrasts


def _log_ratio_defined(rows_a: list[dict], rows_b: list[dict], idx: list[int]) -> bool:
    """Both arms need a pass and a cost, else cost per pass is undefined or infinite."""
    return all(sum(rows[i][key] for i in idx) > 0 for rows in (rows_a, rows_b) for key in ("pass_mean", "cost_mean"))


def _stat_from_cluster_rows(rows_a: list[dict], rows_b: list[dict], idx: list[int]) -> tuple[float, float, float]:
    log_e, der, s1 = _sealed_legacy_stats(rows_a, rows_b, idx)
    return (log_e if _log_ratio_defined(rows_a, rows_b, idx) else math.nan), der, s1


def _option1_stats_from_cluster_rows(rows_a: list[dict], rows_b: list[dict], idx: list[int]):
    log_e, *rest = _sealed_option1_stats(rows_a, rows_b, idx)
    return (log_e if _log_ratio_defined(rows_a, rows_b, idx) else math.nan, *rest)


def bca_one_sided_bound(boot_vals, theta_hat, jack_vals, alpha: float = 0.05, side: str = "lower") -> float:
    """NaN if the point estimate or any resample is undefined."""
    if not all(map(math.isfinite, (theta_hat, *boot_vals, *jack_vals))):
        return math.nan
    return _sealed_bound(boot_vals, theta_hat, jack_vals, alpha=alpha, side=side)


def paired_cluster_noninferiority_test(diffs, margin=MAX_DER_NONINF_MARGIN, n_perm: int = 10000, seed: int = 0):
    """p = 1 on undefined input; comparisons with NaN would otherwise give the smallest p there is."""
    res = _sealed_noninferiority(diffs, margin=margin, n_perm=n_perm, seed=seed)
    if not all(map(math.isfinite, diffs)):
        res = {**res, "p_one_sided": 1.0, "method": "not_estimable"}
    return res


def evaluate_option1_verdict(
    *args,
    pass_ci_holm_high: float | None = None,
    s1_ci_holm_low: float | None = None,
    **kwargs,
) -> str:
    """Sealed verdict, but falsification needs the opposite bound beyond the margin. Bound absent: no claim."""
    bound = inspect.signature(_sealed_option1_verdict).bind(*args, **kwargs)
    bound.apply_defaults()
    kw = bound.arguments
    if (pass_ci_holm_high is not None and pass_ci_holm_high < -kw["pass_noninf_margin"]) or (
        s1_ci_holm_low is not None and s1_ci_holm_low > kw["s1_safety_margin"]
    ):
        return "FALSIFIED_QUALITY"
    verdict = _sealed_option1_verdict(**kw)
    if verdict != "FALSIFIED_QUALITY":
        return verdict
    return "FALSIFIED_EFFICIENCY" if kw["e_ci_holm_high"] <= 1.0 else "INCONCLUSIVE"


def evaluate_quality_constrained_verdict(
    e_ci_holm_low: float,
    e_ci_holm_high: float,
    p_holm_e: float,
    der_ci_holm_high: float,
    s1_ci_holm_high: float,
    der_ci_holm_low: float | None = None,
    s1_ci_holm_low: float | None = None,
) -> str:
    """Sealed R_adapt verdict with the same rule: falsification needs a lower bound above the margin."""
    if (der_ci_holm_low is not None and der_ci_holm_low > MAX_DER_NONINF_MARGIN) or (
        s1_ci_holm_low is not None and s1_ci_holm_low > MAX_S1_NONINF_MARGIN
    ):
        return "FALSIFIED_QUALITY"
    verdict = _sealed_legacy_verdict(e_ci_holm_low, e_ci_holm_high, p_holm_e, der_ci_holm_high, s1_ci_holm_high)
    if verdict != "FALSIFIED_QUALITY":
        return verdict
    return "FALSIFIED_EFFICIENCY" if e_ci_holm_high <= 1.0 else "INCONCLUSIVE"


def analyze_paired_cluster_contrasts(cluster_map: dict[str, list[dict]], **kwargs) -> list[dict]:
    """Superseded R_adapt contrasts. Their per-cluster ratios need a pass and a cost in every cluster."""
    for _, arm_a, arm_b in OCMA2_CONTRASTS:
        for arm in (arm_a, arm_b):
            if any(r["pass_mean"] <= 0 or r["cost_mean"] <= 0 for r in cluster_map[arm]):
                raise ValueError(f"cost ratio undefined: arm {arm} has a cluster with no pass or no cost")
    out = _sealed_legacy_analysis(cluster_map, **kwargs)
    for row in out:
        row["verdict"] = evaluate_quality_constrained_verdict(
            *row["verdict"],
            der_ci_holm_low=row["ci95_holm_der_diff"][0],
            s1_ci_holm_low=row["ci95_holm_s1_diff"][0],
        )
    return out


def analyze_option1_cluster_contrasts(
    cluster_map: dict[str, list[dict]],
    contrasts: tuple[tuple[str, str, str], ...] = OPTION1_PRIMARY_CONTRASTS,
    **kwargs,
) -> list[dict]:
    """Sealed analysis plus the opposite one-sided bounds, then the v2 verdict.

    The opposite bound of ``a vs b`` is the negated sealed bound of ``b vs a`` on the same resamples.
    """
    out = _sealed_option1_analysis(cluster_map, contrasts=contrasts, **kwargs)
    swapped = _sealed_option1_analysis(cluster_map, contrasts=tuple((c, b, a) for c, a, b in contrasts), **kwargs)
    for row, other in zip(out, swapped):
        inputs, mirrored = row["verdict"], other["verdict"]
        pass_high = -mirrored["pass_ci_holm_low"]
        s1_low = -mirrored["s1_ci_holm_high"]
        row["verdict"] = evaluate_option1_verdict(**inputs, pass_ci_holm_high=pass_high, s1_ci_holm_low=s1_low)
        row["pass_diff_upper_one_sided"] = round(pass_high, 4)
        row["s1_diff_lower_one_sided"] = round(s1_low, 4)
        estimable = math.isfinite(inputs["e_ci_holm_low"]) and math.isfinite(inputs["e_ci_holm_high"])
        row["efficiency_status"] = "ESTIMABLE" if estimable else "NOT_ESTIMABLE"
        if not estimable:
            row["e_ratio"] = row["e_ratio_lower_one_sided"] = None
            row["p_e_one_sided"] = 1.0
    return out


_base._stat_from_cluster_rows = _stat_from_cluster_rows
_base._option1_stats_from_cluster_rows = _option1_stats_from_cluster_rows
_base.bca_one_sided_bound = bca_one_sided_bound
_base.paired_cluster_noninferiority_test = paired_cluster_noninferiority_test
# The sealed analyses hand their unrounded verdict inputs back to the wrappers above.
_base.evaluate_quality_constrained_verdict = lambda *values: values
_base.evaluate_option1_verdict = lambda **values: values
_base.analyze_option1_cluster_contrasts = analyze_option1_cluster_contrasts

analyze_option_b_confirmatory = _base.analyze_option_b_confirmatory
