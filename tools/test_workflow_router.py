"""Unit tests for tools/workflow_router.py transition gates and calibration panel."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import workflow_router as wr


def test_constants_match_spec():
    assert set(wr.WORKFLOWS) == {
        "analyzer",
        "simulator",
        "writer",
        "reviewer",
        "peer-reviewer-minor",
        "peer-reviewer-major",
        "blind-peer-reviewer",
    }
    assert wr.PEER_STANCES == (
        "peer-reviewer-major",
        "peer-reviewer-minor",
        "blind-peer-reviewer",
    )
    assert wr.CALIBRATION_MODELS == (
        "gemini-helium",
        "gemini-neon",
        "gemini-hydro",
        "claude-sonnet",
        "claude-opus",
        "claude-haiku",
    )
    assert wr.REVIEWER_TRIGGER_FLOOR == 90.0
    assert wr.PEER_HUMAN_FLOOR == 90.0


@pytest.mark.parametrize(
    ("prev_wf", "next_wf"),
    [
        (None, "analyzer"),
        (None, "simulator"),
        (None, "writer"),
        ("analyzer", "analyzer"),
        ("simulator", "simulator"),
        ("writer", "writer"),
        ("analyzer", "simulator"),
        ("simulator", "analyzer"),
        ("analyzer", "writer"),
        ("simulator", "writer"),
        ("writer", "analyzer"),
        ("writer", "simulator"),
        ("writer", "reviewer"),
        ("reviewer", "analyzer"),
        ("reviewer", "simulator"),
        ("reviewer", "writer"),
        ("peer-review", "analyzer"),
        ("peer-review", "simulator"),
        ("peer-review", "writer"),
    ],
)
def test_flexible_and_gdss_transitions_allowed(prev_wf, next_wf):
    res = wr.validate_transition(prev_wf, next_wf, workflow_proposal="tighten unit check")
    assert res["allowed"] is True
    assert res["code"] == "OK"
    assert res["workflow_proposal"] == "tighten unit check"


@pytest.mark.parametrize("prev_wf", [None, "analyzer", "simulator", "reviewer", "peer-review"])
def test_reviewer_requires_writer(prev_wf):
    res = wr.validate_transition(prev_wf, "reviewer")
    assert res["allowed"] is False
    assert res["code"] == "REVIEWER_REQUIRES_WRITER"


def test_peer_review_requires_reviewer_and_90():
    assert wr.validate_transition("writer", "peer-review", reviewer_score=95)["code"] == "PEER_REVIEW_REQUIRES_REVIEWER_90"
    assert wr.validate_transition("reviewer", "peer-review", reviewer_score=None)["code"] == "PEER_REVIEW_REQUIRES_REVIEWER_90"
    assert wr.validate_transition("reviewer", "peer-review", reviewer_score=89.9)["code"] == "PEER_REVIEW_REQUIRES_REVIEWER_90"

    ok = wr.validate_transition("reviewer", "peer-review", reviewer_score=90.0)
    assert ok["allowed"] is True
    assert ok["code"] == "OK"

    untriggered = wr.validate_transition("reviewer", "peer-review", reviewer_score=95.0, reviewer_triggered=False)
    assert untriggered["allowed"] is False
    assert untriggered["code"] == "PEER_REVIEW_REQUIRES_REVIEWER_90"


def _matched_models(model="gemini-helium"):
    return {s: model for s in wr.PEER_STANCES}


def _matched_efforts(effort="high"):
    return {s: effort for s in wr.PEER_STANCES}


def test_human_review_requires_peer_review_all_three_matched_and_90():
    ok = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_scores={
            "peer-reviewer-major": 90,
            "peer-reviewer-minor": 90,
            "blind-peer-reviewer": 95,
        },
        peer_models=_matched_models("claude-sonnet"),
        peer_efforts=_matched_efforts("high"),
    )
    assert ok["allowed"] is True
    assert ok["code"] == "OK"
    assert ok["peer_triple"] == "90-90-95"

    # Example failing triples from spec: 81-95-75 and 50-90-100
    for triple in ((81, 95, 75), (50, 90, 100)):
        scores = dict(zip(wr.PEER_STANCES, triple))
        res = wr.validate_transition(
            "peer-review",
            "human-review",
            peer_scores=scores,
            peer_models=_matched_models(),
            peer_efforts=_matched_efforts(),
        )
        assert res["allowed"] is False
        assert res["code"] == "HUMAN_REVIEW_REQUIRES_ALL_THREE_90"
        assert res["peer_triple"] == "-".join(str(x) for x in triple)

    # Wrong previous workflow
    res_prev = wr.validate_transition(
        "reviewer",
        "human-review",
        peer_scores={s: 95 for s in wr.PEER_STANCES},
        peer_models=_matched_models(),
        peer_efforts=_matched_efforts(),
    )
    assert res_prev["allowed"] is False
    assert res_prev["code"] == "HUMAN_REVIEW_REQUIRES_ALL_THREE_90"

    # Missing one stance
    res_missing = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_scores={"peer-reviewer-major": 95, "peer-reviewer-minor": 95},
        peer_models=_matched_models(),
        peer_efforts=_matched_efforts(),
    )
    assert res_missing["allowed"] is False
    assert res_missing["code"] == "HUMAN_REVIEW_REQUIRES_ALL_THREE_90"

    # Model mismatch
    bad_models = _matched_models("claude-sonnet")
    bad_models["blind-peer-reviewer"] = "claude-opus"
    res_model = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_scores={s: 95 for s in wr.PEER_STANCES},
        peer_models=bad_models,
        peer_efforts=_matched_efforts("high"),
    )
    assert res_model["allowed"] is False
    assert res_model["code"] == "PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH"

    # Effort mismatch
    bad_efforts = _matched_efforts("high")
    bad_efforts["peer-reviewer-minor"] = "low"
    res_effort = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_scores={s: 95 for s in wr.PEER_STANCES},
        peer_models=_matched_models("claude-sonnet"),
        peer_efforts=bad_efforts,
    )
    assert res_effort["allowed"] is False
    assert res_effort["code"] == "PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH"

    # Validity veto blocks even with high scores
    res_veto = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_scores={s: 95 for s in wr.PEER_STANCES},
        peer_models=_matched_models("claude-sonnet"),
        peer_efforts=_matched_efforts("high"),
        peer_vetoes={"blind-peer-reviewer": True},
    )
    assert res_veto["allowed"] is False
    assert res_veto["code"] == "HUMAN_REVIEW_VALIDITY_VETO"


@pytest.mark.parametrize("bad_score", [True, False, math.nan, math.inf, -math.inf, -1, 100.1, "95"])
def test_invalid_scores_rejected(bad_score):
    res = wr.validate_transition("reviewer", "peer-review", reviewer_score=bad_score)
    assert res["allowed"] is False
    assert res["code"] == "INVALID_SCORE"

    scores = {s: 95 for s in wr.PEER_STANCES}
    scores["peer-reviewer-major"] = bad_score
    res_peer = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_scores=scores,
        peer_models=_matched_models(),
        peer_efforts=_matched_efforts(),
    )
    assert res_peer["allowed"] is False
    assert res_peer["code"] == "INVALID_SCORE"


def test_unknown_workflows_rejected():
    assert wr.validate_transition("bogus", "analyzer")["code"] == "UNKNOWN_WORKFLOW"
    assert wr.validate_transition("analyzer", "bogus")["code"] == "UNKNOWN_WORKFLOW"


def test_calibration_panel_requires_negative_controls():
    landmarks = [
        {"model": "gemini-helium", "stance": "peer-reviewer-major", "score": 92},
        {"model": "gemini-helium", "stance": "peer-reviewer-minor", "score": 96},
        {"model": "gemini-helium", "stance": "blind-peer-reviewer", "score": 94},
    ]
    res = wr.evaluate_calibration_panel(landmarks, [])
    assert res["passed"] is False
    assert res["code"] == "NO_NEGATIVE_CONTROLS"


def test_calibration_panel_pass_and_rubber_stamp_fail():
    landmarks = [
        {"model": "gemini-helium", "stance": "peer-reviewer-major", "score": 90},
        {"model": "gemini-helium", "stance": "peer-reviewer-minor", "score": 96},
        {"model": "gemini-helium", "stance": "blind-peer-reviewer", "score": 93},
        {"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 91},
        {"model": "claude-sonnet", "stance": "peer-reviewer-minor", "score": 95},
        {"model": "claude-sonnet", "stance": "blind-peer-reviewer", "score": 92},
    ]
    good_negatives = [
        {"model": "gemini-helium", "stance": "peer-reviewer-major", "score": 35},
        {"model": "gemini-helium", "stance": "peer-reviewer-minor", "score": 60},
        {"model": "gemini-helium", "stance": "blind-peer-reviewer", "score": 40},
        {"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 30},
        {"model": "claude-sonnet", "stance": "peer-reviewer-minor", "score": 55},
        {"model": "claude-sonnet", "stance": "blind-peer-reviewer", "score": 45},
    ]
    passed = wr.evaluate_calibration_panel(landmarks, good_negatives)
    assert passed["passed"] is True
    assert passed["code"] == "OK"
    assert passed["landmark_pass_rate"] == 1.0
    assert passed["negative_specificity_rate"] == 1.0
    assert passed["negative_at_or_above_landmark_floor"] == 0
    assert passed["stance_separation_minor_minus_major"] == pytest.approx(5.0)
    assert set(passed["per_model"]) == {"gemini-helium", "claude-sonnet"}

    rubber_stamp_negatives = [
        {"model": "gemini-helium", "stance": "peer-reviewer-minor", "score": 91},
        {"model": "claude-sonnet", "stance": "peer-reviewer-minor", "score": 76},
    ]
    failed = wr.evaluate_calibration_panel(landmarks, rubber_stamp_negatives)
    assert failed["passed"] is False
    assert failed["code"] == "NEGATIVE_CONTROL_FAILURE"
    assert failed["negative_at_or_above_landmark_floor"] == 1


def test_cli_check_transition_and_calibration(tmp_path):
    script = str(TOOLS / "workflow_router.py")
    proc_ok = subprocess.run(
        [sys.executable, script, "check-transition", "--prev", "reviewer", "--next", "peer-review", "--reviewer-score", "92"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ok.returncode == 0
    assert json.loads(proc_ok.stdout)["allowed"] is True

    proc_fail = subprocess.run(
        [sys.executable, script, "check-transition", "--prev", "analyzer", "--next", "reviewer"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_fail.returncode == 1
    assert json.loads(proc_fail.stdout)["code"] == "REVIEWER_REQUIRES_WRITER"

    lm_path = tmp_path / "landmarks.json"
    neg_path = tmp_path / "negatives.json"
    lm_path.write_text(json.dumps([{"model": "claude-opus", "stance": "peer-reviewer-major", "score": 93}]), encoding="utf-8")
    neg_path.write_text(json.dumps([{"model": "claude-opus", "stance": "peer-reviewer-major", "score": 40}]), encoding="utf-8")
    proc_cal = subprocess.run(
        [sys.executable, script, "check-calibration", "--landmarks", str(lm_path), "--negatives", str(neg_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_cal.returncode == 0
    assert json.loads(proc_cal.stdout)["passed"] is True


def test_reviewer_validity_veto_and_unresolved_defects_fail_closed():
    res_veto = wr.validate_transition(
        "reviewer",
        "peer-review",
        reviewer_score=96.0,
        reviewer_validity_veto=True,
    )
    assert res_veto["allowed"] is False
    assert res_veto["code"] == "REVIEWER_VALIDITY_VETO"

    res_defects = wr.validate_transition(
        "reviewer",
        "peer-review",
        reviewer_score=96.0,
        unresolved_material_defects=2,
    )
    assert res_defects["allowed"] is False
    assert res_defects["code"] == "UNRESOLVED_MATERIAL_DEFECTS"

    for bad_flag in (1, 0, "true", None):
        res_bad_flag = wr.validate_transition(
            "reviewer",
            "peer-review",
            reviewer_score=95.0,
            reviewer_validity_veto=bad_flag,
        )
        assert res_bad_flag["allowed"] is False
        assert res_bad_flag["code"] == "INVALID_FLAG"

    for bad_count in (True, False, -1, 1.5, "1"):
        res_bad_cnt = wr.validate_transition(
            "reviewer",
            "peer-review",
            reviewer_score=95.0,
            unresolved_material_defects=bad_count,
        )
        assert res_bad_cnt["allowed"] is False
        assert res_bad_cnt["code"] == "INVALID_COUNT"


def test_human_review_noncompensatory_defects_veto_map_and_require_effort():
    base_kwargs = dict(
        peer_scores={s: 95 for s in wr.PEER_STANCES},
        peer_models=_matched_models("claude-sonnet"),
        peer_efforts=_matched_efforts("medium"),
    )

    res_defects = wr.validate_transition(
        "peer-review",
        "human-review",
        unresolved_material_defects=1,
        **base_kwargs,
    )
    assert res_defects["allowed"] is False
    assert res_defects["code"] == "UNRESOLVED_MATERIAL_DEFECTS"

    res_rev_veto = wr.validate_transition(
        "peer-review",
        "human-review",
        reviewer_validity_veto=True,
        **base_kwargs,
    )
    assert res_rev_veto["allowed"] is False
    assert res_rev_veto["code"] == "REVIEWER_VALIDITY_VETO"

    res_bad_veto_map = wr.validate_transition(
        "peer-review",
        "human-review",
        peer_vetoes=["invalid"],
        **base_kwargs,
    )
    assert res_bad_veto_map["allowed"] is False
    assert res_bad_veto_map["code"] == "INVALID_VETO_MAP"

    res_effort_policy = wr.validate_transition(
        "peer-review",
        "human-review",
        require_effort="high",
        **base_kwargs,
    )
    assert res_effort_policy["allowed"] is False
    assert res_effort_policy["code"] == "PEER_REVIEW_EFFORT_POLICY_MISMATCH"

    ok_effort_policy = wr.validate_transition(
        "peer-review",
        "human-review",
        require_effort="medium",
        **base_kwargs,
    )
    assert ok_effort_policy["allowed"] is True
    assert ok_effort_policy["code"] == "OK"


def test_bounded_revision_loop_escalates_on_max_revisions():
    for src in ("reviewer", "peer-review"):
        for dst in ("analyzer", "simulator", "writer"):
            ok = wr.validate_transition(src, dst, revision_count=2, max_revisions=3)
            assert ok["allowed"] is True
            assert ok["code"] == "OK"

            esc = wr.validate_transition(src, dst, revision_count=3, max_revisions=3)
            assert esc["allowed"] is False
            assert esc["code"] == "MAX_REVISIONS_EXCEEDED"
            assert esc["escalate_to"] == "human-review-dissent"

    bad_rev = wr.validate_transition("reviewer", "writer", revision_count=True, max_revisions=3)
    assert bad_rev["allowed"] is False
    assert bad_rev["code"] == "INVALID_COUNT"

    bad_max = wr.validate_transition("reviewer", "writer", revision_count=0, max_revisions=-1)
    assert bad_max["allowed"] is False
    assert bad_max["code"] == "INVALID_COUNT"


def test_calibration_panel_p2_threshold_type_and_per_model_floor():
    landmarks = [
        {"model": "gemini-helium", "stance": "peer-reviewer-major", "score": 95},
        {"model": "gemini-helium", "stance": "peer-reviewer-minor", "score": 95},
        {"model": "gemini-helium", "stance": "blind-peer-reviewer", "score": 95},
        {"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 95},
        {"model": "claude-sonnet", "stance": "peer-reviewer-minor", "score": 50},
        {"model": "claude-sonnet", "stance": "blind-peer-reviewer", "score": 50},
    ]
    negatives = [
        {"model": "gemini-helium", "stance": "peer-reviewer-major", "score": 40},
        {"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 40},
    ]

    # P2 #3: non-numeric threshold returns INVALID_THRESHOLD instead of raising TypeError
    for bad_thr in ("0.8", None, True, math.nan, math.inf, -0.1, 1.1):
        res_thr = wr.evaluate_calibration_panel(landmarks, negatives, min_landmark_pass_rate=bad_thr)
        assert res_thr["passed"] is False
        assert res_thr["code"] == "INVALID_THRESHOLD"

    # P2 #4: pooled pass rate is 4/6 = 0.667 >= 0.6, but claude-sonnet is 1/3 = 0.333 < 0.6
    res_weak = wr.evaluate_calibration_panel(landmarks, negatives, min_landmark_pass_rate=0.6)
    assert res_weak["passed"] is False
    assert res_weak["code"] == "LANDMARK_SENSITIVITY_FAILURE"
    assert "claude-sonnet" in res_weak["reason"]


def test_p2_closures_veto_keys_effort_policy_defect_validation_and_cli(tmp_path):
    base_kwargs = {
        "peer_scores": {
            "peer-reviewer-major": 94,
            "peer-reviewer-minor": 96,
            "blind-peer-reviewer": 92,
        },
        "peer_models": {s: "claude-sonnet" for s in wr.PEER_STANCES},
        "peer_efforts": {s: "high" for s in wr.PEER_STANCES},
    }
    bad_key = wr.validate_transition(
        "peer-review", "human-review", peer_vetoes={"blind-reviewer": True}, **base_kwargs
    )
    assert bad_key["allowed"] is False and bad_key["code"] == "INVALID_VETO_MAP"

    bad_val = wr.validate_transition(
        "peer-review", "human-review", peer_vetoes={"blind-peer-reviewer": "yes"}, **base_kwargs
    )
    assert bad_val["allowed"] is False and bad_val["code"] == "INVALID_VETO_MAP"

    for bad_eff in ("", "   ", 123):
        eff_res = wr.validate_transition("peer-review", "human-review", require_effort=bad_eff, **base_kwargs)
        assert eff_res["allowed"] is False and eff_res["code"] == "INVALID_EFFORT_POLICY"

    lm_ok = [{"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 95}]
    neg_bad_caught = [{"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 40, "caught_defects": 3, "planted_defects": 2}]
    r1 = wr.evaluate_calibration_panel(lm_ok, neg_bad_caught)
    assert r1["passed"] is False and r1["code"] == "INVALID_RUN"

    neg_bad_rd = [{"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 40, "residual_defects": -1}]
    r2 = wr.evaluate_calibration_panel(lm_ok, neg_bad_rd)
    assert r2["passed"] is False and r2["code"] == "INVALID_RUN"

    neg_bad_rr = [{"model": "claude-sonnet", "stance": "peer-reviewer-major", "score": 40, "repair_regression_rate": 1.5}]
    r3 = wr.evaluate_calibration_panel(lm_ok, neg_bad_rr)
    assert r3["passed"] is False and r3["code"] == "INVALID_RUN"

    assert wr.main(["check-transition", "--prev", "reviewer", "--next", "peer-review", "--reviewer-score", "95", "--reviewer-validity-veto"]) == 1
    assert wr.main(["check-transition", "--prev", "reviewer", "--next", "writer", "--revision-count", "3", "--max-revisions", "3"]) == 1
    arms_file = tmp_path / "arms.json"
    arms_file.write_text(json.dumps([
        {"arm_id": "C0", "mean_cost": 1.0, "mean_residual_defects": 2.0, "false_rejection_rate": 0.1},
        {"arm_id": "C2", "mean_cost": 3.0, "mean_residual_defects": 0.5, "false_rejection_rate": 0.1},
    ]), encoding="utf-8")
    assert wr.main(["pareto-frontier", "--arms", str(arms_file), "--max-false-rejection", "0.15"]) == 0


def test_calibration_panel_paper_clusters_variants_and_detection_vs_repair():
    landmarks = [
        {
            "model": "claude-sonnet",
            "stance": "peer-reviewer-major",
            "score": 94,
            "paper_id": "P1",
            "variant": "anonymized_original",
            "residual_defects": 0,
            "repair_regression": False,
        },
        {
            "model": "claude-sonnet",
            "stance": "peer-reviewer-minor",
            "score": 92,
            "paper_id": "P2",
            "variant": "valid_modified",
            "residual_defects": 1,
            "repair_regression": True,
        },
    ]
    negatives = [
        {
            "model": "claude-sonnet",
            "stance": "peer-reviewer-major",
            "score": 45,
            "paper_id": "P1",
            "variant": "planted_defect",
            "caught_defects": 3,
            "planted_defects": 4,
        },
        {
            "model": "claude-sonnet",
            "stance": "blind-peer-reviewer",
            "score": 50,
            "paper_id": "P2",
            "variant": "planted_defect",
            "caught_defects": 1,
            "planted_defects": 4,
        },
    ]
    res = wr.evaluate_calibration_panel(landmarks, negatives)
    assert res["passed"] is True
    assert res["n_papers"] == 2
    assert set(res["per_paper"]) == {"P1", "P2"}
    assert res["per_paper"]["P1"]["variants"] == ["anonymized_original", "planted_defect"]
    assert res["per_paper"]["P2"]["variants"] == ["planted_defect", "valid_modified"]
    assert res["detection"]["false_pass_rate"] == pytest.approx(0.0)
    assert res["detection"]["false_rejection_rate"] == pytest.approx(0.0)
    assert res["detection"]["defect_recall"] == pytest.approx(0.5)
    assert res["repair"]["residual_defects"] == pytest.approx(0.5)
    assert res["repair"]["repair_regression_rate"] == pytest.approx(0.5)


def test_compute_pareto_frontier_filters_and_finds_nondominated():
    arms = [
        {"arm_id": "C0", "mean_cost": 1.0, "mean_residual_defects": 4.0, "false_rejection_rate": 0.05},
        {"arm_id": "C0_matched", "mean_cost": 3.0, "mean_residual_defects": 3.0, "false_rejection_rate": 0.05},
        {"arm_id": "C1", "mean_cost": 2.5, "mean_residual_defects": 2.0, "false_rejection_rate": 0.10},
        {"arm_id": "C2", "mean_cost": 3.0, "mean_residual_defects": 2.5, "false_rejection_rate": 0.10},
        {"arm_id": "C3", "mean_cost": 4.0, "mean_residual_defects": 1.0, "false_rejection_rate": 0.12},
        {"arm_id": "too_strict", "mean_cost": 2.0, "mean_residual_defects": 0.5, "false_rejection_rate": 0.25},
    ]
    out = wr.compute_pareto_frontier(arms, max_false_rejection=0.15)
    assert [a["arm_id"] for a in out["excluded"]] == ["too_strict"]
    assert [a["arm_id"] for a in out["feasible"]] == ["C0", "C0_matched", "C1", "C2", "C3"]
    assert [a["arm_id"] for a in out["pareto_frontier"]] == ["C0", "C1", "C3"]

    with pytest.raises(ValueError):
        wr.compute_pareto_frontier(
            [{"arm_id": "bad", "mean_cost": True, "mean_residual_defects": 1.0, "false_rejection_rate": 0.1}]
        )
    with pytest.raises(ValueError):
        wr.compute_pareto_frontier(
            [{"arm_id": "bad", "mean_cost": -1.0, "mean_residual_defects": 1.0, "false_rejection_rate": 0.1}]
        )
    with pytest.raises(ValueError):
        wr.compute_pareto_frontier(
            [{"arm_id": "bad", "mean_cost": 1.0, "mean_residual_defects": math.inf, "false_rejection_rate": 0.1}]
        )
    with pytest.raises(ValueError):
        wr.compute_pareto_frontier(arms, max_false_rejection=True)


def test_structured_workflow_proposal_valid_and_invalid():
    valid = {
        "proposal_id": "prop-1",
        "trigger_type": "recurring_lesson",
        "mechanism": "missing edge check",
        "target_layer": "validator",
        "falsifier": "test_missing_edge fails on baseline",
    }
    res = wr.validate_transition("writer", "reviewer", workflow_proposal=valid)
    assert res["allowed"] is True
    assert res["workflow_proposal"] == valid

    # Must not alter transition gating on disallowed transitions
    denied = wr.validate_transition("analyzer", "reviewer", workflow_proposal=valid)
    assert denied["allowed"] is False
    assert denied["code"] == "REVIEWER_REQUIRES_WRITER"
    assert denied["workflow_proposal"] == valid

    with pytest.raises(ValueError):
        wr.validate_transition("writer", "reviewer", workflow_proposal={"proposal_id": "x"})
    with pytest.raises(ValueError):
        wr.validate_transition(
            "writer",
            "reviewer",
            workflow_proposal={**valid, "falsifier": "   "},
        )

    assert wr.main(["check-transition", "--prev", "writer", "--next", "reviewer", "--proposal-json", json.dumps(valid)]) == 0
    assert wr.main(["check-transition", "--prev", "writer", "--next", "reviewer", "--proposal-json", '{"proposal_id":"x"}']) == 2
