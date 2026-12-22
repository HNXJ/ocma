"""Minimal interoperable work-scroll serialization, deduplication, and privacy guards."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

VALID_OUTCOMES = frozenset(
    {"accepted", "completed", "partial", "blocked", "failed", "unknown"}
)
VALID_VISIBILITIES = frozenset({"public", "private"})

# These err toward refusing: "section A:/B" is taken for a drive path.
_PRIVATE_PATTERNS = (
    re.compile(r"(?<![\w.-])/(?:home|Users|mnt|media|root|Volumes)/", re.IGNORECASE),
    re.compile(r"\b[A-Za-z]:[\\/]"),
    re.compile(r"\bhnxj/(?:jynx|jarness|ocma-private)\b", re.IGNORECASE),
)


def canonical_event_id(project: str, result_rev: str, objective: str) -> str:
    """Return a deterministic event_id for idempotent scroll deduplication."""
    proj = project.strip().lower()
    rev = result_rev.strip()[:12] or "unknown"
    digest = hashlib.sha256(
        f"{proj}|{result_rev.strip()}|{objective.strip()}".encode("utf-8")
    ).hexdigest()[:10]
    return f"scroll-{proj}-{rev}-{digest}"


@dataclass(frozen=True)
class WorkScroll:
    """Single append-only work-scroll record referencing primary execution evidence."""

    event_id: str
    project: str
    objective: str
    baseline_rev: str
    result_rev: str
    outcome: str
    evidence_refs: tuple[str, ...]
    visibility: str = "public"
    formation: str | None = None
    timestamp_utc: str | None = None
    costs: Mapping[str, float | int | str] | None = None
    failures: tuple[str, ...] | None = None
    owner_interventions: int | None = None
    feedback: str | None = None
    source_record: str | None = None
    handoff: Mapping[str, str] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize to JSON-compatible dict, preserving None for unknown optional fields."""
        out: dict[str, Any] = {
            "event_id": self.event_id,
            "project": self.project,
            "objective": self.objective,
            "baseline_rev": self.baseline_rev,
            "result_rev": self.result_rev,
            "outcome": self.outcome,
            "evidence_refs": list(self.evidence_refs),
            "visibility": self.visibility,
            "formation": self.formation,
            "timestamp_utc": self.timestamp_utc,
            "costs": dict(self.costs) if self.costs is not None else None,
            "failures": list(self.failures) if self.failures is not None else None,
            "owner_interventions": self.owner_interventions,
            "feedback": self.feedback,
            "source_record": self.source_record,
        }
        if self.handoff is not None:
            out["handoff"] = dict(self.handoff)
        return out

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> WorkScroll:
        """Deserialize a WorkScroll from a JSON mapping."""
        refs = _strings("evidence_refs", raw.get("evidence_refs", ()))
        failures_raw = raw.get("failures")
        failures = _strings("failures", failures_raw) if failures_raw is not None else None
        costs_raw = raw.get("costs")
        costs = dict(costs_raw) if costs_raw is not None else None
        handoff_raw = raw.get("handoff")
        handoff = {str(k): str(v) for k, v in handoff_raw.items()} if handoff_raw is not None else None
        return cls(
            event_id=str(raw["event_id"]),
            project=str(raw["project"]),
            objective=str(raw["objective"]),
            baseline_rev=str(raw["baseline_rev"]),
            result_rev=str(raw["result_rev"]),
            outcome=str(raw["outcome"]),
            evidence_refs=refs,
            visibility=str(raw.get("visibility", "public")),
            formation=raw.get("formation"),
            timestamp_utc=raw.get("timestamp_utc"),
            costs=costs,
            failures=failures,
            owner_interventions=raw.get("owner_interventions"),
            feedback=raw.get("feedback"),
            source_record=raw.get("source_record"),
            handoff=handoff,
        )


def _strings(name: str, raw: Any) -> tuple[str, ...]:
    """A lone string would be split into characters, which no privacy check can read."""
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"{name} must be a list, not {raw!r}")
    return tuple(str(x) for x in raw)


def _iter_strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, Mapping):
        out: list[str] = []
        for k, v in obj.items():
            out.extend(_iter_strings(k))
            out.extend(_iter_strings(v))
        return out
    if isinstance(obj, (list, tuple)):
        out = []
        for item in obj:
            out.extend(_iter_strings(item))
        return out
    return []


