"""Targeted regression tests for check_config, ontology_graph, and adaptive_horizon edge cases."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from tools import adaptive_horizon, check_config, ontology_graph


def test_check_config_rejects_bool_nan_and_inverted_groups(tmp_path: Path):
    base = Path(__file__).resolve().parents[1] / "configs" / "ocma-jaxfne.json"
    cfg = json.loads(base.read_text(encoding="utf-8"))
    cfg["agreement"]["shuffles"] = True
    cfg["runner"]["groups"] = {"g1": [2, 1], "g2": [1, len(cfg["runner"]["keys"])]}
    cfg["runner"]["raters_per_unit"] = True
    cfg["runner"]["units_per_packet"] = True
    p = tmp_path / "cfg.json"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    probs = check_config.problems(p)
    assert any("shuffles" in x for x in probs), probs
    assert any("runner.groups" in x for x in probs), probs
    assert any("raters_per_unit" in x for x in probs), probs
    assert any("units_per_packet" in x for x in probs), probs

    cfg["agreement"]["shuffles"] = math.nan
    p2 = tmp_path / "cfg_nan.json"
    p2.write_text(json.dumps(cfg, allow_nan=True), encoding="utf-8")
    probs2 = check_config.problems(p2)
    assert any("shuffles" in x for x in probs2), probs2


def test_adaptive_horizon_rejects_negative_or_nan_cost_when_budget_unbounded():
    t = adaptive_horizon.HorizonTask(
        task_id="t1",
        title="neg-cost",
        status="pending",
        authorized=True,
        owner_blocked=False,
        dependencies=(),
        estimated_cost=-1.0,
        priority=1,
    )
    with pytest.raises(ValueError):
        adaptive_horizon.next_ready_task([t], budget_remaining=None)

    t_nan = adaptive_horizon.HorizonTask(
        task_id="t2",
        title="nan-cost",
        status="pending",
        authorized=True,
        owner_blocked=False,
        dependencies=(),
        estimated_cost=math.nan,
        priority=1,
    )
    with pytest.raises(ValueError):
        adaptive_horizon.next_ready_task([t_nan], budget_remaining=None)


def test_ontology_graph_evaluate_report_refuses_a_proposition_without_a_version(tmp_path: Path):
    graph = {
        "propositions": [{"id": "P1", "claim": "demo"}],
        "evidence": [],
        "artifacts": [],
        "relations": [],
    }
    with pytest.raises(ontology_graph.OntologyGraphError, match="no current version for 'P1'"):
        ontology_graph.evaluate_report(graph, tmp_path)
    graph["propositions"][0]["version"] = "v2"
    assert ontology_graph.evaluate_report(graph, tmp_path)["diagnostics"]["P1"]["requested_version"] == "v2"


def test_ontology_graph_cli_handles_error_cleanly(tmp_path: Path):
    import subprocess
    import sys

    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    r = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "ontology_graph.py"), str(bad)],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 1
    assert "ERROR:" in r.stderr
    assert "NameError" not in r.stderr
