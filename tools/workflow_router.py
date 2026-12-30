"""Fail-closed transition router and calibration evaluator for ocma-aux-workflows."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

WORKFLOWS: tuple[str, ...] = (
    "analyzer",
    "simulator",
    "writer",
    "reviewer",
    "peer-reviewer-minor",
    "peer-reviewer-major",
    "blind-peer-reviewer",
)
CORE_WORKFLOWS: tuple[str, ...] = ("analyzer", "simulator", "writer")
PEER_STANCES: tuple[str, ...] = (
    "peer-reviewer-major",
    "peer-reviewer-minor",
    "blind-peer-reviewer",
)
VALID_PREV: frozenset[str] = frozenset((*WORKFLOWS, "peer-review"))
VALID_NEXT: frozenset[str] = frozenset((*WORKFLOWS, "peer-review", "human-review"))

CALIBRATION_MODELS: tuple[str, ...] = (
    "gemini-helium",
    "gemini-neon",
    "gemini-hydro",
    "claude-sonnet",
    "claude-opus",
    "claude-haiku",
)

REVIEWER_TRIGGER_FLOOR = 90.0
PEER_HUMAN_FLOOR = 90.0
NEGATIVE_CONTROL_CEILING = 75.0


def _validate_score(value: Any, label: str) -> tuple[float | None, str | None]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, f"{label} must be a finite number in [0, 100], got {value!r}"
    num = float(value)
    if not math.isfinite(num) or not (0.0 <= num <= 100.0):
        return None, f"{label} must be a finite number in [0, 100], got {value!r}"
    return num, None


def _fmt_score(num: float) -> str:
    return str(int(num)) if num.is_integer() else f"{num:g}"


def _result(
    allowed: bool,
    code: str,
    reason: str,
    prev_workflow: str | None,
    next_workflow: str,
    *,
    peer_triple: str | None = None,
    workflow_proposal: str | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "allowed": allowed,
        "code": code,
        "reason": reason,
        "prev_workflow": prev_workflow,
        "next_workflow": next_workflow,
    }
    if peer_triple is not None:
        out["peer_triple"] = peer_triple
    if workflow_proposal is not None:
        out["workflow_proposal"] = workflow_proposal
    return out


def validate_transition(
    prev_workflow: str | None,
    next_workflow: str,
    *,
    reviewer_score: Any = None,
    peer_scores: Mapping[str, Any] | None = None,
    peer_models: Mapping[str, str] | None = None,
    peer_efforts: Mapping[str, str] | None = None,
    peer_vetoes: Mapping[str, Any] | None = None,
    reviewer_triggered: bool = True,
    workflow_proposal: str | None = None,
) -> dict[str, Any]:
    """Validate a transition between OCMA dynamic workflows (fail-closed)."""
    if prev_workflow is not None and prev_workflow not in VALID_PREV:
        return _result(
            False,
            "UNKNOWN_WORKFLOW",
            f"Unknown prev_workflow: {prev_workflow!r}",
            prev_workflow,
            next_workflow,
            workflow_proposal=workflow_proposal,
        )
    if next_workflow not in VALID_NEXT:
        return _result(
            False,
            "UNKNOWN_WORKFLOW",
            f"Unknown next_workflow: {next_workflow!r}",
            prev_workflow,
            next_workflow,
            workflow_proposal=workflow_proposal,
        )

    if reviewer_score is not None:
        rev_num, rev_err = _validate_score(reviewer_score, "reviewer_score")
        if rev_err is not None:
            return _result(
                False,
                "INVALID_SCORE",
                rev_err,
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
    else:
        rev_num = None

    if next_workflow == "reviewer":
        if prev_workflow != "writer":
            return _result(
                False,
                "REVIEWER_REQUIRES_WRITER",
                "reviewer may only follow completed writer workflow",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        return _result(True, "OK", "writer -> reviewer permitted", prev_workflow, next_workflow, workflow_proposal=workflow_proposal)

    if next_workflow == "peer-review":
        if prev_workflow != "reviewer" or not reviewer_triggered or rev_num is None or rev_num < REVIEWER_TRIGGER_FLOOR:
            return _result(
                False,
                "PEER_REVIEW_REQUIRES_REVIEWER_90",
                f"peer-review requires prev_workflow=='reviewer', reviewer_triggered==True, and reviewer_score >= {REVIEWER_TRIGGER_FLOOR:g}",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        return _result(True, "OK", "reviewer (>=90) -> peer-review permitted", prev_workflow, next_workflow, workflow_proposal=workflow_proposal)

    if next_workflow == "human-review":
        if prev_workflow != "peer-review":
            return _result(
                False,
                "HUMAN_REVIEW_REQUIRES_ALL_THREE_90",
                "human-review requires prev_workflow=='peer-review' with all three stances >= 90",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        if not isinstance(peer_scores, Mapping):
            return _result(
                False,
                "HUMAN_REVIEW_REQUIRES_ALL_THREE_90",
                "peer_scores mapping with all three stances is required",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        missing_stances = [s for s in PEER_STANCES if s not in peer_scores]
        if missing_stances:
            return _result(
                False,
                "HUMAN_REVIEW_REQUIRES_ALL_THREE_90",
                f"Missing peer-review stance score(s): {missing_stances}",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        parsed_scores: dict[str, float] = {}
        for stance in PEER_STANCES:
            num, err = _validate_score(peer_scores[stance], f"peer_scores[{stance!r}]")
            if err is not None:
                return _result(
                    False,
                    "INVALID_SCORE",
                    err,
                    prev_workflow,
                    next_workflow,
                    workflow_proposal=workflow_proposal,
                )
            assert num is not None
            parsed_scores[stance] = num
        triple = "-".join(_fmt_score(parsed_scores[s]) for s in PEER_STANCES)

        if not isinstance(peer_models, Mapping) or not isinstance(peer_efforts, Mapping):
            return _result(
                False,
                "PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH",
                "peer_models and peer_efforts mappings are required for all three stances",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )
        models = [peer_models.get(s) for s in PEER_STANCES]
        efforts = [peer_efforts.get(s) for s in PEER_STANCES]
        if any(not isinstance(m, str) or not m.strip() for m in models) or len(set(models)) != 1:
            return _result(
                False,
                "PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH",
                f"All three peer-review stances must use one matched model, got {dict(zip(PEER_STANCES, models))}",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )
        if any(not isinstance(e, str) or not e.strip() for e in efforts) or len(set(efforts)) != 1:
            return _result(
                False,
                "PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH",
                f"All three peer-review stances must use one matched effort level, got {dict(zip(PEER_STANCES, efforts))}",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )

        if isinstance(peer_vetoes, Mapping) and any(bool(peer_vetoes.get(s)) for s in PEER_STANCES):
            vetoed = [s for s in PEER_STANCES if bool(peer_vetoes.get(s))]
            return _result(
                False,
                "HUMAN_REVIEW_VALIDITY_VETO",
                f"Validity veto raised by stance(s): {vetoed}",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )

        if any(parsed_scores[s] < PEER_HUMAN_FLOOR for s in PEER_STANCES):
            return _result(
                False,
                "HUMAN_REVIEW_REQUIRES_ALL_THREE_90",
                f"All three peer-review stances must score >= {PEER_HUMAN_FLOOR:g}; got {triple}",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )

        return _result(
            True,
            "OK",
            f"peer-review ({triple}) -> human-review permitted",
            prev_workflow,
            next_workflow,
            peer_triple=triple,
            workflow_proposal=workflow_proposal,
        )

    if next_workflow in CORE_WORKFLOWS:
        return _result(
            True,
            "OK",
            f"{prev_workflow or 'start'} -> {next_workflow} permitted",
            prev_workflow,
            next_workflow,
            workflow_proposal=workflow_proposal,
        )

    # Individual peer stance nodes require peer-review context
    if next_workflow in PEER_STANCES:
        if prev_workflow == "peer-review":
            return _result(True, "OK", f"peer-review -> {next_workflow} permitted", prev_workflow, next_workflow, workflow_proposal=workflow_proposal)
        return _result(
            False,
            "PEER_REVIEW_REQUIRES_REVIEWER_90",
            f"{next_workflow} must be dispatched inside peer-review",
            prev_workflow,
            next_workflow,
            workflow_proposal=workflow_proposal,
        )

    return _result(
        False,
        "UNKNOWN_WORKFLOW",
        f"Unhandled transition: {prev_workflow!r} -> {next_workflow!r}",
        prev_workflow,
        next_workflow,
        workflow_proposal=workflow_proposal,
    )


def evaluate_calibration_panel(
    landmark_runs: Sequence[Mapping[str, Any]],
    negative_control_runs: Sequence[Mapping[str, Any]],
    *,
    landmark_floor: float = REVIEWER_TRIGGER_FLOOR,
    negative_ceiling: float = NEGATIVE_CONTROL_CEILING,
    min_landmark_pass_rate: float = 0.8,
) -> dict[str, Any]:
    """Evaluate paired landmark + negative-control calibration runs (anti-rubber-stamp)."""
    for val, lbl in (
        (landmark_floor, "landmark_floor"),
        (negative_ceiling, "negative_ceiling"),
    ):
        _, err = _validate_score(val, lbl)
        if err is not None:
            return {"passed": False, "code": "INVALID_SCORE", "reason": err}
    if not (0.0 <= min_landmark_pass_rate <= 1.0) or isinstance(min_landmark_pass_rate, bool):
        return {
            "passed": False,
            "code": "INVALID_THRESHOLD",
            "reason": f"min_landmark_pass_rate must be in [0, 1], got {min_landmark_pass_rate!r}",
        }

    if not negative_control_runs:
        return {
            "passed": False,
            "code": "NO_NEGATIVE_CONTROLS",
            "reason": "Paired negative_control_runs are required to guard against rubber-stamping",
        }
    if not landmark_runs:
        return {
            "passed": False,
            "code": "NO_LANDMARK_RUNS",
            "reason": "landmark_runs must be non-empty",
        }

    def _parse(runs: Sequence[Mapping[str, Any]], kind: str) -> tuple[list[dict[str, Any]] | None, str | None]:
        parsed: list[dict[str, Any]] = []
        for idx, run in enumerate(runs):
            score, err = _validate_score(run.get("score"), f"{kind}[{idx}].score")
            if err is not None:
                return None, err
            model = str(run.get("model", "unknown"))
            stance = str(run.get("stance", "unknown"))
            parsed.append({"model": model, "stance": stance, "score": score})
        return parsed, None

    lm, lm_err = _parse(landmark_runs, "landmark_runs")
    if lm_err is not None or lm is None:
        return {"passed": False, "code": "INVALID_SCORE", "reason": lm_err}
    neg, neg_err = _parse(negative_control_runs, "negative_control_runs")
    if neg_err is not None or neg is None:
        return {"passed": False, "code": "INVALID_SCORE", "reason": neg_err}

    lm_passed = sum(1 for r in lm if r["score"] >= landmark_floor)
    lm_rate = lm_passed / len(lm)
    neg_rejected = sum(1 for r in neg if r["score"] < negative_ceiling)
    neg_rate = neg_rejected / len(neg)
    neg_above_floor = sum(1 for r in neg if r["score"] >= landmark_floor)

    models = sorted({r["model"] for r in (*lm, *neg)})
    per_model: dict[str, dict[str, Any]] = {}
    for model in models:
        m_lm = [r["score"] for r in lm if r["model"] == model]
        m_neg = [r["score"] for r in neg if r["model"] == model]
        per_model[model] = {
            "landmark_count": len(m_lm),
            "landmark_pass_rate": (sum(1 for s in m_lm if s >= landmark_floor) / len(m_lm)) if m_lm else None,
            "negative_count": len(m_neg),
            "negative_specificity_rate": (sum(1 for s in m_neg if s < negative_ceiling) / len(m_neg)) if m_neg else None,
            "negative_at_or_above_landmark_floor": sum(1 for s in m_neg if s >= landmark_floor),
        }

    stances = sorted({r["stance"] for r in (*lm, *neg)})
    per_stance: dict[str, dict[str, Any]] = {}
    for stance in stances:
        s_lm = [r["score"] for r in lm if r["stance"] == stance]
        s_neg = [r["score"] for r in neg if r["stance"] == stance]
        per_stance[stance] = {
            "landmark_count": len(s_lm),
            "landmark_mean": statistics.fmean(s_lm) if s_lm else None,
            "negative_count": len(s_neg),
            "negative_mean": statistics.fmean(s_neg) if s_neg else None,
        }

    minor_mean = per_stance.get("peer-reviewer-minor", {}).get("landmark_mean")
    major_mean = per_stance.get("peer-reviewer-major", {}).get("landmark_mean")
    stance_sep = (minor_mean - major_mean) if (minor_mean is not None and major_mean is not None) else None

    if neg_rejected != len(neg) or neg_above_floor > 0:
        code = "NEGATIVE_CONTROL_FAILURE"
        passed = False
        reason = f"Negative controls failed specificity: {neg_rejected}/{len(neg)} < {negative_ceiling:g}, {neg_above_floor} >= {landmark_floor:g}"
    elif lm_rate < min_landmark_pass_rate:
        code = "LANDMARK_SENSITIVITY_FAILURE"
        passed = False
        reason = f"Landmark sensitivity {lm_rate:.3f} below min_landmark_pass_rate {min_landmark_pass_rate:.3f}"
    else:
        code = "OK"
        passed = True
        reason = "Calibration panel passed landmark sensitivity and negative-control specificity"

    return {
        "passed": passed,
        "code": code,
        "reason": reason,
        "landmark_total": len(lm),
        "landmark_passed": lm_passed,
        "landmark_pass_rate": lm_rate,
        "negative_total": len(neg),
        "negative_rejected": neg_rejected,
        "negative_specificity_rate": neg_rate,
        "negative_at_or_above_landmark_floor": neg_above_floor,
        "stance_separation_minor_minus_major": stance_sep,
        "per_model": per_model,
        "per_stance": per_stance,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OCMA dynamic workflow transition and calibration router.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_tr = sub.add_parser("check-transition", help="Validate a single workflow transition.")
    p_tr.add_argument("--prev", dest="prev_workflow", default=None)
    p_tr.add_argument("--next", dest="next_workflow", required=True)
    p_tr.add_argument("--reviewer-score", type=float, default=None)
    p_tr.add_argument("--peer-scores", default=None, help="JSON mapping of stance -> score")
    p_tr.add_argument("--peer-models", default=None, help="JSON mapping of stance -> model")
    p_tr.add_argument("--peer-efforts", default=None, help="JSON mapping of stance -> effort")
    p_tr.add_argument("--peer-vetoes", default=None, help="JSON mapping of stance -> bool")
    p_tr.add_argument("--no-trigger", action="store_true", help="Mark reviewer as not triggering peer-review")
    p_tr.add_argument("--proposal", default=None, help="Optional GDSS workflow improvement proposal")

    p_cal = sub.add_parser("check-calibration", help="Evaluate paired landmark and negative-control calibration runs.")
    p_cal.add_argument("--landmarks", required=True, help="Path to JSON array of landmark runs")
    p_cal.add_argument("--negatives", required=True, help="Path to JSON array of negative-control runs")
    p_cal.add_argument("--landmark-floor", type=float, default=REVIEWER_TRIGGER_FLOOR)
    p_cal.add_argument("--negative-ceiling", type=float, default=NEGATIVE_CONTROL_CEILING)
    p_cal.add_argument("--min-landmark-pass-rate", type=float, default=0.8)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "check-transition":
        res = validate_transition(
            args.prev_workflow,
            args.next_workflow,
            reviewer_score=args.reviewer_score,
            peer_scores=json.loads(args.peer_scores) if args.peer_scores else None,
            peer_models=json.loads(args.peer_models) if args.peer_models else None,
            peer_efforts=json.loads(args.peer_efforts) if args.peer_efforts else None,
            peer_vetoes=json.loads(args.peer_vetoes) if args.peer_vetoes else None,
            reviewer_triggered=not args.no_trigger,
            workflow_proposal=args.proposal,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["allowed"] else 1

    if args.cmd == "check-calibration":
        landmarks = json.loads(Path(args.landmarks).read_text(encoding="utf-8"))
        negatives = json.loads(Path(args.negatives).read_text(encoding="utf-8"))
        res = evaluate_calibration_panel(
            landmarks,
            negatives,
            landmark_floor=args.landmark_floor,
            negative_ceiling=args.negative_ceiling,
            min_landmark_pass_rate=args.min_landmark_pass_rate,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