def validate_scroll(scroll: WorkScroll) -> None:
    """Validate required fields, enums, and public privacy boundaries."""
    for field_name in (
        "event_id",
        "project",
        "objective",
        "baseline_rev",
        "result_rev",
    ):
        if not getattr(scroll, field_name).strip():
            raise ValueError(f"WorkScroll field {field_name!r} must be non-empty")
    if scroll.outcome not in VALID_OUTCOMES:
        raise ValueError(f"Invalid outcome: {scroll.outcome!r}")
    if scroll.visibility not in VALID_VISIBILITIES:
        raise ValueError(f"Invalid visibility: {scroll.visibility!r}")
    if not scroll.evidence_refs or any(not r.strip() for r in scroll.evidence_refs):
        raise ValueError("evidence_refs must contain at least one non-empty locator")
    if scroll.costs is not None:
        for k, v in scroll.costs.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)) or float(v) < 0.0:
                raise ValueError(f"Invalid cost {k!r}={v!r}: expected finite non-negative number")
    if scroll.handoff is not None:
        required_handoff = ("from", "to", "artifact", "check")
        missing = [k for k in required_handoff if k not in scroll.handoff or not str(scroll.handoff[k]).strip()]
        if missing:
            raise ValueError(f"Invalid handoff: missing/empty keys {missing}")
    if scroll.visibility == "public":
        for text in _iter_strings(scroll.to_dict()):
            for pat in _PRIVATE_PATTERNS:
                if pat.search(text):
                    raise ValueError(
                        f"Public scroll {scroll.event_id!r} leaks private path or repo: {text!r}"
                    )


def load_scrolls(path: Path) -> tuple[WorkScroll, ...]:
    """Load all WorkScroll records from a JSONL file."""
    if not path.is_file():
        return ()
    out: list[WorkScroll] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(WorkScroll.from_dict(json.loads(line)))
    return tuple(out)


def append_scroll(path: Path, scroll: WorkScroll) -> bool:
    """Append a validated scroll if its event_id is not already present; return True if added."""
    validate_scroll(scroll)
    existing = load_scrolls(path)
    if any(item.event_id == scroll.event_id for item in existing):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(scroll.to_dict(), sort_keys=True) + "\n"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return True


def export_public_scrolls(scrolls: Sequence[WorkScroll]) -> tuple[WorkScroll, ...]:
    """Filter to visibility='public' and enforce public privacy boundaries."""
    public: list[WorkScroll] = []
    for scroll in scrolls:
        if scroll.visibility == "public":
            validate_scroll(scroll)
            public.append(scroll)
    return tuple(public)


def adapt_jaxfne_trace_to_scroll(
    trace: Mapping[str, Any],
    *,
    source_ref: str,
    visibility: str = "public",
    evidence_refs: Sequence[str] | None = None,
    feedback: str | None = None,
) -> WorkScroll:
    """Adapt an existing JaxFNE execution trace JSON dict into a WorkScroll."""
    objective = str(trace["campaign"])
    result_rev = str(trace["rc_sha"])
    blocks = trace.get("blocks", ())
    baseline_rev = str(blocks[0]["sha"]) if blocks else "unknown"
    refs = (
        tuple(evidence_refs)
        if evidence_refs is not None
        else (source_ref,)
    )
    failures: list[str] = []
    for item in trace.get("failed_dispatches", ()):
        if isinstance(item, Mapping):
            failures.append(
                f"{item.get('tool', 'unknown')}:{item.get('error', 'failed')}"
            )
        else:
            failures.append(str(item))
    wall_s = trace.get("gpu_sweep_wall_s")
    costs = {"gpu_sweep_wall_s": wall_s} if wall_s is not None else None
    return WorkScroll(
        event_id=canonical_event_id("jaxfne", result_rev, objective),
        project="jaxfne",
        objective=objective,
        baseline_rev=baseline_rev,
        result_rev=result_rev,
        outcome="accepted",
        evidence_refs=refs,
        visibility=visibility,
        formation="PREE+GDSS",
        timestamp_utc=str(trace["date"]) if trace.get("date") else None,
        costs=costs,
        failures=tuple(failures) if failures else None,
        owner_interventions=trace.get("owner_interventions"),
        feedback=feedback,
        source_record=source_ref,
    )


def summarize_natural_scrolls(scrolls: Sequence[WorkScroll]) -> dict[str, Any]:
    """Produce a non-comparative observational summary from natural work scrolls."""
    by_outcome: dict[str, int] = {}
    interventions = 0
    known_costs = 0
    unknown_costs = 0
    feedback_items: list[str] = []
    for scroll in scrolls:
        by_outcome[scroll.outcome] = by_outcome.get(scroll.outcome, 0) + 1
        if scroll.owner_interventions is not None:
            interventions += scroll.owner_interventions
        if scroll.costs is not None:
            known_costs += 1
        else:
            unknown_costs += 1
        if scroll.feedback:
            feedback_items.append(scroll.feedback)
    return {
        "evidence_kind": "observational_non_comparative",
        "total_scrolls": len(scrolls),
        "by_outcome": by_outcome,
        "known_owner_interventions": interventions,
        "known_cost_records": known_costs,
        "unknown_cost_records": unknown_costs,
        "feedback_items": feedback_items,
    }
