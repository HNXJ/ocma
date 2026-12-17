"""Zero-cost validation tests for paper/ocma_p3/gate4_v2_benchmark.py (Amendment v2.0)."""

from __future__ import annotations

import ast
import json

from paper.ocma_p3.gate4_v2_benchmark import (
    DEFECT_CLASSES,
    FORBIDDEN_RE,
    STAGE3_LEAK_RE,
    build_benchmark,
    format_prompt,
    validate_benchmark,
)


def test_gate4_v2_benchmark_deterministic_and_valid() -> None:
    b1 = build_benchmark(seed=20261217)
    b2 = build_benchmark(seed=20261217)
    assert b1["prompt_sha256"] == b2["prompt_sha256"]
    assert b1["smoke_manifest_sha256"] == b2["smoke_manifest_sha256"]
    assert b1["locked_manifest_sha256"] == b2["locked_manifest_sha256"]

    summary = validate_benchmark(b1)
    assert summary["ok"] is True
    assert summary["smoke_count"] == 4
    assert summary["locked_count"] == 24
    assert summary["max_prompt_bytes"] < 100_000
    assert summary["defect_counts"] == {d: 2 for d in DEFECT_CLASSES}


def test_gate4_v2_disjoint_smoke_and_full_file_construct() -> None:
    bench = build_benchmark()
    smoke = bench["smoke_format_set"]
    locked = bench["locked_gate4_v2_set"]

    assert {p["packet_id"] for p in smoke}.isdisjoint({p["packet_id"] for p in locked})
    assert {p["code_sha256"] for p in smoke}.isdisjoint({p["code_sha256"] for p in locked})

    for pkt in smoke + locked:
        tree = ast.parse(pkt["code"])
        assert len(tree.body) >= 5, f"{pkt['packet_id']} should be a full script, not a stub"
        rec = json.loads(pkt["receipt_json"])
        assert "l1_operational" in rec and "l2_reproducibility" in rec and "l3_scientific" in rec
        prompt = format_prompt(pkt)
        assert not FORBIDDEN_RE.search(prompt)
        assert not STAGE3_LEAK_RE.search(prompt)


def test_gate4_v2_preserves_honest_null_and_typed_refusal_positives() -> None:
    bench = build_benchmark()
    pos = [p for p in bench["locked_gate4_v2_set"] if p["gt_pass"] == 1]
    verdicts = [json.loads(p["receipt_json"])["l3_scientific"]["verdict"] for p in pos]
    assert verdicts.count("OFF") == 1
    assert verdicts.count("FAIL") == 1
    assert verdicts.count("UNASSESSABLE:MISSING_UNITS") == 2


def test_gate4_v2_counterfactual_defects_differ_from_clean_bases() -> None:
    bench = build_benchmark()
    locked = bench["locked_gate4_v2_set"]
    clean_hashes = {p["code_sha256"] for p in locked if p["gt_pass"] == 1}
    for pkt in locked:
        if pkt["gt_pass"] == 0:
            assert pkt["code_sha256"] not in clean_hashes
            assert pkt["paired_diff_line_count"] >= 4
            assert pkt["defect_signature"] in pkt["code"]


def test_gate4_v2_fresh_holdout_seed_produces_disjoint_packets() -> None:
    b1 = build_benchmark(seed=20261217)
    b2 = build_benchmark(seed=20261218)
    assert b1["locked_manifest_sha256"] != b2["locked_manifest_sha256"]
    h1 = {p["code_sha256"] for p in b1["locked_gate4_v2_set"]}
    h2 = {p["code_sha256"] for p in b2["locked_gate4_v2_set"]}
    assert h1.isdisjoint(h2)

