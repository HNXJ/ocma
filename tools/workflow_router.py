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


def _validate_nonneg_int(value: Any, label: str) -> tuple[int | None, str | None]:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None, f"{label} must be a non-negative integer, got {value!r}"
    return value, None


def _validate_unit_interval(value: Any, label: str) -> tuple[float | None, str | None]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, f"{label} must be a finite number in [0, 1], got {value!r}"
    num = float(value)
    if not math.isfinite(num) or not (0.0 <= num <= 1.0):
        return None, f"{label} must be a finite number in [0, 1], got {value!r}"
    return num, None


def _validate_nonneg_float(value: Any, label: str) -> tuple[float | None, str | None]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, f"{label} must be a finite non-negative number, got {value!r}"
    num = float(value)
    if not math.isfinite(num) or num < 0.0:
        return None, f"{label} must be a finite non-negative number, got {value!r}"
    return num, None


def _fmt_score(num: float) -> str:
    return str(int(num)) if num.is_integer() else f"{num:g}"


_PROPOSAL_REQUIRED_KEYS = ("proposal_id", "trigger_type", "mechanism", "target_layer", "falsifier")


def _validate_workflow_proposal(proposal: str | dict[str, Any] | None) -> str | dict[str, Any] | None:
    """Validate optional workflow_proposal (legacy str or structured dict)."""
    if proposal is None or isinstance(proposal, str):
        return proposal
    if not isinstance(proposal, dict):
        raise ValueError(f"workflow_proposal must be str, dict, or None; got {type(proposal).__name__}")
    for key in _PROPOSAL_REQUIRED_KEYS:
        val = proposal.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"workflow_proposal missing non-empty string field {key!r}")
    return dict(proposal)


