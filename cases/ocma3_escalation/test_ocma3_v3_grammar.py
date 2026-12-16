"""Tests for OCMA-3 Q24 v3 multi-module non-recipe grammar, 4-sentinel oracles, and sentinel leak stripping."""
from __future__ import annotations

from cases.ocma3_escalation.bank_q24_v3 import Q24_V3_TASKS
from cases.ocma3_escalation.grammar_v3 import (
    prepare_v3_auditor_sentinels,
    validate_grammar_v3,
    verify_v3_oracles,
)


def test_q24_v3_grammar_oracles_and_sentinels(tmp_path):
    g = validate_grammar_v3(Q24_V3_TASKS)
    assert g["n_tasks"] == 24
    assert g["hard_multifile_ref"] == 18
    assert g["untouched_helper_count"] >= 12
    assert g["min_hard_src_files"] >= 4
    assert g["min_hard_src_loc"] >= 40

    o = verify_v3_oracles(Q24_V3_TASKS)
    assert o["checked"] == 24
    assert o["baseline_local_tests_pass_hard"] >= 14
    assert o["baseline_visible_checks_fail"] == 24
    assert len(o["stealth_caught_by_visible"]) >= 6
    assert len(o["stealth_escaped_visible"]) >= 6
    assert len(o["naive_escaped_visible"]) >= 10

    manifest = prepare_v3_auditor_sentinels(Q24_V3_TASKS, manifest_out=tmp_path / "v3_manifest.json")
    assert manifest["n_bundles"] == 66
    assert manifest["max_post_strip_leak_hits"] == 0
