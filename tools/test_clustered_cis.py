"""Regression tests for clustered and paired-contrast bootstrap receipts."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_clustered_and_paired_cis_match_canonical_receipt() -> None:
    receipt_path = ROOT / "evidence" / "ocma1_cross_project" / "ocma_clustered_cis_2026-12-09.json"
    stored = json.loads(receipt_path.read_text())

    # Cross-check raw receipt counts with stdlib Python (no numpy required)
    ocma1_rows = [
        json.loads(line)
        for line in (ROOT / "evidence/ocma1_eval/confirmatory/receipts.jsonl").read_text().splitlines()
        if line.strip()
    ]
    a2_by_task: dict[str, list[int]] = defaultdict(list)
    for r in ocma1_rows:
        if r["arm"] == "A2":
            a2_by_task[r["task_id"]].append(int(bool(r["l1_l2_pass"]) and not bool(r["budget_exhausted"])))
    assert len(a2_by_task) == stored["ocma1"]["A2"]["n_clusters"] == 18
    assert sum(sum(v) for v in a2_by_task.values()) == stored["ocma1"]["A2"]["k"] == 39

    assert stored["ocma2_b6"]["A2"]["k"] == 184
    assert stored["ocma2_b6"]["A2"]["n_clusters"] == 108
    assert stored["exp_c"]["E_cond_v2"]["k"] == 16
    assert stored["exp_c"]["E_cond_v2"]["n_clusters"] == 10

    a2_vs_c = stored["ocma1_paired"]["A2_vs_C"]
    assert a2_vs_c["delta_pass_rate"] == 0.0
    assert 25.0 < a2_vs_c["e_agg_ratio"] < 35.0
    assert a2_vs_c["e_agg_ratio_ci95"][0] > 20.0

    ec_vs_a2v = stored["exp_c_paired"]["E_cond_v2_vs_A2_verify"]
    assert ec_vs_a2v["delta_usd_per_trial"] > 0.0
    assert ec_vs_a2v["delta_usd_per_trial_ci95"][0] > 0.0
    assert ec_vs_a2v["delta_wall_s_per_trial_ci95"][0] > 0.0

    try:
        from tools.compute_clustered_cis import compute_all
    except ModuleNotFoundError:
        import pytest

        pytest.skip("numpy required for compute_clustered_cis recomputation")
    assert compute_all(ROOT) == stored


def test_pass_per_dollar_ratio_needs_positive_costs() -> None:
    import pytest
    np = pytest.importorskip("numpy")
    from tools.compute_clustered_cis import paired_cluster_contrast

    free, paid = {"t": [(1, 0.0, 1.0)]}, {"t": [(1, 0.5, 1.0)]}
    with pytest.raises(ValueError, match="cost"):
        paired_cluster_contrast(["t"], free, paid, np.random.default_rng(0), n_draws=10)
