"""Zero-cost validation tests for paper/ocma_p3/gate4_v2_benchmark.py (Amendment v2.0)."""

from __future__ import annotations

import ast
import copy
import functools
import itertools
import json
from pathlib import Path

import pytest

from paper.ocma_p3.gate4_v2_benchmark import (
    ADJUDICATION_PROMPT_V2,
    ADJUDICATION_PROMPT_V2_2,
    DEFECT_CLASSES,
    FORBIDDEN_RE,
    GATE4_MAX_BUDGET_CREDITS,
    LOCKED_GATE4_MANIFEST_SHA256,
    LOCKED_PROMPT_SHA256,
    LOCKED_PROMPT_V2_2_SHA256,
    LOCKED_SMOKE_MANIFEST_SHA256,
    LOCKED_V2_2B_GATE4_MANIFEST_SHA256,
    LOCKED_V2_2B_SEED,
    LOCKED_V2_2B_SMOKE_MANIFEST_SHA256,
    STAGE3_LEAK_RE,
    _base_archetype_b_v2_2b,
    build_benchmark,
    clopper_pearson_ci,
    format_prompt,
    parse_agy_json,
    parse_copilot_ndjson,
    parse_strict_adjudication_output,
    run_gate4_v2_single_shot,
    score_gate4_v2_run,
    validate_benchmark,
)


_fresh_build = build_benchmark
_built = functools.lru_cache(maxsize=None)(_fresh_build)


def build_benchmark(seed: int = 20261217, generator_version: str = "v2.0") -> dict:
    """The build is deterministic (first test), so each seed and version is built once and copied."""
    return copy.deepcopy(_built(seed, generator_version))


@pytest.fixture(autouse=True)
def _reuse_builds(monkeypatch):
    monkeypatch.setattr("paper.ocma_p3.gate4_v2_benchmark.build_benchmark", build_benchmark)


def test_gate4_v2_benchmark_deterministic_and_valid() -> None:
    b1 = _fresh_build(seed=20261217)
    b2 = _fresh_build(seed=20261217)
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


