"""Tests for tools/ontology_graph.py covering XFER-10, LANSA, JNWB, and adversarial controls."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import pytest

from tools.ontology_graph import (
    OntologyGraphError,
    evaluate_report,
    evaluate_statuses,
    replay_trajectory,
    validate_graph,
    validate_transition,
)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence" / "ocma1_cross_project"
XFER10_PATH = EVIDENCE_DIR / "xfer10_ontology_graph.json"
LANSA_PATH = EVIDENCE_DIR / "lansa_identifiability_ontology_graph.json"
JNWB_PATH = EVIDENCE_DIR / "jnwb_numerical_ontology_graph.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_real_domain_graphs_and_trajectories() -> None:
    xfer10 = _load(XFER10_PATH)
    report_x = evaluate_report(xfer10, ROOT)
    assert report_x["ok"] is True
    assert report_x["structural_valid"] is True
    assert report_x["semantic_truth_certified"] is False
    assert len(report_x["trajectory"]) == 6
    assert report_x["statuses"] == {"Q_expm1": "VERIFIED", "P_HH": "VERIFIED"}

    lansa = _load(LANSA_PATH)
    report_l = evaluate_report(lansa, ROOT)
    assert report_l["structural_valid"] is True
    assert report_l["semantic_truth_certified"] is False
    assert report_l["statuses"] == {
        "Q_lfp_matched_rank": "VERIFIED",
        "Q_lfp_subgrid_unique": "INVALIDATED_BY_CONTRADICTION",
        "Q_csd_snr_correlated": "VERIFIED",
        "P_lansa_v2_identifiability_taxonomy": "VERIFIED",
    }

    jnwb = _load(JNWB_PATH)
    report_j = evaluate_report(jnwb, ROOT)
    assert report_j["structural_valid"] is True
    assert report_j["semantic_truth_certified"] is False
    assert len(report_j["trajectory"]) == 2
    assert report_j["statuses"] == {
        "Q_adex2comp_nwb_lossless": "VERIFIED",
        "P_dev_nwb_interop": "VERIFIED",
        "P_pypi_0_2_20_release_compat": "SCOPE_MISMATCH",
    }


def test_adversarial_circular_support_rejected() -> None:
    # Self-loop: Q_expm1 -> Q_expm1
    g_self = _load(XFER10_PATH)
    g_self["relations"].append({"type": "DependsOn", "source": "Q_expm1", "target": "Q_expm1"})
    with pytest.raises(OntologyGraphError, match="self-loop"):
        validate_graph(g_self, ROOT)

    # 2-cycle: P_HH -> Q_expm1 -> P_HH
    g_two = _load(XFER10_PATH)
    g_two["relations"].append({"type": "DependsOn", "source": "Q_expm1", "target": "P_HH"})
    with pytest.raises(OntologyGraphError, match="cycle"):
        validate_graph(g_two, ROOT)

    # 3-cycle: P3 -> P_HH -> Q_expm1 -> P3
    g_three = _load(XFER10_PATH)
    g_three["propositions"].append({"id": "P3", "statement": "Third node", "version": "8e601272"})
    g_three["relations"].extend([
        {"type": "DependsOn", "source": "P3", "target": "P_HH"},
        {"type": "DependsOn", "source": "Q_expm1", "target": "P3"},
    ])
    with pytest.raises(OntologyGraphError, match="cycle"):
        validate_graph(g_three, ROOT)


def test_adversarial_missing_evidence_locators_and_duplicates_rejected() -> None:
    # Missing locator file
    g1 = _load(XFER10_PATH)
    g1["evidence"][0]["locators"] = ["repo:evidence/does_not_exist.md:1"]
    with pytest.raises(OntologyGraphError, match="missing"):
        validate_graph(g1, ROOT)

    # Out-of-range line number
    g2 = _load(XFER10_PATH)
    g2["evidence"][0]["locators"] = ["repo:method/ontology_core.md:999999"]
    with pytest.raises(OntologyGraphError, match="exceeds file length"):
        validate_graph(g2, ROOT)

    # Path escape outside repository root
    g3 = _load(XFER10_PATH)
    g3["evidence"][0]["locators"] = ["repo:../outside.txt"]
    with pytest.raises(OntologyGraphError, match="escapes repository root"):
        validate_graph(g3, ROOT)

    # Empty locators on evidence or artifact
    g4 = _load(XFER10_PATH)
    g4["artifacts"][0]["locators"] = []
    with pytest.raises(OntologyGraphError, match="non-empty 'locators'"):
        validate_graph(g4, ROOT)

    # Duplicate proposition ID
    g5 = _load(XFER10_PATH)
    g5["propositions"].append(copy.deepcopy(g5["propositions"][0]))
    with pytest.raises(OntologyGraphError, match="Duplicate propositions id"):
        validate_graph(g5, ROOT)


def test_adversarial_incomplete_qualification_is_unqualified() -> None:
    graph = _load(XFER10_PATH)
    graph["propositions"].append({"id": "P_partial", "statement": "Supports without Qualifies", "version": "v1"})
    graph["relations"].append({
        "type": "Supports",
        "source": "E_8e601272_hh",
        "target": "P_partial",
        "assumptions": "A",
        "method": "M",
        "version": "v1",
    })
    statuses = evaluate_statuses(graph, {"Q_expm1": "8e601272", "P_HH": "8e601272", "P_partial": "v1"})
    assert statuses["P_partial"] == "UNQUALIFIED"


def test_adversarial_contradictory_evidence_qualifications_and_transitions() -> None:
    # 3-node chain propagation of Contradicts
    g_chain = _load(XFER10_PATH)
    g_chain["propositions"].append({"id": "P_downstream", "statement": "Downstream claim", "version": "33772212"})
    g_chain["relations"].extend([
        {"type": "DependsOn", "source": "P_downstream", "target": "P_HH"},
        {
            "type": "Supports",
            "source": "E_8e601272_hh",
            "target": "P_downstream",
            "assumptions": "A",
            "method": "M",
            "version": "33772212",
        },
        {
            "type": "Qualifies",
            "source": "V_8e601272",
            "target": "P_downstream",
            "domain": "D",
            "tolerance": "T",
            "version": "33772212",
        },
    ])
    s_chain = evaluate_statuses(
        g_chain, {"Q_expm1": "33772212", "P_HH": "33772212", "P_downstream": "33772212"}
    )
    assert s_chain == {
        "Q_expm1": "INVALIDATED_BY_CONTRADICTION",
        "P_HH": "STALE_DEPENDENCY",
        "P_downstream": "STALE_DEPENDENCY",
    }

    # Conflicting Qualifies edges at the same version (one PASS, one FAIL) -> INVALIDATED_BY_CONTRADICTION
    g_conflict = _load(XFER10_PATH)
    g_conflict["relations"].append({
        "type": "Qualifies",
        "source": "V_8e601272",
        "target": "Q_expm1",
        "domain": "GPU gradient check",
        "domain_tags": ["cpu", "gpu", "float32", "float64"],
        "tolerance": "f32_grad_err <= 1e-5",
        "measured_tolerance": {"f32_val_err": 1e-7, "f32_grad_err": 9.0e-5},
        "outcome": "FAIL",
        "version": "8e601272",
    })
    assert evaluate_statuses(g_conflict, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "INVALIDATED_BY_CONTRADICTION",
        "P_HH": "STALE_DEPENDENCY",
    }

    # Deleting a Contradicts edge rejected
    prev_g = _load(XFER10_PATH)
    next_g = copy.deepcopy(prev_g)
    next_g["relations"] = [r for r in next_g["relations"] if r["type"] != "Contradicts"]
    with pytest.raises(OntologyGraphError, match="deleted recorded Contradicts"):
        validate_transition(prev_g, next_g, {"Q_expm1": "8e601272", "P_HH": "8e601272"})

    # False VERIFIED declaration rejected when status is STALE_DEPENDENCY
    next_false = copy.deepcopy(prev_g)
    next_false["propositions"][0]["declared_status"] = "INVALIDATED_BY_CONTRADICTION"
    with pytest.raises(OntologyGraphError, match="STALE_DEPENDENCY"):
        validate_transition(prev_g, next_false, {"Q_expm1": "33772212", "P_HH": "8e601272"})


def test_adversarial_mismatched_scope_and_tolerance() -> None:
    # Missing required_domain tag ('gpu' omitted)
    g_dom = _load(XFER10_PATH)
    for rel in g_dom["relations"]:
        if rel["type"] == "Qualifies" and rel["target"] == "Q_expm1" and rel["version"] == "8e601272":
            rel["domain_tags"] = ["cpu", "float32", "float64"]
    assert evaluate_statuses(g_dom, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "SCOPE_MISMATCH",
        "P_HH": "STALE_DEPENDENCY",
    }

    # Measured tolerance exceeds required_tolerance
    g_tol = _load(XFER10_PATH)
    for rel in g_tol["relations"]:
        if rel["type"] == "Qualifies" and rel["target"] == "Q_expm1" and rel["version"] == "8e601272":
            rel["measured_tolerance"] = {"f32_val_err": 1.45e-6, "f32_grad_err": 5.0e-5}
    assert evaluate_statuses(g_tol, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "SCOPE_MISMATCH",
        "P_HH": "STALE_DEPENDENCY",
    }

    # Missing required tolerance metric key
    g_missing_key = _load(XFER10_PATH)
    for rel in g_missing_key["relations"]:
        if rel["type"] == "Qualifies" and rel["target"] == "Q_expm1" and rel["version"] == "8e601272":
            rel["measured_tolerance"] = {"f32_val_err": 1.45e-6}
    assert evaluate_statuses(g_missing_key, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "SCOPE_MISMATCH",
        "P_HH": "STALE_DEPENDENCY",
    }

    # Non-finite tolerance rejected at validation
    g_nan = _load(XFER10_PATH)
    g_nan["propositions"][0]["required_tolerance"]["f32_val_err"] = float("nan")
    with pytest.raises(OntologyGraphError, match="finite >= 0.0"):
        validate_graph(g_nan, ROOT)


def test_adversarial_irrelevant_vs_relevant_version_changes() -> None:
    graph = _load(XFER10_PATH)
    graph["version_changes"]["8e601272_docs_2"] = {
        "base_version": "8e601272_docs",
        "changed_paths": ["docs/notes.md"],
    }
    graph["version_changes"]["8e601272_hh_touch"] = {
        "base_version": "8e601272_docs",
        "changed_paths": ["jaxfne/emitters_hh.py"],
    }

    # Multi-hop irrelevant changes preserve VERIFIED
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272_docs_2", "P_HH": "8e601272_docs_2"}
    ) == {"Q_expm1": "VERIFIED", "P_HH": "VERIFIED"}

    # Relevant change on Q_expm1 propagates STALE_DEPENDENCY to P_HH; both at touched version -> both STALE_VERSION
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272_hh_touch", "P_HH": "8e601272"}
    ) == {"Q_expm1": "STALE_VERSION", "P_HH": "STALE_DEPENDENCY"}
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272_hh_touch", "P_HH": "8e601272_hh_touch"}
    ) == {"Q_expm1": "STALE_VERSION", "P_HH": "STALE_VERSION"}

    # Fail-closed when watched_paths omitted
    g_no_watch = copy.deepcopy(graph)
    g_no_watch["propositions"][0].pop("watched_paths")
    assert evaluate_statuses(
        g_no_watch, {"Q_expm1": "8e601272_docs", "P_HH": "8e601272_docs"}
    ) == {"Q_expm1": "STALE_VERSION", "P_HH": "STALE_DEPENDENCY"}

    # Irrelevant change WITH explicit Contradicts at new version -> INVALIDATED_BY_CONTRADICTION
    g_contra_docs = copy.deepcopy(graph)
    g_contra_docs["relations"].append({
        "type": "Contradicts",
        "source": "E_33772212_ad_contra",
        "target": "Q_expm1",
        "assumptions": "New regression discovered",
        "method": "Oracle",
        "version": "8e601272_docs",
    })
    assert evaluate_statuses(
        g_contra_docs, {"Q_expm1": "8e601272_docs", "P_HH": "8e601272_docs"}
    ) == {"Q_expm1": "INVALIDATED_BY_CONTRADICTION", "P_HH": "STALE_DEPENDENCY"}

    # Circular version_changes chain rejected
    g_vc_cycle = copy.deepcopy(graph)
    g_vc_cycle["version_changes"]["vA"] = {"base_version": "vB", "changed_paths": ["README.md"]}
    g_vc_cycle["version_changes"]["vB"] = {"base_version": "vA", "changed_paths": ["README.md"]}
    with pytest.raises(OntologyGraphError, match="Circular version_changes"):
        validate_graph(g_vc_cycle, ROOT)


def test_trajectory_replay_rejects_tampered_expectation() -> None:
    graph = _load(XFER10_PATH)
    graph["trajectory"][2]["expected_statuses"]["P_HH"] = "VERIFIED"
    with pytest.raises(OntologyGraphError, match="declares VERIFIED|expected"):
        replay_trajectory(graph, ROOT)


def test_evidence_sha256_authenticity_verified_and_tamper_rejected(tmp_path: Path) -> None:
    import hashlib

    doc = tmp_path / "evidence.md"
    doc.write_bytes(b"verified measurement\n")
    digest = hashlib.sha256(b"verified measurement\n").hexdigest()
    graph = {
        "propositions": [{"id": "P1", "text": "Demo", "scope": "unit"}],
        "evidence": [{
            "id": "E1",
            "locators": ["repo:evidence.md:1"],
            "sha256": {"evidence.md": digest},
        }],
        "artifacts": [],
        "relations": [{
            "type": "Supports",
            "source": "E1",
            "target": "P1",
            "assumptions": "none",
            "method": "test",
            "version": "v1",
        }],
    }
    validate_graph(graph, tmp_path)
    assert evaluate_statuses(graph, {"P1": "v1"}) == {"P1": "UNQUALIFIED"}

    bad_graph = copy.deepcopy(graph)
    bad_graph["evidence"][0]["sha256"]["evidence.md"] = "0" * 64
    with pytest.raises(OntologyGraphError, match="sha256"):
        validate_graph(bad_graph, tmp_path)

    sub = tmp_path / "sub"
    sub.mkdir()
    esc_graph = copy.deepcopy(graph)
    esc_graph["evidence"][0]["locators"] = ["repo:evidence.md:1"]
    (sub / "evidence.md").write_bytes(b"verified measurement\n")
    esc_graph["evidence"][0]["sha256"] = {"../evidence.md": digest}
    with pytest.raises(OntologyGraphError, match="escapes repository root"):
        validate_graph(esc_graph, sub)


def test_unit_compatibility_required_vs_measured_units() -> None:
    graph = _load(XFER10_PATH)
    graph["propositions"][0]["required_units"] = {"voltage": "mV"}
    for rel in graph["relations"]:
        if rel["type"] == "Qualifies" and rel["target"] == "Q_expm1" and rel["version"] == "8e601272":
            rel["measured_units"] = {"voltage": "mV"}
    assert evaluate_statuses(graph, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "VERIFIED",
        "P_HH": "VERIFIED",
    }

    g_mismatch = copy.deepcopy(graph)
    for rel in g_mismatch["relations"]:
        if rel["type"] == "Qualifies" and rel["target"] == "Q_expm1" and rel["version"] == "8e601272":
            rel["measured_units"] = {"voltage": "V"}
    assert evaluate_statuses(g_mismatch, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "SCOPE_MISMATCH",
        "P_HH": "STALE_DEPENDENCY",
    }


def test_indirect_dependencies_external_version_propagation() -> None:
    graph = _load(XFER10_PATH)
    graph["propositions"][0]["indirect_dependencies"] = [
        {"repo": "jaxfne", "version": "0.5.12", "watched_paths": ["jaxfne/emitters_hh.py"]}
    ]
    graph["current_external_versions"] = {"jaxfne": "0.5.13"}
    graph["external_version_changes"] = {
        "jaxfne": {
            "0.5.13": {"base_version": "0.5.12", "changed_paths": ["jaxfne/docs.md"]}
        }
    }
    assert evaluate_statuses(graph, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "VERIFIED",
        "P_HH": "VERIFIED",
    }

    g_touched = copy.deepcopy(graph)
    g_touched.pop("trajectory", None)
    g_touched["external_version_changes"]["jaxfne"]["0.5.13"]["changed_paths"] = ["jaxfne/emitters_hh.py"]
    assert evaluate_statuses(g_touched, {"Q_expm1": "8e601272", "P_HH": "8e601272"}) == {
        "Q_expm1": "STALE_DEPENDENCY",
        "P_HH": "STALE_DEPENDENCY",
    }
    from tools.ontology_graph import evaluate_report

    rep = evaluate_report(g_touched, ROOT, {"Q_expm1": "8e601272", "P_HH": "8e601272"})
    assert rep["diagnostics"]["Q_expm1"]["base_status"] == "STALE_DEPENDENCY"


def test_depends_on_expected_status_for_negative_baseline() -> None:
    graph = _load(XFER10_PATH)
    graph["propositions"].append({"id": "P_neg", "text": "Negative baseline", "scope": "unit"})
    graph["relations"].append({
        "type": "Contradicts",
        "source": "E_33772212_ad_contra",
        "target": "P_neg",
        "assumptions": "Expected negative",
        "method": "test",
        "version": "8e601272",
    })
    graph["relations"].append({
        "type": "DependsOn",
        "source": "P_HH",
        "target": "P_neg",
        "assumptions": "Negative baseline must remain invalidated",
        "method": "test",
        "expected_status": "INVALIDATED_BY_CONTRADICTION",
    })
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272", "P_HH": "8e601272", "P_neg": "8e601272"}
    ) == {
        "Q_expm1": "VERIFIED",
        "P_HH": "VERIFIED",
        "P_neg": "INVALIDATED_BY_CONTRADICTION",
    }

    # If negative baseline unexpectedly becomes VERIFIED, P_HH degrades to STALE_DEPENDENCY
    g_flipped = copy.deepcopy(graph)
    g_flipped["relations"] = [
        r for r in g_flipped["relations"]
        if not (r["type"] == "Contradicts" and r["target"] == "P_neg")
    ]
    g_flipped["relations"].extend([
        {
            "type": "Supports",
            "source": "E_8e601272_pass",
            "target": "P_neg",
            "assumptions": "none",
            "method": "test",
            "version": "8e601272",
        },
        {
            "type": "Qualifies",
            "source": g_flipped["artifacts"][0]["id"],
            "target": "P_neg",
            "domain": "unit",
            "tolerance": "none",
            "version": "8e601272",
        },
    ])
    assert evaluate_statuses(
        g_flipped, {"Q_expm1": "8e601272", "P_HH": "8e601272", "P_neg": "8e601272"}
    ) == {
        "Q_expm1": "VERIFIED",
        "P_HH": "STALE_DEPENDENCY",
        "P_neg": "VERIFIED",
    }


def test_contradicts_preserved_as_stale_across_versions_and_qualifies_fail_invalidates() -> None:
    graph = _load(XFER10_PATH)
    # 1. Historical Contradicts-only proposition evaluated at new version -> STALE_VERSION (not UNQUALIFIED)
    graph["propositions"].append({"id": "P_hist_contra", "text": "Historical contradiction", "scope": "unit"})
    graph["relations"].append({
        "type": "Contradicts",
        "source": "E_33772212_ad_contra",
        "target": "P_hist_contra",
        "assumptions": "Fails at v1",
        "method": "test",
        "version": "33772212",
    })
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272", "P_HH": "8e601272", "P_hist_contra": "8e601272"}
    )["P_hist_contra"] == "STALE_VERSION"

    # 2. Qualifies(outcome="FAIL") at eff_version -> INVALIDATED_BY_CONTRADICTION (with or without Supports)
    graph["propositions"].append({"id": "P_qfail_only", "text": "Qualifies fail only", "scope": "unit"})
    graph["relations"].append({
        "type": "Qualifies",
        "source": graph["artifacts"][0]["id"],
        "target": "P_qfail_only",
        "domain": "unit",
        "tolerance": "none",
        "outcome": "FAIL",
        "version": "8e601272",
    })
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272", "P_HH": "8e601272", "P_hist_contra": "8e601272", "P_qfail_only": "8e601272"}
    )["P_qfail_only"] == "INVALIDATED_BY_CONTRADICTION"

    graph["relations"].append({
        "type": "Supports",
        "source": "E_8e601272_pass",
        "target": "P_qfail_only",
        "assumptions": "none",
        "method": "test",
        "version": "8e601272",
    })
    assert evaluate_statuses(
        graph, {"Q_expm1": "8e601272", "P_HH": "8e601272", "P_hist_contra": "8e601272", "P_qfail_only": "8e601272"}
    )["P_qfail_only"] == "INVALIDATED_BY_CONTRADICTION"


@pytest.mark.parametrize("changed, watched, expected", [
    ("./method/a.md", "method", True),
    ("method", "method/a.md", True),
    (".github/ci.yml", "github", False),
    ("../data/x", "data", False),
    (".env", "env", False),
    ("methods/a.md", "method", False),
])
def test_paths_overlap_compares_path_components(changed, watched, expected):
    from tools.ontology_graph import _paths_overlap
    assert _paths_overlap(changed, watched) is expected


def _chain(n: int) -> dict:
    """n propositions, each supported and qualified, each depending on the next."""
    rels = [{"type": "DependsOn", "source": f"P{i}", "target": f"P{i + 1}"} for i in range(n - 1)]
    for i in range(n):
        rels.append({"type": "Supports", "source": "E", "target": f"P{i}", "assumptions": "a", "method": "m", "version": "v1"})
        rels.append({"type": "Qualifies", "source": "A", "target": f"P{i}", "domain": "d", "tolerance": "t", "version": "v1"})
    return {"propositions": [{"id": f"P{i}"} for i in range(n)], "relations": rels,
            "evidence": [{"id": "E", "locators": ["repo:README.md:1", "repo:README.md:2"]}],
            "artifacts": [{"id": "A", "locators": ["repo:README.md"]}]}


def test_long_dependency_chain_is_evaluated_and_its_cycle_named():
    graph = _chain(3000)  # deeper than the interpreter's recursion limit
    validate_graph(graph, ROOT)
    assert set(evaluate_statuses(graph, {p["id"]: "v1" for p in graph["propositions"]}).values()) == {"VERIFIED"}
    graph["relations"].append({"type": "DependsOn", "source": "P2", "target": "P0"})
    with pytest.raises(OntologyGraphError, match="cycle detected: (P0 -> P1 -> P2 -> P0|P1 -> P2 -> P0 -> P1|P2 -> P0 -> P1 -> P2)"):
        validate_graph(graph, ROOT)


def test_each_file_is_read_once(monkeypatch):
    reads = []
    real = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: reads.append(self) or real(self))
    validate_graph(_chain(3), ROOT)
    assert len(reads) == 1
