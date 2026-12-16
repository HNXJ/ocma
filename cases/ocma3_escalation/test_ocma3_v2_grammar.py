"""Deterministic tests for OCMA-3 Q24 v2 reasoning-difficulty grammar, 4-sentinel oracles, and auditor sentinels."""
from __future__ import annotations

from cases.ocma3_escalation.bank_q24_v2 import Q24_V2_TASKS
from cases.ocma3_escalation.grammar_v2 import (
    prepare_v2_auditor_sentinels,
    validate_grammar_v2,
    verify_v2_oracles,
)


def test_v2_grammar_oracles_and_sentinels(tmp_path):
    g = validate_grammar_v2(Q24_V2_TASKS)
    assert g["n_tasks"] == 24
    assert g["hard_multifile_ref"] >= 10
    assert g["untouched_helper_count"] >= 10

    o = verify_v2_oracles(Q24_V2_TASKS)
    assert o["checked"] == 24
    assert o["baseline_local_pass_hard"] >= 12
    assert o["baseline_local_tests_pass_hard"] == o["baseline_local_pass_hard"]
    assert o["baseline_visible_checks_fail"] == 24
    assert len(o["stealth_caught_by_visible"]) >= 6
    assert len(o["stealth_escaped_visible"]) >= 6
    assert len(o["naive_escaped_visible"]) >= 9

    s = prepare_v2_auditor_sentinels(Q24_V2_TASKS, manifest_out=tmp_path / "manifest.json")
    assert s["n_bundles"] == 66
    assert s["max_post_strip_leak_hits"] == 0
