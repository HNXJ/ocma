"""Regression tests for clustered and paired-contrast bootstrap receipts."""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

import pytest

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
        pytest.skip("numpy required for compute_clustered_cis recomputation")
    assert compute_all(ROOT) == stored


RECEIPTS = {"ocma1": "evidence/ocma1_eval/confirmatory/receipts.jsonl",
            "b6": "evidence/ocma2_routing/b6_confirmatory/receipts.jsonl",
            "exp_c": "evidence/ocma3_escalation/exp_c_historical_receipts.jsonl"}


def _tree(tmp_path: Path, change) -> Path:
    """A copy of what compute_all reads, with change(study, lines) applied to each receipt file."""
    for rel in ("evidence/ocma1_eval/confirmatory/analysis_summary.json", "evidence/ocma2_routing/b6_confirmatory/analysis_option_b.json"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes((ROOT / rel).read_bytes())
    for study, rel in RECEIPTS.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("\n".join(change(study, (ROOT / rel).read_text().splitlines())) + "\n")
    return tmp_path


def test_intervals_do_not_depend_on_the_order_of_the_receipts(tmp_path) -> None:
    pytest.importorskip("numpy")
    from tools.compute_clustered_cis import compute_all
    rng = random.Random(1)
    stored = json.loads((ROOT / "evidence/ocma1_cross_project/ocma_clustered_cis_2026-12-09.json").read_text())
    assert compute_all(_tree(tmp_path, lambda _, lines: rng.sample(lines, len(lines)))) == stored


@pytest.mark.parametrize("study", RECEIPTS)
@pytest.mark.parametrize("fault", ["dropped", "repeated"])
def test_a_missing_or_repeated_failure_is_noticed(tmp_path, study, fault) -> None:
    """A lost failure raises the pass rate and leaves the number of passes as it was."""
    pytest.importorskip("numpy")
    from tools.compute_clustered_cis import compute_all

    def change(name, lines):
        if name != study:
            return lines
        passed = "final_hidden_pass" if study == "exp_c" else "l1_l2_pass"
        i = next(i for i, x in enumerate(lines) if json.loads(x)["arm"] == "A2" and not json.loads(x)[passed])
        return lines[:i] + lines[i + 1:] if fault == "dropped" else [*lines, lines[i]]

    with pytest.raises(ValueError, match="receipt"):
        compute_all(_tree(tmp_path, change))


def test_a_paired_contrast_needs_the_same_clusters_in_both_arms() -> None:
    np = pytest.importorskip("numpy")
    from tools.compute_clustered_cis import paired_cluster_contrast
    row = [(1, 0.5, 1.0)]
    for a, b in (({"t": row}, {"t": row, "u": row}), ({"t": row, "u": row}, {"t": row})):
        with pytest.raises(ValueError, match="same clusters"):
            paired_cluster_contrast(["t"], a, b, np.random.default_rng(0), n_draws=10)


def test_pass_per_dollar_ratio_needs_positive_costs() -> None:
    np = pytest.importorskip("numpy")
    from tools.compute_clustered_cis import paired_cluster_contrast

    paid = {"t": [(1, 0.5, 1.0)]}
    for cost in (0.0, float("nan")):
        with pytest.raises(ValueError, match="cost"):
            paired_cluster_contrast(["t"], {"t": [(1, cost, 1.0)]}, paid, np.random.default_rng(0), n_draws=10)
    never = {"t": [(0, 0.5, 1.0)]}  # the other arm never passes: the ratio is undefined, not a huge number
    out = paired_cluster_contrast(["t"], paid, never, np.random.default_rng(0), n_draws=10)
    assert (out["e_agg_ratio"], out["e_agg_ratio_ci95"]) == (None, [None, None])
    assert out["delta_pass_rate"] == 1.0
