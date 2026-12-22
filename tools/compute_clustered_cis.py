"""Compute task/commit-clustered marginal and paired 95% bootstrap CIs for OCMA-1, OCMA-2 B6, and Exp C."""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Callable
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
    """Compute paired cluster-bootstrap 95% CIs for Arm A minus Arm B over clusters that both arms ran.

    Each row tuple is (pass_flag, cost_usd, wall_s).
    """
    if not set(clusters) == arm_a_rows.keys() == arm_b_rows.keys():
        raise ValueError("a paired contrast needs the same clusters in both arms")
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
    # A resample in which arm B passes nothing has no finite ratio: it counts as infinite if arm A passes something and
    # as undefined if not. A limit is None when it is infinite, and both are None when any resample is undefined.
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


Clusters = dict[str, list[tuple[int, float, float]]]


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _arm(name: str, rows: list[dict], arm: str, passed: Callable[[dict], bool], n_tasks: int, n_seeds: int, passes: int) -> Clusters:
    """One arm's (pass, usd, wall) rows by task, tasks sorted, so that a seeded resample does not follow receipt order.

    Raise unless the receipts are the design: each of n_tasks run once with each of n_seeds seeds, `passes` of them passing.
    """
    mine = sorted((r for r in rows if r["arm"] == arm), key=lambda r: (r["task_id"], r["seed"]))
    by_task: Clusters = {}
    for r in mine:
        by_task.setdefault(r["task_id"], []).append((int(passed(r)), float(r["cost_usd"]), float(r["wall_s"])))
    cells = {(r["task_id"], r["seed"]) for r in mine}
    if not len(mine) == len(cells) == n_tasks * n_seeds or [len(v) for v in by_task.values()] != [n_seeds] * n_tasks:
        raise ValueError(f"{name} {arm}: {len(mine)} receipts of {len(cells)} runs, {n_tasks} tasks x {n_seeds} seeds expected")
    if (k := sum(x[0] for v in by_task.values() for x in v)) != passes:
        raise ValueError(f"{name} {arm}: {k} passes in the receipts, {passes} in the summary")
    return by_task


def _marginal(by_task: Clusters, rng: np.random.Generator) -> dict[str, object]:
    k, n = sum(x[0] for v in by_task.values() for x in v), sum(len(v) for v in by_task.values())
    return {
        "k": k,
        "n": n,
        "n_clusters": len(by_task),
        "rate": k / n,
        "wilson_95": list(wilson_ci(k, n)),
        "cluster_boot_95": list(cluster_bootstrap_ci([sum(x[0] for x in v) / len(v) for v in by_task.values()], rng)),
    }


def _strict_pass(r: dict) -> bool:
    return bool(r["l1_l2_pass"]) and not r["budget_exhausted"]


def compute_all(root: Path = ROOT) -> dict[str, object]:
    """Compute marginal and paired task/commit-clustered bootstrap CIs from canonical receipts."""
    rng = np.random.default_rng(np.random.SeedSequence(20261209))
    paired_rng = np.random.default_rng(np.random.SeedSequence(2026120901))
    ocma1 = json.loads((root / "evidence/ocma1_eval/confirmatory/analysis_summary.json").read_text())["arms"]
    b6 = json.loads((root / "evidence/ocma2_routing/b6_confirmatory/analysis_option_b.json").read_text())["arm_summary"]
    studies = [  # key, receipts, tasks, seeds, pass rule, passes per arm, paired contrasts; the order fixes the random draws
        ("ocma1", "evidence/ocma1_eval/confirmatory/receipts.jsonl", 18, 3, _strict_pass,
         {arm: ocma1[arm]["passes"] for arm in ("A1", "A2", "B", "C", "D0", "D1", "D2")},
         {"A2_vs_C": ("A2", "C"), "D2_vs_C": ("D2", "C"), "D2_vs_A2": ("D2", "A2")}),
        ("ocma2_b6", "evidence/ocma2_routing/b6_confirmatory/receipts.jsonl", 108, 2, _strict_pass,
         {arm: b6[arm]["strict_passes"] for arm in ("A2", "D0", "D2*", "R_comp", "R_ast")},
         {"R_comp_vs_D2star": ("R_comp", "D2*"), "A2_vs_D2star": ("A2", "D2*"), "R_ast_vs_A2": ("R_ast", "A2")}),
        ("exp_c", "evidence/ocma3_escalation/exp_c_historical_receipts.jsonl", 10, 2, lambda r: bool(r["final_hidden_pass"]),
         {"A2": 16, "A2_verify": 17, "E_cond_v2": 16},
         {"E_cond_v2_vs_A2": ("E_cond_v2", "A2"), "E_cond_v2_vs_A2_verify": ("E_cond_v2", "A2_verify"),
          "A2_verify_vs_A2": ("A2_verify", "A2")}),
    ]
    out: dict[str, object] = {}
    for key, receipts, n_tasks, n_seeds, passed, passes, pairs in studies:
        rows = _read(root / receipts)
        arms = {arm: _arm(key, rows, arm, passed, n_tasks, n_seeds, k) for arm, k in passes.items()}
        out[key] = {arm: _marginal(by_task, rng) for arm, by_task in arms.items()}
        out[f"{key}_paired"] = {
            name: paired_cluster_contrast(list(arms[a]), arms[a], arms[b], paired_rng) for name, (a, b) in pairs.items()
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
