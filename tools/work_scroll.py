"""Minimal interoperable work-scroll serialization, deduplication, and privacy guards."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    import fcntl
except ImportError:  # not on Windows: appends run without flock
    fcntl = None  # type: ignore[assignment]

GENESIS_HASH = "GENESIS"
VALID_PHASES = frozenset(
    {"plan", "attack", "defend", "vote", "execute", "verify", "simplify", "seal", "inspect", "freeze"}
)
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

VALID_OUTCOMES = frozenset(
    {"accepted", "completed", "partial", "blocked", "failed", "unknown"}
)
VALID_VISIBILITIES = frozenset({"public", "private"})
_REQUIRED = ("event_id", "project", "objective", "baseline_rev", "result_rev", "outcome", "visibility")
_OPTIONAL_TEXT = ("formation", "timestamp_utc", "feedback", "source_record", "phase", "prev_hash", "block_hash")

# These err toward refusing: "section A:/B" is taken for a drive path.
_PRIVATE_PATTERNS = (
    # not inside a longer path ("docs/home/x", "./media/x"), but also right after a compiler flag ("-I/home/x")
    re.compile(r"(?:(?<![\w.])|(?<![\w./-])--?[A-Za-z]\w*)/(?:home|Users|mnt|media|root|Volumes)/", re.IGNORECASE),
    # "../" up to a root. After one step only a folder in it counts, since a repository may hold "../home/index.md" or "../media/a/b.png"
    re.compile(r"\.\./(?:mnt|(?<=\.\./\.\./)(?:home|Users|media|root|Volumes)|(?:home|Users|root|Volumes)(?=/[^/\s]+/))/", re.IGNORECASE),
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
    phase: str | None = None
    prev_hash: str | None = None
    block_hash: str | None = None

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
        if self.phase is not None:
            out["phase"] = self.phase
        if self.prev_hash is not None:
            out["prev_hash"] = self.prev_hash
        if self.block_hash is not None:
            out["block_hash"] = self.block_hash
        return out

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> WorkScroll:
        """Deserialize a WorkScroll from a JSON mapping; a missing or mistyped field is refused, never filled in."""
        if not isinstance(raw, Mapping):
            raise ValueError(f"a WorkScroll must be a JSON object, not {raw!r}")
        failures = raw.get("failures")
        scroll = cls(
            **{k: raw.get(k) for k in (*_REQUIRED, *_OPTIONAL_TEXT, "costs", "owner_interventions", "handoff")},
            evidence_refs=_strings("evidence_refs", raw.get("evidence_refs")),
            failures=None if failures is None else _strings("failures", failures),
        )
        _check_types(scroll)
        return scroll


def _strings(name: str, raw: Any) -> tuple[str, ...]:
    """A lone string would be split into characters, which no privacy check can read."""
    if not isinstance(raw, (list, tuple)) or not all(isinstance(x, str) for x in raw):
        raise ValueError(f"{name} must be a list of strings, not {raw!r}")
    return tuple(raw)


def _check_types(scroll: WorkScroll) -> None:
    for name in _REQUIRED:
        value = getattr(scroll, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"WorkScroll field {name!r} must be a non-empty string, not {value!r}")
    for name in _OPTIONAL_TEXT:
        if not isinstance(getattr(scroll, name), (str, type(None))):
            raise ValueError(f"WorkScroll field {name!r} must be a string or null")
    _strings("evidence_refs", scroll.evidence_refs)
    _strings("failures", scroll.failures or ())
    n = scroll.owner_interventions
    if n is not None and (type(n) is not int or n < 0):
        raise ValueError(f"owner_interventions must be a count or null, not {n!r}")
    for name in ("costs", "handoff"):
        if not isinstance(getattr(scroll, name), (Mapping, type(None))):
            raise ValueError(f"Invalid {name}: expected an object or null")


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


def _is_valid_parent_hash(value: str | None) -> bool:
    return value == GENESIS_HASH or (isinstance(value, str) and bool(_HEX64_RE.fullmatch(value)))


def compute_block_hash(scroll: WorkScroll, *, prev_hash: str | None = None) -> str:
    """Compute canonical SHA-256 block hash linking this scroll to its parent hash."""
    parent = prev_hash if prev_hash is not None else scroll.prev_hash
    if not _is_valid_parent_hash(parent):
        raise ValueError(f"Invalid prev_hash for block hashing: {parent!r}")
    payload = scroll.to_dict()
    payload["prev_hash"] = parent
    payload.pop("block_hash", None)
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_scroll(scroll: WorkScroll) -> None:
    """Validate required fields, enums, optional hash-chain integrity, and public privacy boundaries."""
    _check_types(scroll)
    if scroll.outcome not in VALID_OUTCOMES:
        raise ValueError(f"Invalid outcome: {scroll.outcome!r}")
    if scroll.visibility not in VALID_VISIBILITIES:
        raise ValueError(f"Invalid visibility: {scroll.visibility!r}")
    if scroll.phase is not None and scroll.phase not in VALID_PHASES:
        raise ValueError(f"Invalid phase: {scroll.phase!r}")
    if scroll.prev_hash is not None and not _is_valid_parent_hash(scroll.prev_hash):
        raise ValueError(f"Invalid prev_hash: {scroll.prev_hash!r}")
    if scroll.block_hash is not None:
        if not _HEX64_RE.fullmatch(scroll.block_hash):
            raise ValueError(f"Invalid block_hash format: {scroll.block_hash!r}")
        if scroll.prev_hash is None:
            raise ValueError("block_hash requires prev_hash")
        expected = compute_block_hash(scroll, prev_hash=scroll.prev_hash)
        if scroll.block_hash != expected:
            raise ValueError(f"block_hash mismatch for {scroll.event_id!r}: expected {expected}, got {scroll.block_hash}")
    if not scroll.evidence_refs or any(not r.strip() for r in scroll.evidence_refs):
        raise ValueError("evidence_refs must contain at least one non-empty locator")
    if scroll.costs is not None:
        for k, v in scroll.costs.items():
            if type(v) not in (int, float) or not 0 <= v < math.inf:
                raise ValueError(f"Invalid cost {k!r}={v!r}: expected finite non-negative number")
    if scroll.handoff is not None:
        required_handoff = ("from", "to", "artifact", "check")
        missing = [k for k in required_handoff if not isinstance(scroll.handoff.get(k), str) or not scroll.handoff[k].strip()]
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
    for line in path.read_text(encoding="utf-8").split("\n"):  # splitlines() would also split inside a string at U+2028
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
    if path.is_file() and path.read_bytes()[-1:] not in (b"", b"\n"):
        line = "\n" + line
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return True


def append_chained_scroll(path: Path, scroll: WorkScroll) -> WorkScroll | None:
    """Append a hash-chained WorkScroll atomically; return chained record or None if event_id already exists."""
    validate_scroll(scroll)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+", encoding="utf-8") as fh:
        if fcntl is not None:
            fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        raw = fh.read()
        existing_lines = [ln for ln in raw.split("\n") if ln.strip()]
        seen_ids: set[str] = set()
        last_scroll: WorkScroll | None = None
        for line in existing_lines:
            rec = WorkScroll.from_dict(json.loads(line))
            seen_ids.add(rec.event_id)
            last_scroll = rec
        if scroll.event_id in seen_ids:
            return None
        if last_scroll is None:
            parent_hash = GENESIS_HASH
        elif last_scroll.block_hash is None or not _HEX64_RE.fullmatch(last_scroll.block_hash):
            raise ValueError(
                "Cannot chain onto unchained scroll file; migrate or start a chained ledger"
            )
        else:
            parent_hash = last_scroll.block_hash
        if scroll.prev_hash is not None and scroll.prev_hash != parent_hash:
            raise ValueError(
                f"Caller prev_hash {scroll.prev_hash!r} does not match chain head {parent_hash!r}"
            )
        new_hash = compute_block_hash(scroll, prev_hash=parent_hash)
        if scroll.block_hash is not None and scroll.block_hash != new_hash:
            raise ValueError(
                f"Caller block_hash {scroll.block_hash!r} does not match computed hash {new_hash!r}"
            )
        chained = dataclasses.replace(scroll, prev_hash=parent_hash, block_hash=new_hash)
        validate_scroll(chained)
        line = json.dumps(chained.to_dict(), sort_keys=True, allow_nan=False) + "\n"
        if raw and not raw.endswith("\n"):
            line = "\n" + line
        fh.seek(0, os.SEEK_END)
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())
    return chained


def verify_scroll_chain(path: Path) -> dict[str, Any]:
    """Verify hash-chain linkage, uniqueness, schema, and privacy boundaries of a chained JSONL scroll file."""
    if not path.is_file():
        return {"ok": False, "count": 0, "head_hash": None, "errors": [f"file not found: {path.name}"]}
    errors: list[str] = []
    seen_ids: set[str] = set()
    expected_prev: str | None = GENESIS_HASH
    head_hash: str | None = None
    count = 0
    allowed_keys = set(_REQUIRED) | set(_OPTIONAL_TEXT) | {"evidence_refs", "costs", "failures", "owner_interventions", "handoff"}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not line.strip():
            continue
        count += 1
        try:
            obj = json.loads(line)
            rec = WorkScroll.from_dict(obj)
        except Exception as exc:
            errors.append(f"line {lineno}: invalid record: {exc}")
            expected_prev = None
            head_hash = None
            continue
        extra_keys = sorted(set(obj) - allowed_keys)
        if extra_keys:
            errors.append(f"line {lineno}: unexpected keys in chained record: {extra_keys}")
        if rec.event_id in seen_ids:
            errors.append(f"line {lineno}: duplicate event_id {rec.event_id!r}")
        seen_ids.add(rec.event_id)
        if rec.prev_hash != expected_prev:
            errors.append(
                f"line {lineno}: prev_hash mismatch (expected {expected_prev!r}, got {rec.prev_hash!r})"
            )
        if rec.block_hash is None:
            errors.append(f"line {lineno}: missing block_hash")
            expected_prev = None
            head_hash = None
        else:
            try:
                validate_scroll(rec)
            except Exception as exc:
                errors.append(f"line {lineno}: {exc}")
            expected_prev = rec.block_hash
            head_hash = rec.block_hash
    return {"ok": not errors, "count": count, "head_hash": head_hash, "errors": errors}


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
    """Adapt a JaxFNE execution trace into a WorkScroll; an outcome or formation it does not name stays unknown."""
    objective = str(trace["campaign"])
    result_rev = str(trace["rc_sha"])
    blocks = trace.get("blocks", ())
    baseline_rev = str(blocks[0]["sha"]) if blocks else "unknown"
    refs = (
        _strings("evidence_refs", evidence_refs)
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
        outcome=trace.get("outcome") or "unknown",
        evidence_refs=refs,
        visibility=visibility,
        formation=trace.get("formation"),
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


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OCMA WorkScroll utilities")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_verify = sub.add_parser("verify", help="Verify a hash-chained JSONL work-scroll file")
    p_verify.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "verify":
        if not args.path.is_file():
            print(json.dumps({"ok": False, "count": 0, "head_hash": None, "errors": [f"file not found: {args.path.name}"]}, indent=2))
            return 2
        report = verify_scroll_chain(args.path)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(_main())