def _result(
    allowed: bool,
    code: str,
    reason: str,
    prev_workflow: str | None,
    next_workflow: str,
    *,
    peer_triple: str | None = None,
    workflow_proposal: str | dict[str, Any] | None = None,
    escalate_to: str | None = None,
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
    if escalate_to is not None:
        out["escalate_to"] = escalate_to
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
    workflow_proposal: str | dict[str, Any] | None = None,
    reviewer_validity_veto: bool = False,
    unresolved_material_defects: int = 0,
    revision_count: int = 0,
    max_revisions: int = 3,
    require_effort: str | None = None,
) -> dict[str, Any]:
    """Validate a transition between OCMA dynamic workflows (fail-closed)."""
    workflow_proposal = _validate_workflow_proposal(workflow_proposal)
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

    if not isinstance(reviewer_validity_veto, bool):
        return _result(
            False,
            "INVALID_FLAG",
            f"reviewer_validity_veto must be a bool, got {reviewer_validity_veto!r}",
            prev_workflow,
            next_workflow,
            workflow_proposal=workflow_proposal,
        )

    for cnt_val, cnt_lbl in (
        (unresolved_material_defects, "unresolved_material_defects"),
        (revision_count, "revision_count"),
        (max_revisions, "max_revisions"),
    ):
        _, cnt_err = _validate_nonneg_int(cnt_val, cnt_lbl)
        if cnt_err is not None:
            return _result(
                False,
                "INVALID_COUNT",
                cnt_err,
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )

    if peer_vetoes is not None:
        if not isinstance(peer_vetoes, Mapping):
            return _result(
                False,
                "INVALID_VETO_MAP",
                f"peer_vetoes must be a mapping or None, got {type(peer_vetoes).__name__}",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        unknown_veto_keys = sorted(set(peer_vetoes) - set(PEER_STANCES))
        if unknown_veto_keys:
            return _result(
                False,
                "INVALID_VETO_MAP",
                f"peer_vetoes has unknown stance key(s): {unknown_veto_keys}",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        for stance, val in peer_vetoes.items():
            if not isinstance(val, bool):
                return _result(
                    False,
                    "INVALID_VETO_MAP",
                    f"peer_vetoes[{stance!r}] must be a bool, got {val!r}",
                    prev_workflow,
                    next_workflow,
                    workflow_proposal=workflow_proposal,
                )

    if require_effort is not None and (not isinstance(require_effort, str) or not require_effort.strip()):
        return _result(
            False,
            "INVALID_EFFORT_POLICY",
            f"require_effort must be a non-empty string or None, got {require_effort!r}",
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
        if reviewer_validity_veto:
            return _result(
                False,
                "REVIEWER_VALIDITY_VETO",
                "reviewer_validity_veto blocks transition to peer-review even when reviewer_score >= 90",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
            )
        if unresolved_material_defects > 0:
            return _result(
                False,
                "UNRESOLVED_MATERIAL_DEFECTS",
                f"unresolved_material_defects={unresolved_material_defects} blocks transition to peer-review",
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
        if isinstance(require_effort, str) and require_effort.strip():
            required = require_effort.strip()
            matched_effort = str(efforts[0]).strip()
            if matched_effort != required:
                return _result(
                    False,
                    "PEER_REVIEW_EFFORT_POLICY_MISMATCH",
                    f"Matched peer effort {matched_effort!r} does not satisfy require_effort={required!r}",
                    prev_workflow,
                    next_workflow,
                    peer_triple=triple,
                    workflow_proposal=workflow_proposal,
                )

        if reviewer_validity_veto:
            return _result(
                False,
                "REVIEWER_VALIDITY_VETO",
                "reviewer_validity_veto blocks transition to human-review even when all three stances >= 90",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )

        if isinstance(peer_vetoes, Mapping) and any(peer_vetoes.get(s) is True for s in PEER_STANCES):
            vetoed = [s for s in PEER_STANCES if peer_vetoes.get(s) is True]
            return _result(
                False,
                "HUMAN_REVIEW_VALIDITY_VETO",
                f"Validity veto raised by stance(s): {vetoed}",
                prev_workflow,
                next_workflow,
                peer_triple=triple,
                workflow_proposal=workflow_proposal,
            )

        if unresolved_material_defects > 0:
            return _result(
                False,
                "UNRESOLVED_MATERIAL_DEFECTS",
                f"unresolved_material_defects={unresolved_material_defects} blocks transition to human-review",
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
        if prev_workflow in ("reviewer", "peer-review") and revision_count >= max_revisions:
            return _result(
                False,
                "MAX_REVISIONS_EXCEEDED",
                f"revision_count={revision_count} reached max_revisions={max_revisions}; escalate dissent",
                prev_workflow,
                next_workflow,
                workflow_proposal=workflow_proposal,
                escalate_to="human-review-dissent",
            )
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
    thr_val, thr_err = _validate_unit_interval(min_landmark_pass_rate, "min_landmark_pass_rate")
    if thr_err is not None or thr_val is None:
        return {
            "passed": False,
            "code": "INVALID_THRESHOLD",
            "reason": thr_err,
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
            paper_id = str(run["paper_id"]) if run.get("paper_id") is not None else None
            variant = str(run["variant"]) if run.get("variant") is not None else None
            parsed.append(
                {
                    "model": model,
                    "stance": stance,
                    "score": score,
                    "paper_id": paper_id,
                    "variant": variant,
                    "caught_defects": run.get("caught_defects"),
                    "planted_defects": run.get("planted_defects"),
                    "residual_defects": run.get("residual_defects"),
                    "repair_regression": run.get("repair_regression"),
                    "repair_regression_rate": run.get("repair_regression_rate"),
                }
            )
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

    paper_ids = sorted({r["paper_id"] for r in (*lm, *neg) if r["paper_id"] is not None})
    per_paper: dict[str, dict[str, Any]] = {}
    for pid in paper_ids:
        p_lm = [r for r in lm if r["paper_id"] == pid]
        p_neg = [r for r in neg if r["paper_id"] == pid]
        variants = sorted({r["variant"] for r in (*p_lm, *p_neg) if r["variant"] is not None})
        per_paper[pid] = {
            "landmark_count": len(p_lm),
            "landmark_pass_rate": (sum(1 for r in p_lm if r["score"] >= landmark_floor) / len(p_lm)) if p_lm else None,
            "negative_count": len(p_neg),
            "negative_specificity_rate": (sum(1 for r in p_neg if r["score"] < negative_ceiling) / len(p_neg)) if p_neg else None,
            "variants": variants,
        }

    all_runs = (*lm, *neg)
    total_caught = 0.0
    total_planted = 0.0
    has_defect_counts = False
    residual_vals: list[float] = []
    regression_vals: list[float] = []
    for idx, r in enumerate(all_runs):
        cd = r["caught_defects"]
        pd = r["planted_defects"]
        if cd is not None or pd is not None:
            if (
                cd is None
                or pd is None
                or isinstance(cd, bool)
                or isinstance(pd, bool)
                or not isinstance(cd, (int, float))
                or not isinstance(pd, (int, float))
                or not math.isfinite(float(cd))
                or not math.isfinite(float(pd))
                or float(pd) <= 0.0
                or float(cd) < 0.0
                or float(cd) > float(pd)
            ):
                return {
                    "passed": False,
                    "code": "INVALID_RUN",
                    "reason": f"Run #{idx} has invalid caught_defects/planted_defects ({cd!r}/{pd!r}); require 0 <= caught <= planted and planted > 0",
                }
            total_caught += float(cd)
            total_planted += float(pd)
            has_defect_counts = True
        rd = r["residual_defects"]
        if rd is not None:
            if isinstance(rd, bool) or not isinstance(rd, (int, float)) or not math.isfinite(float(rd)) or float(rd) < 0.0:
                return {
                    "passed": False,
                    "code": "INVALID_RUN",
                    "reason": f"Run #{idx} has invalid residual_defects={rd!r}; require finite number >= 0",
                }
            residual_vals.append(float(rd))
        reg_flag = r["repair_regression"]
        reg_rate = r["repair_regression_rate"]
        if reg_flag is not None and not isinstance(reg_flag, bool):
            return {
                "passed": False,
                "code": "INVALID_RUN",
                "reason": f"Run #{idx} repair_regression must be bool or None, got {reg_flag!r}",
            }
        if reg_rate is not None and (
            isinstance(reg_rate, bool)
            or not isinstance(reg_rate, (int, float))
            or not math.isfinite(float(reg_rate))
            or not (0.0 <= float(reg_rate) <= 1.0)
        ):
            return {
                "passed": False,
                "code": "INVALID_RUN",
                "reason": f"Run #{idx} has invalid repair_regression_rate={reg_rate!r}; require finite number in [0, 1]",
            }
        if isinstance(reg_flag, bool):
            regression_vals.append(1.0 if reg_flag else 0.0)
        elif reg_rate is not None:
            regression_vals.append(float(reg_rate))

    detection = {
        "false_pass_rate": (len(neg) - neg_rejected) / len(neg),
        "false_rejection_rate": (len(lm) - lm_passed) / len(lm),
        "defect_recall": (total_caught / total_planted) if has_defect_counts and total_planted > 0.0 else None,
    }
    repair = {
        "residual_defects": statistics.fmean(residual_vals) if residual_vals else None,
        "repair_regression_rate": statistics.fmean(regression_vals) if regression_vals else None,
    }

    minor_mean = per_stance.get("peer-reviewer-minor", {}).get("landmark_mean")
    major_mean = per_stance.get("peer-reviewer-major", {}).get("landmark_mean")
    stance_sep = (minor_mean - major_mean) if (minor_mean is not None and major_mean is not None) else None

    weak_models = [
        m for m, stats in per_model.items() if stats["landmark_pass_rate"] is not None and stats["landmark_pass_rate"] < thr_val
    ]

    if neg_rejected != len(neg) or neg_above_floor > 0:
        code = "NEGATIVE_CONTROL_FAILURE"
        passed = False
        reason = f"Negative controls failed specificity: {neg_rejected}/{len(neg)} < {negative_ceiling:g}, {neg_above_floor} >= {landmark_floor:g}"
    elif lm_rate < thr_val or weak_models:
        code = "LANDMARK_SENSITIVITY_FAILURE"
        passed = False
        if weak_models:
            details = ", ".join(f"{m}={per_model[m]['landmark_pass_rate']:.3f}" for m in weak_models)
            reason = f"Per-model landmark sensitivity below min_landmark_pass_rate {thr_val:.3f}: {details}"
        else:
            reason = f"Landmark sensitivity {lm_rate:.3f} below min_landmark_pass_rate {thr_val:.3f}"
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
        "n_papers": len(per_paper),
        "per_paper": per_paper,
        "detection": detection,
        "repair": repair,
        "per_model": per_model,
        "per_stance": per_stance,
    }


def compute_pareto_frontier(
    arms: Sequence[Mapping[str, Any]],
    *,
    max_false_rejection: float = 0.15,
) -> dict[str, list[dict[str, Any]]]:
    """Filter arms by false_rejection_rate and return non-dominated frontier minimizing (mean_cost, mean_residual_defects)."""
    mfr, mfr_err = _validate_unit_interval(max_false_rejection, "max_false_rejection")
    if mfr_err is not None or mfr is None:
        raise ValueError(mfr_err or "Invalid max_false_rejection")

    feasible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for idx, arm in enumerate(arms):
        if not isinstance(arm, Mapping):
            raise ValueError(f"arms[{idx}] must be a mapping")
        arm_id = arm.get("arm_id")
        if not isinstance(arm_id, str) or not arm_id.strip():
            raise ValueError(f"arms[{idx}].arm_id must be a non-empty string")
        mean_cost, err_cost = _validate_nonneg_float(arm.get("mean_cost"), f"arms[{idx}].mean_cost")
        if err_cost is not None or mean_cost is None:
            raise ValueError(err_cost)
        mean_res, err_res = _validate_nonneg_float(arm.get("mean_residual_defects"), f"arms[{idx}].mean_residual_defects")
        if err_res is not None or mean_res is None:
            raise ValueError(err_res)
        frr, err_frr = _validate_unit_interval(arm.get("false_rejection_rate"), f"arms[{idx}].false_rejection_rate")
        if err_frr is not None or frr is None:
            raise ValueError(err_frr)

        entry = {
            "arm_id": arm_id,
            "mean_cost": mean_cost,
            "mean_residual_defects": mean_res,
            "false_rejection_rate": frr,
        }
        if frr > mfr:
            excluded.append(entry)
        else:
            feasible.append(entry)

    frontier: list[dict[str, Any]] = []
    for candidate in feasible:
        dominated = False
        for other in feasible:
            if other is candidate:
                continue
            if (
                other["mean_cost"] <= candidate["mean_cost"]
                and other["mean_residual_defects"] <= candidate["mean_residual_defects"]
                and (
                    other["mean_cost"] < candidate["mean_cost"]
                    or other["mean_residual_defects"] < candidate["mean_residual_defects"]
                )
            ):
                dominated = True
                break
        if not dominated:
            frontier.append(candidate)

    frontier.sort(key=lambda a: (a["mean_cost"], a["mean_residual_defects"], a["arm_id"]))
    return {"feasible": feasible, "excluded": excluded, "pareto_frontier": frontier}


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
    p_tr.add_argument("--reviewer-validity-veto", action="store_true", help="Mark reviewer validity veto active")
    p_tr.add_argument("--unresolved-material-defects", type=int, default=0)
    p_tr.add_argument("--revision-count", type=int, default=0)
    p_tr.add_argument("--max-revisions", type=int, default=3)
    p_tr.add_argument("--require-effort", default=None, help="Require matched peer effort to equal this policy string")
    p_tr.add_argument("--no-trigger", action="store_true", help="Mark reviewer as not triggering peer-review")
    prop_group = p_tr.add_mutually_exclusive_group()
    prop_group.add_argument("--proposal", default=None, help="Optional GDSS workflow improvement proposal")
    prop_group.add_argument("--proposal-json", default=None, help="Optional structured JSON GDSS workflow improvement proposal")

    p_cal = sub.add_parser("check-calibration", help="Evaluate paired landmark and negative-control calibration runs.")
    p_cal.add_argument("--landmarks", required=True, help="Path to JSON array of landmark runs")
    p_cal.add_argument("--negatives", required=True, help="Path to JSON array of negative-control runs")
    p_cal.add_argument("--landmark-floor", type=float, default=REVIEWER_TRIGGER_FLOOR)
    p_cal.add_argument("--negative-ceiling", type=float, default=NEGATIVE_CONTROL_CEILING)
    p_cal.add_argument("--min-landmark-pass-rate", type=float, default=0.8)

    p_par = sub.add_parser("pareto-frontier", help="Compute cost-residual-defect Pareto frontier under bounded FRR.")
    p_par.add_argument("--arms", required=True, help="Path to JSON array of arm metric dicts")
    p_par.add_argument("--max-false-rejection", type=float, default=0.15)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "check-transition":
        proposal_val: str | dict[str, Any] | None = args.proposal
        if args.proposal_json is not None:
            try:
                proposal_val = json.loads(args.proposal_json)
            except json.JSONDecodeError as exc:
                print(json.dumps({"error": f"Invalid --proposal-json: {exc}"}, indent=2))
                return 2
        try:
            res = validate_transition(
                args.prev_workflow,
                args.next_workflow,
                reviewer_score=args.reviewer_score,
                peer_scores=json.loads(args.peer_scores) if args.peer_scores else None,
                peer_models=json.loads(args.peer_models) if args.peer_models else None,
                peer_efforts=json.loads(args.peer_efforts) if args.peer_efforts else None,
                peer_vetoes=json.loads(args.peer_vetoes) if args.peer_vetoes else None,
                reviewer_triggered=not args.no_trigger,
                reviewer_validity_veto=args.reviewer_validity_veto,
                unresolved_material_defects=args.unresolved_material_defects,
                revision_count=args.revision_count,
                max_revisions=args.max_revisions,
                require_effort=args.require_effort,
                workflow_proposal=proposal_val,
            )
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, indent=2))
            return 2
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

    if args.cmd == "pareto-frontier":
        arms = json.loads(Path(args.arms).read_text(encoding="utf-8"))
        try:
            res = compute_pareto_frontier(arms, max_false_rejection=args.max_false_rejection)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, indent=2))
            return 1
        print(json.dumps(res, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