def test_p3_v21_n6_sign_flip_attainability_and_holm_unattainability() -> None:
    """Verify exact two-sided sign-flip attainability for n=6 across k0 zeros and 5+/1- splits."""

    def exact_two_sided_p(diffs: list[float]) -> float:
        obs = abs(sum(diffs))
        extreme = 0
        total = 1 << len(diffs)
        for signs in itertools.product((-1, 1), repeat=len(diffs)):
            val = abs(sum(s * d for s, d in zip(signs, diffs)))
            if val >= obs - 1e-12:
                extreme += 1
        return extreme / total

    # k0 = 0, 6/6 unanimous -> 2/64 = 0.03125 <= 0.05 (Tier 1 attainable, Holm K=3 alpha/3=0.01667 UNATTAINABLE)
    p_k0 = exact_two_sided_p([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    assert p_k0 == pytest.approx(2 / 64)
    assert p_k0 <= 0.05
    assert p_k0 > 0.05 / 3 and p_k0 > 0.05 / 2

    # k0 = 0, 5+ / 1- (even with smallest possible negative magnitude) -> >= 4/64 = 0.0625 > 0.05
    p_5pos_1neg = exact_two_sided_p([1.0, 1.0, 1.0, 1.0, 1.0, -1 / 3])
    assert p_5pos_1neg >= 4 / 64 - 1e-12
    assert p_5pos_1neg > 0.05

    # k0 = 1 zero difference -> min two-sided p = 2/32 = 0.0625 > 0.05 (Tier 1 unattainable)
    assert exact_two_sided_p([1.0, 1.0, 1.0, 1.0, 1.0, 0.0]) == pytest.approx(2 / 32)
    # k0 = 2 zero differences -> min two-sided p = 2/16 = 0.125 > 0.05
    assert exact_two_sided_p([1.0, 1.0, 1.0, 1.0, 0.0, 0.0]) == pytest.approx(2 / 16)
    # n_nz = 7 strictly non-zero -> 2/128 = 0.015625 <= 0.05/3 (Holm K=3 attainable)
    assert exact_two_sided_p([1.0] * 7) == pytest.approx(2 / 128)
    assert exact_two_sided_p([1.0] * 7) <= 0.05 / 3


def test_clopper_pearson_ci_exact_reference_bounds() -> None:
    assert clopper_pearson_ci(12, 12) == (0.7354, 1.0)
    assert clopper_pearson_ci(11, 12) == (0.6152, 0.9979)
    assert clopper_pearson_ci(0, 12) == (0.0, 0.2646)
    assert clopper_pearson_ci(2, 2) == (0.1581, 1.0)


def test_strict_adjudication_parser_preserves_malformed_as_invalid_test() -> None:
    valid_raw = json.dumps({"packet_id": "CAL2-01", "pass": 1, "defect_class": "NONE", "reason": "All invariants pass."})
    ok = parse_strict_adjudication_output(valid_raw, "CAL2-01")
    assert ok["status"] == "VALID" and ok["pass"] == 1

    for bad_raw in (
        f"Let me inspect the files.\n{valid_raw}",
        f"```json\n{valid_raw}\n```",
        json.dumps({"packet_id": "CAL2-02", "pass": 1, "defect_class": "NONE", "reason": "wrong id"}),
        json.dumps({"packet_id": "CAL2-01", "pass": True, "defect_class": "NONE", "reason": "bool pass"}),
        "",
    ):
        res = parse_strict_adjudication_output(bad_raw, "CAL2-01")
        assert res["status"] == "INVALID_TEST"
        assert res["pass"] is None
        assert res["raw_output"] == bad_raw


def test_gate4_v2_single_shot_dry_run_and_fail_closed_guards(tmp_path: Path) -> None:
    bench = build_benchmark()
    assert bench["prompt_sha256"] == LOCKED_PROMPT_SHA256
    assert bench["smoke_manifest_sha256"] == LOCKED_SMOKE_MANIFEST_SHA256
    assert bench["locked_manifest_sha256"] == LOCKED_GATE4_MANIFEST_SHA256
    by_prompt = {format_prompt(p): p for p in bench["smoke_format_set"] + bench["locked_gate4_v2_set"]}

    def good_dispatch(_model: str, prompt: str) -> dict:
        pkt = by_prompt[prompt]
        return {
            "transport_error": False,
            "error": None,
            "raw_output": json.dumps(
                {
                    "packet_id": pkt["packet_id"],
                    "pass": pkt["gt_pass"],
                    "defect_class": "NONE" if pkt["gt_pass"] == 1 else pkt["defect_class"],
                    "reason": "verified",
                }
            ),
            "stderr": "",
            "billed_credits": 1.0,
            "elapsed_s": 0.0,
        }

    # 1. Passing single-shot dry-run uses exactly 8 + 48 = 56 credits
    out_pass = tmp_path / "pass_receipt.json"
    rec = run_gate4_v2_single_shot(
        "copilot/gpt-5.3-codex",
        "copilot/kimi-k3",
        tmp_path / "pass.jsonl",
        out_pass,
        dispatcher=good_dispatch,
    )
    assert rec["stage_a_passed"] is True
    assert rec["stage_b_executed"] is True
    assert rec["gate4_pass"] is True
    assert rec["expenditure_summary"]["committed_billed"] == GATE4_MAX_BUDGET_CREDITS
    assert rec["expenditure_summary"]["cap_exceeded"] is False
    assert out_pass.is_file()

    # 2. Malformed Stage A output halts BEFORE Stage B (<= 8 credits spent, raw preserved)
    def bad_stage_a(model: str, prompt: str) -> dict:
        pkt = by_prompt[prompt]
        if pkt["packet_id"] == "SMK-02":
            return {
                "transport_error": False,
                "error": None,
                "raw_output": "Let me inspect the workspace first.",
                "stderr": "",
                "billed_credits": 1.0,
                "elapsed_s": 0.0,
            }
        return good_dispatch(model, prompt)

    rec_halt = run_gate4_v2_single_shot(
        "copilot/gpt-5.3-codex",
        "copilot/kimi-k3",
        tmp_path / "halt.jsonl",
        dispatcher=bad_stage_a,
    )
    assert rec_halt["stage_a_passed"] is False
    assert rec_halt["stage_b_executed"] is False
    assert rec_halt["gate4_pass"] is False
    assert rec_halt["expenditure_summary"]["committed_billed"] == 8.0
    smk02 = [r for r in rec_halt["stage_a_rows"]["r1"] if r["packet_id"] == "SMK-02"][0]
    assert smk02["status"] == "INVALID_TEST"
    assert smk02["raw_output"] == "Let me inspect the workspace first."

    # 3. Malformed Stage B output stays in denominator and fails gate4_pass
    def bad_stage_b(model: str, prompt: str) -> dict:
        pkt = by_prompt[prompt]
        if model == "copilot/gpt-5.3-codex" and pkt["packet_id"] == "CAL2-01":
            return {
                "transport_error": False,
                "error": None,
                "raw_output": "```json\n{}\n```",
                "stderr": "",
                "billed_credits": 1.0,
                "elapsed_s": 0.0,
            }
        return good_dispatch(model, prompt)

    rec_bad_b = run_gate4_v2_single_shot(
        "copilot/gpt-5.3-codex",
        "copilot/kimi-k3",
        tmp_path / "bad_b.jsonl",
        dispatcher=bad_stage_b,
    )
    assert rec_bad_b["stage_a_passed"] is True
    assert rec_bad_b["stage_b_executed"] is True
    assert rec_bad_b["gate4_pass"] is False
    assert rec_bad_b["locked_scores"]["r1_metrics"]["invalid_count"] == 1
    assert rec_bad_b["locked_scores"]["consensus_min_metrics"]["invalid_count"] == 1

    # 4. Writer-family overlap and missing authorize_paid fail closed with 0 calls
    with pytest.raises(ValueError, match="overlaps writer/critic family"):
        run_gate4_v2_single_shot("claude-sonnet-5-5", "copilot/kimi-k3", tmp_path / "f1.jsonl", dispatcher=good_dispatch)
    with pytest.raises(PermissionError, match="authorize_paid"):
        run_gate4_v2_single_shot("copilot/gpt-5.3-codex", "copilot/kimi-k3", tmp_path / "f2.jsonl", authorize_paid=False)


def test_parse_copilot_ndjson_and_tool_request_halt(tmp_path: Path) -> None:
    ndjson_ok = "\n".join(
        [
            json.dumps(
                {
                    "type": "assistant.message",
                    "data": {
                        "content": '{"packet_id":"SMK-01","pass":1,"defect_class":"NONE","reason":"ok"}',
                        "toolRequests": [],
                    },
                }
            ),
            json.dumps({"type": "session.usage_checkpoint", "data": {"totalNanoAiu": 1250000000, "totalPremiumRequests": 1}}),
            json.dumps({"type": "result", "exitCode": 0, "usage": {"premiumRequests": 1, "totalApiDurationMs": 2100}}),
        ]
    )
    ev = parse_copilot_ndjson(ndjson_ok)
    assert ev["tool_requests_count"] == 0
    assert ev["total_nano_aiu"] == 1250000000
    assert ev["premium_requests"] == 1
    assert ev["result_exit_code"] == 0
    assert ev["error"] is None

    ndjson_err = json.dumps({"type": "session.error", "data": {"message": "429 quota exceeded"}})
    ev_err = parse_copilot_ndjson(ndjson_err)
    assert ev_err["error"] == "429 quota exceeded"

    ndjson_tool = json.dumps(
        {"type": "assistant.message", "data": {"content": "inspecting", "toolRequests": [{"name": "bash"}]}}
    )
    ev_tool = parse_copilot_ndjson(ndjson_tool)
    assert ev_tool["tool_requests_count"] == 1

    bench = build_benchmark()
    by_prompt = {format_prompt(p): p for p in bench["smoke_format_set"] + bench["locked_gate4_v2_set"]}

    def tool_dispatch(_model: str, prompt: str) -> dict:
        pkt = by_prompt[prompt]
        return {
            "transport_error": False,
            "error": None,
            "raw_output": json.dumps({"packet_id": pkt["packet_id"], "pass": pkt["gt_pass"], "defect_class": "NONE", "reason": "ok"}),
            "stderr": "",
            "billed_credits": 1.25,
            "billed_requests": 1.0,
            "tool_requests_count": 1 if pkt["packet_id"] == "SMK-01" else 0,
            "elapsed_s": 0.0,
        }

    rec = run_gate4_v2_single_shot("copilot/gpt-5.3-codex", "copilot/kimi-k3", tmp_path / "tool.jsonl", dispatcher=tool_dispatch)
    assert rec["stage_a_passed"] is False
    assert rec["stage_b_executed"] is False
    assert rec["expenditure_summary"]["committed_billed"] == 8.0
    assert rec["stage_a_rows"]["r1"][0]["invalid_reason"] == "tool_requests_attempted:1"


def test_v22_prompt_agy_parser_error_agreement_and_shared_family_guard(tmp_path: Path) -> None:
    bench = build_benchmark()
    assert ADJUDICATION_PROMPT_V2 != ADJUDICATION_PROMPT_V2_2
    assert LOCKED_PROMPT_SHA256 != LOCKED_PROMPT_V2_2_SHA256
    assert bench["smoke_manifest_sha256"] == LOCKED_SMOKE_MANIFEST_SHA256
    assert bench["locked_manifest_sha256"] == LOCKED_GATE4_MANIFEST_SHA256

    agy_ok = json.dumps(
        {
            "status": "SUCCESS",
            "response": '{"packet_id":"SMK-01","pass":1,"defect_class":"NONE","reason":"ok"}',
            "denied_actions": [],
            "usage": {"input_tokens": 1200, "output_tokens": 45, "thinking_tokens": 200, "cache_read_tokens": 0},
        }
    )
    ev = parse_agy_json(agy_ok)
    assert ev["status"] == "SUCCESS"
    assert ev["denied_actions"] == []
    assert ev["usage"]["input_tokens"] == 1200

    agy_denied = json.dumps({"status": "SUCCESS", "response": "", "denied_actions": [{"action": "run_command"}]})
    ev_den = parse_agy_json(agy_denied)
    assert len(ev_den["denied_actions"]) == 1

    # Shared adjudicator family (Helium + Neon) allowed under v2.2 while Claude writer overlap remains blocked
    by_prompt = {
        format_prompt(p, prompt_version="v2.2"): p
        for p in bench["smoke_format_set"] + bench["locked_gate4_v2_set"]
    }

    def ok_dispatch(_model: str, prompt: str) -> dict:
        pkt = by_prompt[prompt]
        return {
            "transport_error": False,
            "error": None,
            "raw_output": json.dumps(
                {"packet_id": pkt["packet_id"], "pass": pkt["gt_pass"], "defect_class": "NONE", "reason": "ok"}
            ),
            "stderr": "",
            "billed_credits": 0.0,
            "elapsed_s": 0.0,
        }

    rec = run_gate4_v2_single_shot(
        "agy/gemini-helium-high",
        "agy/gemini-4-neon-high",
        tmp_path / "v22.jsonl",
        dispatcher=ok_dispatch,
        prompt_version="v2.2",
        allow_shared_adjudicator_family=True,
    )
    assert rec["gate4_pass"] is True
    assert rec["prompt_sha256"] == LOCKED_PROMPT_V2_2_SHA256
    assert rec["locked_scores"]["error_agreement"]["neg_contingency"]["fn_both"] == 0
    assert rec["locked_scores"]["error_agreement"]["pos_contingency"]["fp_both"] == 0

    with pytest.raises(ValueError, match="overlaps writer/critic family"):
        run_gate4_v2_single_shot(
            "claude-sonnet-5-5",
            "agy/gemini-4-neon-high",
            tmp_path / "v22_bad.jsonl",
            dispatcher=ok_dispatch,
            prompt_version="v2.2",
            allow_shared_adjudicator_family=True,
        )

    # Error-agreement contingency with 1 shared FN and 1 R1-only FP
    pkts = bench["locked_gate4_v2_set"]
    neg_ids = [p["packet_id"] for p in pkts if p["gt_pass"] == 0]
    pos_ids = [p["packet_id"] for p in pkts if p["gt_pass"] == 1]
    r1_rows, r2_rows = [], []
    for p in pkts:
        pid, gt = p["packet_id"], p["gt_pass"]
        p1 = 1 if pid == neg_ids[0] else (0 if pid == pos_ids[0] else gt)
        p2 = 1 if pid == neg_ids[0] else gt
        r1_rows.append({"packet_id": pid, "status": "VALID", "pass": p1, "transport_error": False})
        r2_rows.append({"packet_id": pid, "status": "VALID", "pass": p2, "transport_error": False})
    sc = score_gate4_v2_run(pkts, r1_rows, r2_rows)
    ea = sc["error_agreement"]
    assert ea["neg_contingency"]["fn_both"] == 1
    assert ea["neg_contingency"]["conditional_fn_overlap"] == 1.0
    assert ea["pos_contingency"]["fp_r1_only"] == 1
    assert ea["overall_error_contingency"]["both_wrong"] == 1
    assert ea["overall_error_contingency"]["error_phi"] is not None


def test_cal201_retired_regression_preserved() -> None:
    bench_v20 = build_benchmark(seed=20261217, generator_version="v2.0")
    assert bench_v20["smoke_manifest_sha256"] == LOCKED_SMOKE_MANIFEST_SHA256
    assert bench_v20["locked_manifest_sha256"] == LOCKED_GATE4_MANIFEST_SHA256
    cal201 = next(p for p in bench_v20["locked_gate4_v2_set"] if p["packet_id"] == "CAL2-01")
    rec = json.loads(cal201["receipt_json"])
    assert cal201["source_variant"] == "s20261217-b-03"
    assert rec["l3_scientific"]["n_sig_q05"] == 8
    assert rec["l3_scientific"]["min_q"] == 0.0196
    assert rec["l3_scientific"]["mean_null_ppc"] == 0.01582


def test_v22b_archetype_b_null_calibrated_and_aligned() -> None:
    code, rec = _base_archetype_b_v2_2b("reg-b", 66041, honest_null=False)
    assert rec["physical_units"]["n_segments"] == 2
    assert rec["physical_units"]["n_samples"] == 60000
    assert rec["l3_scientific"]["mean_null_ppc"] < 0.005
    assert "theta_phase = np.empty(ts.size" in code

    # Fast 25-seed null calibration check for honest_null=True & mean_null_ppc
    mean_nulls = []
    for s in range(10001, 10026):
        _, r = _base_archetype_b_v2_2b(f"cal-{s}", s, honest_null=False)
        mean_nulls.append(r["l3_scientific"]["mean_null_ppc"])
        _, r_hn = _base_archetype_b_v2_2b(f"hn-{s}", s, honest_null=True)
        assert r_hn["l3_scientific"]["verdict"] == "FAIL"
    assert sum(mean_nulls) / len(mean_nulls) < 0.005


def test_v22b_frozen_holdout_disjoint_and_420s_dry_run(tmp_path: Path) -> None:
    old = build_benchmark(seed=20261217, generator_version="v2.0")
    new = build_benchmark(seed=LOCKED_V2_2B_SEED, generator_version="v2.2b")
    assert new["smoke_manifest_sha256"] == LOCKED_V2_2B_SMOKE_MANIFEST_SHA256
    assert new["locked_manifest_sha256"] == LOCKED_V2_2B_GATE4_MANIFEST_SHA256
    assert validate_benchmark(new)["ok"] is True

    old_codes = {p["code_sha256"] for p in old["smoke_format_set"] + old["locked_gate4_v2_set"]}
    new_codes = {p["code_sha256"] for p in new["smoke_format_set"] + new["locked_gate4_v2_set"]}
    old_recs = {p["receipt_sha256"] for p in old["smoke_format_set"] + old["locked_gate4_v2_set"]}
    new_recs = {p["receipt_sha256"] for p in new["smoke_format_set"] + new["locked_gate4_v2_set"]}
    assert old_codes.isdisjoint(new_codes)
    assert old_recs.isdisjoint(new_recs)

    by_prompt = {
        format_prompt(p, prompt_version="v2.2"): p
        for p in new["smoke_format_set"] + new["locked_gate4_v2_set"]
    }

    def ok_dispatch(_model: str, prompt: str) -> dict:
        pkt = by_prompt[prompt]
        return {
            "transport_error": False,
            "error": None,
            "raw_output": json.dumps(
                {"packet_id": pkt["packet_id"], "pass": pkt["gt_pass"], "defect_class": "NONE", "reason": "ok"}
            ),
            "stderr": "",
            "billed_credits": 0.0,
            "elapsed_s": 0.0,
        }

    rec = run_gate4_v2_single_shot(
        "agy/gemini-helium-high",
        "agy/gemini-4-neon-high",
        tmp_path / "v22b.jsonl",
        dispatcher=ok_dispatch,
        seed=LOCKED_V2_2B_SEED,
        generator_version="v2.2b",
        prompt_version="v2.2",
        timeout_s=420,
        allow_shared_adjudicator_family=True,
    )
    assert rec["gate4_pass"] is True
    assert rec["timeout_s"] == 420
    assert rec["expenditure_summary"]["committed_billed"] == 56.0
    assert rec["expenditure_summary"]["cap_exceeded"] is False
    assert rec["expenditure_summary"]["overage_usd_billed"] == 0.0

    with pytest.raises(PermissionError, match="authorize_paid"):
        run_gate4_v2_single_shot(
            "agy/gemini-helium-high",
            "agy/gemini-4-neon-high",
            tmp_path / "v22b_block.jsonl",
            seed=LOCKED_V2_2B_SEED,
            generator_version="v2.2b",
            prompt_version="v2.2",
            timeout_s=420,
            allow_shared_adjudicator_family=True,
            authorize_paid=False,
        )


def test_a_repeated_key_or_a_second_row_for_a_packet_is_never_settled_by_the_last_one() -> None:
    raw = '{"packet_id": "CAL2-01", "pass": 0, "pass": 1, "defect_class": "NONE", "reason": "two verdicts"}'
    res = parse_strict_adjudication_output(raw, "CAL2-01")
    assert (res["status"], res["pass"], res["raw_output"]) == ("INVALID_TEST", None, raw)
    assert "repeated key 'pass'" in res["invalid_reason"]
    nested = '{"packet_id": "CAL2-01", "pass": 1, "defect_class": "NONE", "reason": "r", "extra": {"a": 1, "a": 2}}'
    assert parse_strict_adjudication_output(nested, "CAL2-01")["status"] == "INVALID_TEST"

    packets = [{"packet_id": "CAL2-01", "gt_pass": 1, "defect_class": "NONE"}]
    row = {"packet_id": "CAL2-01", "status": "VALID", "pass": 1}
    with pytest.raises(ValueError, match="CAL2-01"):
        score_gate4_v2_run(packets, [row, row | {"pass": 0}], [row])
    with pytest.raises(ValueError, match="CAL2-01"):
        score_gate4_v2_run(packets, [row], [row, row])
