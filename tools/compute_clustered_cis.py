"""Compute task/commit-clustered marginal and paired 95% bootstrap CIs for OCMA-1, OCMA-2 B6, and Exp C."""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "evidence" / "ocma1_cross_project" / "ocma_clustered_cis_2026-12-09.json"


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Return 95% Wilson score interval for k successes in n Bernoulli trials."""
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (center - half, center + half)


def cluster_bootstrap_ci(
    cluster_rates: list[float], rng: np.random.Generator, n_draws: int = 10000
) -> tuple[float, float]:
    """Resample cluster means with replacement and return 2.5/97.5 percentiles."""
    arr = np.asarray(cluster_rates, dtype=np.float64)
    n_clusters = len(arr)
    idx = rng.integers(0, n_clusters, size=(n_draws, n_clusters))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return (float(lo), float(hi))


def paired_cluster_contrast(
    clusters: list[str],
    arm_a_rows: dict[str, list[tuple[int, float, float]]],
    arm_b_rows: dict[str, list[tuple[int, float, float]]],
    rng: np.random.Generator,
    n_draws: int = 10000,
) -> dict[str, object]:
    """Compute paired cluster-bootstrap 95% CIs for Arm A minus Arm B across shared clusters.

    Each row tuple is (pass_flag, cost_usd, wall_s).
    """
    n_clusters = len(clusters)
    a_pass = np.array([sum(x[0] for x in arm_a_rows[c]) / len(arm_a_rows[c]) for c in clusters])
    b_pass = np.array([sum(x[0] for x in arm_b_rows[c]) / len(arm_b_rows[c]) for c in clusters])
    a_usd = np.array([sum(x[1] for x in arm_a_rows[c]) / len(arm_a_rows[c]) for c in clusters])
    b_usd = np.array([sum(x[1] for x in arm_b_rows[c]) / len(arm_b_rows[c]) for c in clusters])
    a_wall = np.array([sum(x[2] for x in arm_a_rows[c]) / len(arm_a_rows[c]) for c in clusters])
    b_wall = np.array([sum(x[2] for x in arm_b_rows[c]) / len(arm_b_rows[c]) for c in clusters])

    idx = rng.integers(0, n_clusters, size=(n_draws, n_clusters))
    d_pass = (a_pass[idx] - b_pass[idx]).mean(axis=1)
    d_usd = (a_usd[idx] - b_usd[idx]).mean(axis=1)
    d_wall = (a_wall[idx] - b_wall[idx]).mean(axis=1)

    # Aggregate pass/$ ratio = (mean pass_A / mean usd_A) / (mean pass_B / mean usd_B)
    if not np.concatenate([a_usd, b_usd]).min() > 0:  # also true of NaN
        raise ValueError("pass/$ needs a positive cost in every cluster of both arms")
    e_a = a_pass[idx].mean(axis=1) / a_usd[idx].mean(axis=1)
    e_b = b_pass[idx].mean(axis=1) / b_usd[idx].mean(axis=1)
    # Undefined, and reported as None, where arm B passes nothing
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_ci = np.percentile(e_a / e_b, [2.5, 97.5])
        obs_ratio = (a_pass.mean() / a_usd.mean()) / (b_pass.mean() / b_usd.mean())
    return {
        "n_clusters": n_clusters,
        "delta_pass_rate": float(a_pass.mean() - b_pass.mean()),
        "delta_pass_rate_ci95": [float(np.percentile(d_pass, 2.5)), float(np.percentile(d_pass, 97.5))],
        "delta_usd_per_trial": float(a_usd.mean() - b_usd.mean()),
        "delta_usd_per_trial_ci95": [float(np.percentile(d_usd, 2.5)), float(np.percentile(d_usd, 97.5))],
        "delta_wall_s_per_trial": float(a_wall.mean() - b_wall.mean()),
        "delta_wall_s_per_trial_ci95": [float(np.percentile(d_wall, 2.5)), float(np.percentile(d_wall, 97.5))],
        "e_agg_ratio": float(obs_ratio) if np.isfinite(obs_ratio) else None,
        "e_agg_ratio_ci95": [float(q) if np.isfinite(q) else None for q in ratio_ci],
    }


def _check_passes(name: str, counted: int, expected: int) -> None:
    if counted != expected:
        raise ValueError(f"{name}: {counted} passes in the receipts, {expected} in the summary")


def compute_all(root: Path = ROOT) -> dict[str, object]:
    """Compute marginal and paired task/commit-clustered bootstrap CIs from canonical receipts."""
    rng = np.random.default_rng(np.random.SeedSequence(20261209))
    paired_rng = np.random.default_rng(np.random.SeedSequence(2026120901))
    out: dict[str, object] = {}

    # 1. OCMA-1 (18 tasks x 3 seeds x 7 arms)
    ocma1_summary = json.loads(
        (root / "evidence/ocma1_eval/confirmatory/analysis_summary.json").read_text()
    )["arms"]
    ocma1_rows = [
        json.loads(line)
        for line in (root / "evidence/ocma1_eval/confirmatory/receipts.jsonl").read_text().splitlines()
        if line.strip()
    ]

    ocma1_by_arm: dict[str, dict[str, list[tuple[int, float, float]]]] = {}
    out["ocma1"] = {}
    for arm in ["A1", "A2", "B", "C", "D0", "D1", "D2"]:
        by_task: dict[str, list[tuple[int, float, float]]] = defaultdict(list)
        for r in ocma1_rows:
            if r["arm"] == arm:
                strict_pass = int(bool(r["l1_l2_pass"]) and not bool(r["budget_exhausted"]))
                by_task[r["task_id"]].append(
                    (strict_pass, float(r["cost_usd"]), float(r["wall_s"]))
                )
        ocma1_by_arm[arm] = by_task
        k_sum = sum(x[0] for v in by_task.values() for x in v)
        n_sum = sum(len(v) for v in by_task.values())
        expected_k = ocma1_summary[arm]["passes"]
        _check_passes(f"OCMA-1 {arm}", k_sum, expected_k)
        cluster_means = [sum(x[0] for x in v) / len(v) for v in by_task.values()]
        w_lo, w_hi = wilson_ci(k_sum, n_sum)
        c_lo, c_hi = cluster_bootstrap_ci(cluster_means, rng)
        out["ocma1"][arm] = {
            "k": k_sum,
            "n": n_sum,
            "n_clusters": len(by_task),
            "rate": k_sum / n_sum,
            "wilson_95": [w_lo, w_hi],
            "cluster_boot_95": [c_lo, c_hi],
        }

    ocma1_clusters = sorted(ocma1_by_arm["A2"].keys())
    out["ocma1_paired"] = {
        "A2_vs_C": paired_cluster_contrast(ocma1_clusters, ocma1_by_arm["A2"], ocma1_by_arm["C"], paired_rng),
        "D2_vs_C": paired_cluster_contrast(ocma1_clusters, ocma1_by_arm["D2"], ocma1_by_arm["C"], paired_rng),
        "D2_vs_A2": paired_cluster_contrast(ocma1_clusters, ocma1_by_arm["D2"], ocma1_by_arm["A2"], paired_rng),
    }

    # 2. OCMA-2 B6 (108 tasks x 2 seeds x 5 arms)
    b6_summary = json.loads(
        (root / "evidence/ocma2_routing/b6_confirmatory/analysis_option_b.json").read_text()
    )["arm_summary"]
    b6_rows = [
        json.loads(line)
        for line in (root / "evidence/ocma2_routing/b6_confirmatory/receipts.jsonl").read_text().splitlines()
        if line.strip()
    ]

    b6_by_arm: dict[str, dict[str, list[tuple[int, float, float]]]] = {}
    out["ocma2_b6"] = {}
    for arm in ["A2", "D0", "D2*", "R_comp", "R_ast"]:
        by_task = defaultdict(list)
        for r in b6_rows:
            if r["arm"] == arm:
                strict_pass = int(bool(r["l1_l2_pass"]) and not bool(r["budget_exhausted"]))
                by_task[r["task_id"]].append(
                    (strict_pass, float(r["cost_usd"]), float(r["wall_s"]))
                )
        b6_by_arm[arm] = by_task
        k_sum = sum(x[0] for v in by_task.values() for x in v)
        n_sum = sum(len(v) for v in by_task.values())
        expected_k = b6_summary[arm]["strict_passes"]
        _check_passes(f"B6 {arm}", k_sum, expected_k)
        cluster_means = [sum(x[0] for x in v) / len(v) for v in by_task.values()]
        w_lo, w_hi = wilson_ci(k_sum, n_sum)
        c_lo, c_hi = cluster_bootstrap_ci(cluster_means, rng)
        out["ocma2_b6"][arm] = {
            "k": k_sum,
            "n": n_sum,
            "n_clusters": len(by_task),
            "rate": k_sum / n_sum,
            "wilson_95": [w_lo, w_hi],
            "cluster_boot_95": [c_lo, c_hi],
        }

    b6_clusters = sorted(b6_by_arm["A2"].keys())
    out["ocma2_b6_paired"] = {
        "R_comp_vs_D2star": paired_cluster_contrast(b6_clusters, b6_by_arm["R_comp"], b6_by_arm["D2*"], paired_rng),
        "A2_vs_D2star": paired_cluster_contrast(b6_clusters, b6_by_arm["A2"], b6_by_arm["D2*"], paired_rng),
        "R_ast_vs_A2": paired_cluster_contrast(b6_clusters, b6_by_arm["R_ast"], b6_by_arm["A2"], paired_rng),
    }

    # 3. Exp C (10 historical commits x 2 seeds x 3 arms)
    expc_expected = {"A2": 16, "A2_verify": 17, "E_cond_v2": 16}
    expc_rows = [
        json.loads(line)
        for line in (root / "evidence/ocma3_escalation/exp_c_historical_receipts.jsonl").read_text().splitlines()
        if line.strip()
    ]

    expc_by_arm: dict[str, dict[str, list[tuple[int, float, float]]]] = {}
    out["exp_c"] = {}
    for arm in ["A2", "A2_verify", "E_cond_v2"]:
        by_task = defaultdict(list)
        for r in expc_rows:
            if r["arm"] == arm:
                by_task[r["task_id"]].append(
                    (int(bool(r["final_hidden_pass"])), float(r["cost_usd"]), float(r["wall_s"]))
                )
        expc_by_arm[arm] = by_task
        k_sum = sum(x[0] for v in by_task.values() for x in v)
        n_sum = sum(len(v) for v in by_task.values())
        expected_k = expc_expected[arm]
        _check_passes(f"Exp C {arm}", k_sum, expected_k)
        cluster_means = [sum(x[0] for x in v) / len(v) for v in by_task.values()]
        w_lo, w_hi = wilson_ci(k_sum, n_sum)
        c_lo, c_hi = cluster_bootstrap_ci(cluster_means, rng)
        out["exp_c"][arm] = {
            "k": k_sum,
            "n": n_sum,
            "n_clusters": len(by_task),
            "rate": k_sum / n_sum,
            "wilson_95": [w_lo, w_hi],
            "cluster_boot_95": [c_lo, c_hi],
        }

    expc_clusters = sorted(expc_by_arm["A2"].keys())
    out["exp_c_paired"] = {
        "E_cond_v2_vs_A2": paired_cluster_contrast(expc_clusters, expc_by_arm["E_cond_v2"], expc_by_arm["A2"], paired_rng),
        "E_cond_v2_vs_A2_verify": paired_cluster_contrast(expc_clusters, expc_by_arm["E_cond_v2"], expc_by_arm["A2_verify"], paired_rng),
        "A2_verify_vs_A2": paired_cluster_contrast(expc_clusters, expc_by_arm["A2_verify"], expc_by_arm["A2"], paired_rng),
    }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help=f"the archived result is {DEFAULT_OUT.name}")
    args = parser.parse_args()
    out = compute_all(ROOT)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2) + "\n")
    print(f"WROTE {args.output.relative_to(ROOT) if args.output.is_relative_to(ROOT) else args.output}")


if __name__ == "__main__":
    main()
