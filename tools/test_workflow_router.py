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
