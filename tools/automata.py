"""ocma-automata: autonomous PREE+GDSS state machine with 100-point scored voting.

Standard library only (Python >=3.11). Public OCMA stream-automata engine.

Core contract:
  1. Reads a project's control stacks (artifacts/open_stack.md and todo_stack.md).
  2. Runs a serial role ring (Planner -> Critic -> Defender -> Panel Vote -> Executor
     -> Verifier -> Simplifier) while actionable open/todo items remain.
  3. Decides between options via 100-point scored voting with noncompensatory hard
     vetoes (owner-reserved acts, failing gates, missing authority) and a deterministic
     tie-break.
  4. Once actionable and read-first items are clear, transitions to CHECKPOINT_SEAL and then
     CREATIVE_INSPECT (whole-project sweep through CREATIVE_LENSES,
     anchored to the project's grand goal).
  5. Ends at COMPLETE, ALL_REMAINING_OWNER_BLOCKED, WAITING, RESOURCES_EXHAUSTED,
     or NO_POSITIVE_VALUE_ACTION.

The command line supports `status`, `vote`, `record`, `verify-ledger`, `lessons`,
`export-scroll`, `propose`, `verify-proposal`, and `retire-check` (reusing sibling
`tools/work_scroll.py` for hash chains and public privacy firewall checks,
`tools/review_record.py` for non-writer review verification, and
`tools/adaptive_horizon.py` for DAG horizon queries).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
from collections.abc import Iterable
from dataclasses import dataclass, field, fields, replace
from pathlib import Path
from typing import Any

_TOOLS_DIR = str(Path(__file__).resolve().parent)
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)
import work_scroll as _ws  # noqa: E402

try:
    import fcntl
except ImportError:  # not on Windows: records are then written without a lock
    fcntl = None  # type: ignore[assignment]

ROLE_RING: tuple[str, ...] = (
    "planner",
    "critic",
    "defender",
    "panel",
    "executor",
    "verifier",
    "simplifier",
)

CANONICAL_TERMINAL_STATES: tuple[str, ...] = (
    "COMPLETE",
    "ALL_REMAINING_OWNER_BLOCKED",
    "WAITING",
    "RESOURCES_EXHAUSTED",
    "NO_POSITIVE_VALUE_ACTION",
)

LEGACY_STATE_ALIASES: dict[str, str] = {
    "OWNER_BLOCKED": "ALL_REMAINING_OWNER_BLOCKED",
    "CONVERGED_PEAK": "COMPLETE",
    "BUDGET_EXHAUSTED": "RESOURCES_EXHAUSTED",
}

STATES: tuple[str, ...] = (
    "SYNC_STACKS",
    "PREE_GDSS_LOOP",
    "VOTE_DECISION",
    "EXECUTE_VERIFY",
    "CHECKPOINT_SEAL",
    "CREATIVE_INSPECT",
    *CANONICAL_TERMINAL_STATES,
)

CREATIVE_LENSES: tuple[str, ...] = (
    "minimal_edits",
    "features",
    "organization",
    "style",
    "controls",
    "identifiability",
    "reproducibility",
    "falsification",
)

EVIDENCE_STATUSES: tuple[str, ...] = ("untested", "verified", "failed", "null_result")
RECORD_EVENTS: tuple[str, ...] = (
    "checkpoint",
    "experiment",
    "falsifier",
    "negative_result",
    "transition",
    "lesson",
    "council_review",
    "stream_cursor",
    "proposal",
    "proposal_verify",
    "proposal_catch",
)
PROPOSAL_TRIGGERS: tuple[str, ...] = (
    "recurring_lesson",
    "stagnation",
    "repair_regression",
    "evaluator_defect",
    "claim_card_threshold",
)
PROPOSAL_LAYERS: tuple[str, ...] = ("validator", "test", "skill", "formation", "rule")
PROPOSAL_AUTHORITIES: tuple[str, ...] = (
    "agent_reversible_gate",
    "workflow_spec",
    "owner_reserved_governance_or_api",
)
PROPOSAL_STATES: tuple[str, ...] = (
    "PROPOSED",
    "VERIFIED_CANDIDATE",
    "APPLIED",
    "AWAITING_OWNER",
    "RETIRE_CANDIDATE",
)
SEAL_MANIFEST_RELS: tuple[str, ...] = (
    "formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json",
    "cases/ocma2_routing_v2/V2_SEAL_MANIFEST.json",
)
CLAIM_CARD_AUDIT_THRESHOLD = 10
_EXP_VALID_TYPES = frozenset({"init", "reserve", "settle", "reconcile", "denied"})
_EXP_EPS = 1e-9
RECORD_OUTCOMES: tuple[str, ...] = ("pass", "fail", "null", "blocked", "info")
GENESIS_HASH = _ws.GENESIS_HASH
_HEX64_RE = _ws._HEX64_RE
VALID_POSTURES: tuple[str, ...] = ("active", "maintenance_only", "frozen")
LESSON_LAYERS: tuple[str, ...] = ("validator", "test", "skill", "formation", "rule", "none")
SCROLL_EXPORT_EVENTS: tuple[str, ...] = (
    "checkpoint",
    "experiment",
    "council_review",
    "lesson",
    "falsifier",
    "negative_result",
)
SCROLL_VISIBILITIES: tuple[str, ...] = _ws.VALID_VISIBILITIES
_SCROLL_OUTCOME_MAP: dict[str, str] = {
    "pass": "accepted",
    "fail": "failed",
    "null": "completed",
    "blocked": "blocked",
    "info": "completed",
}
_SCROLL_PHASE_MAP: dict[str, str] = {
    "checkpoint": "seal",
    "experiment": "execute",
    "council_review": "defend",
    "lesson": "simplify",
    "falsifier": "verify",
    "negative_result": "verify",
}
_EXTRA_FIREWALL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bocma[-_ ]?g[0-9]+\b", re.IGNORECASE),
)
_PUBLIC_FIREWALL_PATTERNS: tuple[re.Pattern[str], ...] = (
    *_ws._PRIVATE_PATTERNS,
    *_EXTRA_FIREWALL_PATTERNS,
)
_POSTURE_RE = re.compile(r"(?im)^\s*(?:[-*]\s*)?\*{0,2}posture\*{0,2}\s*:\s*`?([a-z_]+)`?")
_LOCALIZED_FREEZE_RE = re.compile(r"(?im)^\s*(?:[-*]\s*)?\*{0,2}localized_freeze\*{0,2}\s*:\s*`?(true|false)`?")
_STAMP_SHA_RE = re.compile(r"(?im)\bstamp\b[^@\n]*@`?([0-9a-f]{7,40})`?")
_GOAL_LINE_RE = re.compile(r"(?m)^\s*(?:[-*]\s*|\|\s*)?\*{0,2}(G-\d+[A-Za-z0-9._-]*)\*{0,2}[ \t]*[:|][ \t]*(.+)$")
_GOAL_PROPOSED_RE = re.compile(r"\bproposed\b", re.IGNORECASE)
_CHECKBOX_RE = re.compile(r"(?m)^\s*-\s*\[([ xX])\]\s+")
_SCROLL_MODES: tuple[str, ...] = ("NO_FORMATION", "PREE", "GDSS", "Autofleet")
_SCOPE_CLASSES: tuple[str, ...] = ("S_code", "S_docs", "S_state")
_VALID_SCROLL_PHASES: tuple[str, ...] = _ws.VALID_PHASES

DEFAULT_OWNER_ALIASES: tuple[str, ...] = ("owner",)
_OWNER_ALIASES: tuple[str, ...] = DEFAULT_OWNER_ALIASES
_GOAL_UNAUTHORIZED_RE: re.Pattern[str] = re.compile("")
OWNER_BLOCK_KEYWORDS: tuple[str, ...] = ()
_OWNER: re.Pattern[str] = re.compile("")
_OWNER_ASKS: re.Pattern[str] = re.compile("")
_FREE: re.Pattern[str] = re.compile("")


def _parse_owner_aliases_str(raw: str | None) -> tuple[str, ...]:
    if not raw or not raw.strip():
        return DEFAULT_OWNER_ALIASES
    aliases = [tok.strip().lower() for tok in raw.split(",") if tok.strip()]
    if "owner" not in aliases:
        aliases.append("owner")
    return tuple(dict.fromkeys(aliases))


def configure_owner_aliases(aliases: Iterable[str] | None = None) -> tuple[str, ...]:
    """Configure owner-identifier tokens used to classify owner-blocked items and goals."""
    global _OWNER_ALIASES, _GOAL_UNAUTHORIZED_RE, OWNER_BLOCK_KEYWORDS, _OWNER, _OWNER_ASKS, _FREE
    raw_list = list(aliases) if aliases is not None else list(_parse_owner_aliases_str(os.environ.get("OCMA_OWNER_ALIASES")))
    norm = [tok.strip().lower() for tok in raw_list if isinstance(tok, str) and tok.strip()]
    if "owner" not in norm:
        norm.append("owner")
    dedup = tuple(sorted(dict.fromkeys(norm), key=len, reverse=True))
    _OWNER_ALIASES = dedup
    alt = "|".join(re.escape(a) for a in dedup)
    alt_plural = "|".join((f"{re.escape(a)}s?" if a == "owner" else re.escape(a)) for a in dedup)
    _GOAL_UNAUTHORIZED_RE = re.compile(
        rf"(?:\bproposed\b|\bunapproved\b|\bunauthorized\b|\bunratified\b"
        rf"|\[draft\]|\(draft\)|\bstatus\s*:\s*draft\b|\bdraft\s+goal\b"
        rf"|\bawaiting\s+(?:{alt})\s+(?:ratification|approval|authorization)\b"
        rf"|\bpending\s+(?:{alt})\s+(?:ratification|approval|authorization)\b"
        rf"|\bon\s+hold\b|\bheld\b|\bdeferred\b|\bretired\b"
        rf"|\[closed\]|\(closed\)|\bstatus\s*:\s*closed\b"
        rf"|\bdo\s+not\s+work\b|\bnot\s+actionable\b"
        rf"|\bautonomy\s*:\s*none\b|\bowner[- ]reserved\b)",
        re.IGNORECASE,
    )
    kw_list = [
        "owner ruling",
        "owner-reserved",
        "owner sign-off",
        "awaits owner",
        "external send",
    ]
    for a in dedup:
        kw_list.append(f"waiting on {a}")
        kw_list.append(f"blocked by: {a}")
    OWNER_BLOCK_KEYWORDS = tuple(dict.fromkeys(kw_list))
    _OWNER = re.compile(rf"\b({alt_plural})\b")
    _OWNER_ASKS = re.compile(
        rf"\b(?:waits on|waiting on|needs) +(?:the )?(?:project )?(?:{alt})\b"
        rf"|\bowner: *`?(?:{alt})\b"
        rf"|\bblock(?:ed|ers?)\b(?![ \t]+(?:by|on)\b)[^.;|]{{0,30}}?\b(?:{alt})\b"
    )
    _FREE = re.compile(
        rf"(?:(?:none|nothing|n/a)\b|[-—])(?:\s*\([^)]*\b(?:{alt}) ruled\b[^)]*\))?"
    )
    return _OWNER_ALIASES


configure_owner_aliases()

_AUTONOMY_NONE = re.compile(r"\bautonomy\s*:\s*`?none`?\b")
_CLAUSE = re.compile(r"(?<!`)\bblocked[ \t]+(?:by|on)\b[ \t]*(:?)")  # a quoted `blocked by: is prose
_CLOSED = re.compile(  # a heading over retired items; group 1: retired only until something happens
    r"\b(?:not actionable|do not re-?add)\b(?:.*?\b(until|unless|without)\b)?"
)
_EMPHASIS = re.compile(r"\*+|(?<!\w)_+|_+(?!\w)")  # not the underscores inside an id
_UNFINISHED = re.compile(r"(?<!`)\bblocked[ \t]+(?:by|on)\b(?:.*,|[ \t]*:?)[\s_`.]*$")  # "Blocked by:" or "by: X,"
_HEADING = re.compile(r"(#+)\s+(.*)$")
_LIST_LINE = re.compile(r"(?:[-*+]|\d+[.)])\s+")
_FENCE = re.compile(r"\s*(?:(`{3,})[^`]*|(~{3,})[^~]*)$")

KINDS: tuple[str, ...] = ("actionable", "read_first", "waiting", "owner_blocked")  # least to most strict

DEFAULT_DECISION_FLOOR = 60.0
DEFAULT_CREATIVE_FLOOR = 75.0
DEFAULT_MAX_CREATIVE_CYCLES = 2


class AutomataError(ValueError):
    """Raised on invalid ballots or options, or when there is no stack to read."""


def _check_fields(cls: type, d: dict[str, Any], flags: tuple[str, ...]) -> None:
    """A misspelled or string-valued veto must not be dropped or read as true."""
    unknown = sorted(set(d) - {f.name for f in fields(cls)})
    if unknown:
        raise AutomataError(f"{cls.__name__} has unknown keys {unknown}: {d!r}")
    for key in flags:
        if not isinstance(d.get(key, False), bool):
            raise AutomataError(f"{cls.__name__} field {key!r} must be true or false: {d!r}")


@dataclass(frozen=True)
class Option:
    option_id: str
    title: str
    reversible: bool = True
    owner_reserved: bool = False
    estimated_cost: float = 0.0
    lens: str | None = None
    grand_goal_link: str = ""
    falsifier: str = ""
    evidence_status: str = "untested"

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Option":
        _check_fields(Option, d, ("reversible", "owner_reserved"))
        raw_oid = d.get("option_id")
        raw_title = d.get("title")
        if not isinstance(raw_oid, str) or not isinstance(raw_title, str):
            raise AutomataError(f"Option missing string option_id or title: {d!r}")
        oid = raw_oid.strip()
        title = raw_title.strip()
        if not oid or not title:
            raise AutomataError(f"Option missing option_id or title: {d!r}")
        try:
            cost = float(d.get("estimated_cost", 0.0))
        except (TypeError, ValueError):
            raise AutomataError(f"Option {oid!r} has invalid estimated_cost: {d['estimated_cost']!r}") from None
        if not math.isfinite(cost) or cost < 0.0:
            raise AutomataError(f"Option {oid!r} has invalid estimated_cost: {cost!r}")
        lens = d.get("lens")
        if lens is not None and lens not in CREATIVE_LENSES:
            raise AutomataError(f"Option {oid!r} has unknown creative lens: {lens!r}")
        raw_falsifier = d.get("falsifier", "")
        if raw_falsifier is not None and not isinstance(raw_falsifier, str):
            raise AutomataError(f"Option {oid!r} field 'falsifier' must be a string: {raw_falsifier!r}")
        falsifier = (raw_falsifier or "").strip()
        raw_ev = d.get("evidence_status", "untested")
        if not isinstance(raw_ev, str):
            raise AutomataError(f"Option {oid!r} field 'evidence_status' must be a string: {raw_ev!r}")
        ev = raw_ev.strip()
        if ev not in EVIDENCE_STATUSES:
            raise AutomataError(f"Option {oid!r} has invalid evidence_status: {ev!r}")
        raw_goal = d.get("grand_goal_link", "")
        if raw_goal is not None and not isinstance(raw_goal, str):
            raise AutomataError(f"Option {oid!r} field 'grand_goal_link' must be a string: {raw_goal!r}")
        return Option(
            option_id=oid,
            title=title,
            reversible=d.get("reversible", True),
            owner_reserved=d.get("owner_reserved", False),
            estimated_cost=cost,
            lens=lens,
            grand_goal_link=(raw_goal or "").strip(),
            falsifier=falsifier,
            evidence_status=ev,
        )


@dataclass(frozen=True)
class Ballot:
    voter: str
    option_id: str
    score: float
    rationale: str
    veto: bool = False
    veto_reason: str = ""
    model_family: str | None = None

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Ballot":
        _check_fields(Ballot, d, ("veto",))
        raw_voter = d.get("voter")
        raw_oid = d.get("option_id")
        raw_rationale = d.get("rationale")
        if not isinstance(raw_voter, str) or not isinstance(raw_oid, str):
            raise AutomataError(f"Ballot missing string voter or option_id: {d!r}")
        voter = raw_voter.strip()
        oid = raw_oid.strip()
        if not voter or not oid:
            raise AutomataError(f"Ballot missing voter or option_id: {d!r}")
        if not isinstance(raw_rationale, str) or not raw_rationale.strip():
            raise AutomataError(f"Ballot ({voter}, {oid}) missing non-empty rationale")
        rationale = raw_rationale.strip()
        raw_score = d.get("score")
        if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
            raise AutomataError(f"Ballot ({voter}, {oid}) score must be numeric 0..100: {raw_score!r}")
        score = float(raw_score)
        if not math.isfinite(score) or score < 0.0 or score > 100.0:
            raise AutomataError(f"Ballot ({voter}, {oid}) score out of range [0, 100]: {score!r}")
        veto = d.get("veto", False)
        raw_vr = d.get("veto_reason")
        if raw_vr is not None and not isinstance(raw_vr, str):
            raise AutomataError(f"Ballot ({voter}, {oid}) field 'veto_reason' must be a string or null: {raw_vr!r}")
        veto_reason = (raw_vr or "").strip()
        if veto and not veto_reason:
            raise AutomataError(f"Ballot ({voter}, {oid}) sets veto=True without veto_reason")
        if veto_reason and not veto:
            raise AutomataError(f"Ballot ({voter}, {oid}) has a veto_reason without veto=True")
        fam_raw = d.get("model_family")
        if fam_raw is not None and not isinstance(fam_raw, str):
            raise AutomataError(f"Ballot ({voter}, {oid}) field 'model_family' must be a string or null: {fam_raw!r}")
        fam = fam_raw.strip().casefold() if fam_raw and fam_raw.strip() else None
        return Ballot(
            voter=voter,
            option_id=oid,
            score=score,
            rationale=rationale,
            veto=veto,
            veto_reason=veto_reason,
            model_family=fam,
        )


@dataclass
class AutomataState:
    grand_goal: str
    state: str = "SYNC_STACKS"
    cycle: int = 0
    creative_cycles: int = 0
    max_creative_cycles: int = DEFAULT_MAX_CREATIVE_CYCLES
    budget_remaining: float | None = None
    last_checkpoint_sha: str | None = None
    open_actionable: list[str] = field(default_factory=list)
    open_read_first: list[str] = field(default_factory=list)
    open_owner_blocked: list[str] = field(default_factory=list)
    open_waiting: list[str] = field(default_factory=list)
    todo_actionable: list[str] = field(default_factory=list)
    todo_read_first: list[str] = field(default_factory=list)
    todo_owner_blocked: list[str] = field(default_factory=list)
    todo_waiting: list[str] = field(default_factory=list)
    active_role_index: int = 0
    posture: str = "active"
    localized_freeze: bool = False

    @property
    def active_role(self) -> str:
        return ROLE_RING[self.active_role_index % len(ROLE_RING)]


def _strictest(kinds: Iterable[str]) -> str:
    return max(kinds, key=KINDS.index, default="actionable")


def _low(text: str) -> str:
    return _EMPHASIS.sub("", text.lower())


def _names_owner(text: str) -> bool:
    return _OWNER.search(_low(text)) is not None


def _context(sections: list[tuple[int, str, list[str]]]) -> str:
    """"read_first" when the headings or loose lines above an item name the owner, or the file's preamble blocks."""
    retired = _retired(sections) is not None
    for level, title, lines in sections:
        if level <= 1 and retired:  # the preamble does not bring a retired item back
            continue
        held = _CLOSED.search(title)
        if level > 1 and (held and held.group(1) or any(map(_names_owner, [title, *lines]))):
            return "read_first"
        if any(_block(line) != "actionable" for line in (lines if level <= 1 else [title, *lines])):
            return "read_first"
    return "actionable"


def _retired(sections: list[tuple[int, str, list[str]]]) -> str | None:
    """The `##` or deeper heading above that says its items are not actionable, if any."""
    for level, title, _ in sections:
        if level > 1 and _CLOSED.search(title):
            return title
    return None


def _left_out(kind: str, named: bool, note: str, warnings: list[str]) -> bool:
    """A retired item is in no list, unless it waits for the owner, or it or its surroundings name the owner."""
    if not note or named or kind == "owner_blocked":
        return False
    warnings.append(note)
    return True


def _note_retired(where: str, sections: list[tuple[int, str, list[str]]], text: str) -> str:
    title = _retired(sections)
    return "" if title is None else f"{where}: left out, its heading says it is not actionable ({title}): {text}"


def _note_preamble(where: str, sections: list[tuple[int, str, list[str]]], line: str, warnings: list[str]) -> None:
    if sections[-1][0] <= 1 and _block(line) != "actionable":  # the preamble describes the file
        warnings.append(f"{where}: block wording outside a section, the free items below it are read_first: {line}")


def _enter(sections: list[tuple[int, str, list[str]]], level: int, title: str) -> None:
    """Close the sections that this heading ends and open its own. Level 0 is the text before any heading."""
    sections[:] = [s for s in sections if s[0] < level]
    sections.append((level, title, []))


def _block(text: str) -> str:
    """Who one statement waits for: "owner_blocked", "waiting" (anything else it names) or "actionable"."""
    low = _low(text)
    if any(kw in low for kw in OWNER_BLOCK_KEYWORDS) or _OWNER_ASKS.search(low) or _AUTONOMY_NONE.search(low):
        return "owner_blocked"
    kind = "actionable"
    parts = _CLAUSE.split(low)
    for colon, after in zip(parts[1::2], parts[2::2]):
        clause = after.strip(" :`_.")
        free = _FREE.match(clause)
        if free:  # "none" ends before a note on it, or before the next field
            clause = clause[free.end():].split("closes when")[0]
        if _OWNER.search(clause):
            return "owner_blocked"
        if colon:  # without a colon and an owner, "blocked by" is prose
            kind = "actionable" if free else "waiting"
    return kind


def _lines(path: Path, warnings: list[str]) -> list[tuple[int, str]]:
    """The numbered lines of a stack, without fenced code."""
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[tuple[int, str]] = []
    i = 0
    while i < len(lines):
        fence = _FENCE.match(lines[i])
        if fence:
            mark = fence.group(1) or fence.group(2)
            end = next(
                (j for j in range(i + 1, len(lines))
                 if lines[j].strip().startswith(mark) and not lines[j].strip().strip(mark[0])),
                None,
            )
            if end is not None:
                i = end + 1
                continue
            warnings.append(f"{path.name}:{i + 1}: code fence never closes, read as text: {lines[i].strip()}")
        out.append((i + 1, lines[i].expandtabs(4)))
        i += 1
    return out


def _todo_items(path: Path, warnings: list[str]) -> list[tuple[str, str, list[str], bool, str]]:
    """(first line, kind, statements, names the owner, note if retired) of each open `- ` item.

    Indented lines and sub-bullets belong to their item.
    """
    items: list[tuple[str, list[str], bool, list[str], str, str]] = []
    # first line, statements, under a waiting heading, section lines, context, note if retired
    item: list[str] | None = None  # statements of the item being read
    item_indent = 0
    skip: tuple[int, bool] | None = None  # indent of a done or unread item; warn about what is under it
    waiting_level: int | None = None
    sections: list[tuple[int, str, list[str]]] = [(0, "", [])]  # heading level, title, lines that are not items
    blank = False
    for n, raw in _lines(path, warnings):
        s = raw.strip()
        if not s:
            blank = True
            continue
        indent = len(raw) - len(raw.lstrip())
        after_blank, blank = blank, False
        listed = _LIST_LINE.match(s)
        unread = f"{path.name}:{n}: line not read as an item: {s}"
        if skip is not None and indent > skip[0]:
            if skip[1] and (listed or s.startswith("|")):
                warnings.append(unread)
            continue
        skip = None
        child = item is not None and indent > item_indent
        heading = None if child and indent > 3 else _HEADING.match(s)
        if heading:
            level, title = len(heading.group(1)), _low(heading.group(2))
            if waiting_level is not None and level <= waiting_level:
                waiting_level = None
            if "waiting" in title or "owner" in title:
                waiting_level = level
            item = item if child else None  # an indented block line after it still belongs to the item
            if not child:
                _enter(sections, level, title)
            continue
        if re.match(r"^-\s*\[[xX]\]\s*", s):
            skip = (indent, False)
            item = item if child else None
            continue
        if not child and s.startswith("- "):
            item, item_indent, gather = [s[2:].strip()], indent, False
            own = [line for level, _, lines in sections if level > 1 for line in lines]
            items.append((item[0], item, waiting_level is not None, own, _context(sections),
                          _note_retired(f"{path.name}:{n}", sections, s)))
        elif not child and (listed or s.startswith("|")):
            warnings.append(unread)
            item = None
            skip = (indent, True) if listed else None
        elif item is not None and (child or not after_blank):  # continuation, indented or not
            last = _low(item[-1])
            gather = gather or _UNFINISHED.search(last) is not None  # the names follow: keep all of them
            two = _CLAUSE.search(last) and _CLAUSE.search(_low(s))
            if not gather and (listed or after_blank or two):
                item.append(s)
            else:
                item[-1] += " " + (s[listed.end():] if listed else s)
        else:
            item = None
            lines = sections[-1][2]  # a line of the section, for the items below it
            last = _low(lines[-1]) if lines and not after_blank else ""
            if _UNFINISHED.search(last) or last.endswith("autonomy:"):
                lines[-1] += " " + s
            else:
                lines.append(s)
            _note_preamble(f"{path.name}:{n}", sections, s, warnings)

    out = []
    for first, statements, under_waiting, own, context, note in items:
        named = "read_first" if any(map(_names_owner, statements)) else context
        kind = "owner_blocked" if under_waiting else _strictest([named, *map(_block, [*statements, *own])])
        out.append((first, kind, statements, named == "read_first", note))
    return out


def _plain(statement: str) -> str:
    """A statement without its list marker, checkbox, bold and backticks, so that it starts with its id."""
    text = _EMPHASIS.sub("", statement).replace("`", "").strip()
    return re.sub(r"^(?:(?:[-+]|\d+[.)])\s+)?(?:\[ \]\s*)?", "", text)


def parse_jstack(repo_root: Path, warnings: list[str] | None = None) -> dict[str, list[str]]:
    """Sort open_stack.md and todo_stack.md items into KINDS.

    `read_first` is an item that no rule blocks but that names the owner, or whose surroundings do.
    A `C-<n> <id>` checklist line and an open row whose fix item names `<id>` take the block of that todo row.
    Lines that could not be read are appended to `warnings`. A repo with neither stack is an error.
    """
    warnings = [] if warnings is None else warnings
    artifacts = Path(repo_root) / "artifacts"
    open_path = artifacts / "open_stack.md"
    todo_path = artifacts / "todo_stack.md"
    missing = [p for p in (open_path, todo_path) if not p.is_file()]
    if len(missing) == 2:
        raise AutomataError(f"no stack to read: neither {open_path} nor {todo_path} exists")
    warnings.extend(f"{p.name}: not found, counted as empty ({p})" for p in missing)

    out: dict[str, list[str]] = {
        f"{stack}_{kind}": [] for stack in ("open", "todo") for kind in KINDS
    }
    todo = _todo_items(todo_path, warnings) if todo_path.is_file() else []
    blocks: dict[str, str] = {}
    for _, kind, statements, _, _ in todo:  # a retired item still blocks what names it
        if kind == "actionable":
            continue
        for i, statement in enumerate(statements):  # a sub-bullet needs a hyphenated id to count as a task
            m_id = re.match(r"[A-Za-z]+-[\w-]+" if i else r"[A-Za-z0-9_-]+", _plain(statement))
            if m_id:
                blocks[m_id.group()] = _strictest([kind, blocks.get(m_id.group(), kind)])
    for item_text, kind, statements, named, note in todo:
        if kind in ("actionable", "read_first"):
            refs = (re.match(r"C-\d+\s+([A-Za-z]+-[\w-]+)", _plain(s)) for s in statements)
            kind = _strictest([kind, *(blocks.get(ref.group(1), kind) for ref in refs if ref)])
        if not _left_out(kind, named, note, warnings):
            out[f"todo_{kind}"].append(item_text)

    if open_path.is_file():
        sections: list[tuple[int, str, list[str]]] = [(0, "", [])]
        for n, raw in _lines(open_path, warnings):
            line = raw.strip()
            heading = _HEADING.match(line)
            if heading:
                _enter(sections, len(heading.group(1)), _low(heading.group(2)))
                continue
            where = f"{open_path.name}:{n}"
            unread = f"{where}: line not read as a row: {line}"
            if not line.startswith("|"):
                if _LIST_LINE.match(line) or "|" in re.sub(r"`[^`]*`", "", line):
                    warnings.append(unread)
                sections[-1][2].append(line)
                _note_preamble(where, sections, line, warnings)
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if cols[0].lower() == "id" or all(set(c) <= {"-", ":"} for c in cols):
                continue
            item_id = cols[0]
            if not re.match(r"^[A-Z]+-\d+", item_id):
                warnings.append(unread)
                continue
            fix_cell = _EMPHASIS.sub("", cols[-1]).strip("` ") if len(cols) >= 5 else ""
            fix_ids = [fix_cell, *re.findall(r"\w+(?:-\w+)+", fix_cell)]  # the whole cell, or ids inside prose
            kind = "owner_blocked" if re.match(r"owner\s*:", fix_cell.lower()) else _block(line)
            named = "read_first" if _names_owner(line) else _context(sections)
            if kind == "actionable":
                kind = _strictest([named, *(blocks.get(i, kind) for i in fix_ids)])
            if not _left_out(kind, named == "read_first", _note_retired(where, sections, line), warnings):
                out[f"open_{kind}"].append(item_id)

    return out


def _git_info(repo_root: Path, warnings: list[str] | None = None) -> dict[str, Any]:
    """Best-effort read-only git branch/HEAD/dirty/upstream/sibling-_temp_* context (zero network calls)."""
    info: dict[str, Any] = {
        "available": False,
        "branch": None,
        "head_sha": None,
        "dirty": False,
        "upstream": None,
        "ahead": None,
        "behind": None,
        "remote_synced": False,
        "is_main": False,
        "sibling_temp_branches": [],
    }
    if not (repo_root / ".git").exists():
        return info

    def _run(*args: str) -> str | None:
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo_root), *args],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode != 0:
                return None
            return proc.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None

    branch = _run("rev-parse", "--abbrev-ref", "HEAD")
    head = _run("rev-parse", "--short=8", "HEAD")
    if branch is None and head is None:
        return info
    info["available"] = True
    info["branch"] = branch
    info["head_sha"] = head
    info["is_main"] = branch == "main"
    porcelain = _run("status", "--porcelain")
    info["dirty"] = bool(porcelain)
    upstream = _run("rev-parse", "--abbrev-ref", "@{u}")
    info["upstream"] = upstream
    ahead: int | None = None
    behind: int | None = None
    if upstream:
        counts_raw = _run("rev-list", "--left-right", "--count", f"{upstream}...HEAD")
        if counts_raw:
            parts = counts_raw.split()
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                behind = int(parts[0])
                ahead = int(parts[1])
    info["ahead"] = ahead
    info["behind"] = behind
    info["remote_synced"] = (not info["dirty"]) and (upstream is not None) and (ahead == 0)
    if warnings is not None:
        if info["dirty"]:
            warnings.append("git working tree is dirty; commit before calling checkpoint sealed")
        if upstream is None:
            warnings.append("git branch has no upstream tracking ref; remote push status unknown")
        elif ahead is not None and ahead > 0:
            warnings.append(f"git branch is ahead of {upstream} by {ahead} commit(s); push before sealing")
    refs_out = _run("for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes/origin")
    if refs_out:
        siblings: set[str] = set()
        for raw_ref in refs_out.splitlines():
            ref = raw_ref.strip()
            if "_temp_" not in ref:
                continue
            short = ref[len("origin/"):] if ref.startswith("origin/") else ref
            if branch and short == branch:
                continue
            siblings.add(ref)
        info["sibling_temp_branches"] = sorted(siblings)
    return info


def _parse_goals(goal_text: str) -> list[dict[str, Any]]:
    """Parse G-* entries from markdown tables or bullet lines, skipping fenced blocks and marking authorization."""
    goals: list[dict[str, Any]] = []
    fence_char = ""
    fence_len = 0
    sections: list[tuple[int, str, list[str]]] = []

    for raw_line in goal_text.splitlines():
        fm = _FENCE.match(raw_line)
        if fm:
            marker = fm.group(1) or fm.group(2)
            if not fence_char:
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                fence_char = ""
                fence_len = 0
            continue
        if fence_char:
            continue

        hm = _HEADING.match(raw_line.lstrip())
        if hm:
            level = len(hm.group(1))
            title = hm.group(2).strip()
            if level >= 2:
                while sections and sections[-1][0] >= level:
                    sections.pop()
                sections.append((level, title, []))
            else:
                sections.clear()
            continue

        m = _GOAL_LINE_RE.match(raw_line)
        if not m:
            if sections and raw_line.strip() and not raw_line.lstrip().startswith("|"):
                sections[-1][2].append(raw_line.strip())
            continue

        gid = m.group(1).strip()
        rest = m.group(2).strip()
        closing_check = ""
        extra_cols = ""
        if raw_line.lstrip().startswith("|"):
            cells = [c.strip() for c in rest.rstrip("|").split("|")]
            summary = cells[0] if cells else ""
            if len(cells) >= 2:
                closing_check = cells[1]
            if len(cells) >= 3:
                extra_cols = " ".join(cells[2:])
        else:
            summary = rest

        sec_text = " ".join(
            f"{title} {' '.join(meta)}" for _, title, meta in sections
        )
        check_text = " ".join(part for part in (sec_text, gid, summary, extra_cols) if part)
        proposed = bool(_GOAL_PROPOSED_RE.search(check_text))
        authorized = not bool(_GOAL_UNAUTHORIZED_RE.search(check_text))
        goals.append({
            "id": gid,
            "summary": summary,
            "closing_check": closing_check,
            "proposed": proposed,
            "authorized": authorized,
        })
    return goals


def _parse_checklist(artifacts: Path) -> dict[str, Any] | None:
    """Count checked and unchecked checkbox items in checklist-score.md or checklist.md."""
    for name in ("checklist-score.md", "checklist.md"):
        cand = artifacts / name
        if cand.is_file():
            text = cand.read_text(encoding="utf-8", errors="replace")
            marks = _CHECKBOX_RE.findall(text)
            checked = sum(1 for m in marks if m.strip().lower() == "x")
            unchecked = len(marks) - checked
            return {"path": f"artifacts/{name}", "checked": checked, "unchecked": unchecked}
    return None


def parse_repo_context(repo_root: Path, warnings: list[str] | None = None) -> dict[str, Any]:
    """Read posture, localized_freeze, stamp SHA, all goals, checklist, and git state."""
    warnings = [] if warnings is None else warnings
    artifacts = Path(repo_root) / "artifacts"
    posture = "active"
    localized_freeze = False
    state_stamp_sha: str | None = None
    state_path = artifacts / "state.md"
    if state_path.is_file():
        state_text = state_path.read_text(encoding="utf-8", errors="replace")
        m = _POSTURE_RE.search(state_text)
        if m:
            val = m.group(1).strip().lower()
            if val in VALID_POSTURES:
                posture = val
            else:
                warnings.append(f"state.md: unrecognized posture {val!r}; defaulting to 'active'")
        fm = _LOCALIZED_FREEZE_RE.search(state_text)
        if fm:
            localized_freeze = fm.group(1).strip().lower() == "true"
        sm = _STAMP_SHA_RE.search(state_text)
        if sm:
            state_stamp_sha = sm.group(1).strip().lower()
    grand_goal = "Inspect artifacts/goal_stack.md"
    goals: list[dict[str, Any]] = []
    goal_path = artifacts / "goal_stack.md"
    if goal_path.is_file():
        goals = _parse_goals(goal_path.read_text(encoding="utf-8", errors="replace"))
        if goals:
            auth_goals = [g for g in goals if g.get("authorized", not g.get("proposed", False))]
            if auth_goals:
                g0 = auth_goals[0]
                grand_goal = f"{g0['id']}: {g0['summary']}"
            else:
                g0 = goals[0]
                grand_goal = f"{g0['id']}: {g0['summary']} [unauthorized/proposed]"
    checklist = _parse_checklist(artifacts)
    git_info = _git_info(Path(repo_root), warnings)
    head_sha = git_info.get("head_sha")
    if state_stamp_sha and isinstance(head_sha, str):
        prefix = min(len(state_stamp_sha), len(head_sha))
        if prefix >= 7 and state_stamp_sha[:prefix] != head_sha.lower()[:prefix]:
            warnings.append(
                f"state.md stamp SHA ({state_stamp_sha[:8]}) diverges from git HEAD ({head_sha[:8]})"
            )
    return {
        "posture": posture,
        "localized_freeze": localized_freeze,
        "state_stamp_sha": state_stamp_sha,
        "grand_goal": grand_goal,
        "goals": goals,
        "checklist": checklist,
        "git": git_info,
    }


def vote_options(
    options: list[Option],
    ballots: list[Ballot],
    *,
    accept_floor: float = DEFAULT_DECISION_FLOOR,
    require_full_coverage: bool = True,
    baseline_id: str | None = None,
    min_margin: float = 0.0,
    require_verified: bool = False,
    min_families: int = 0,
    complexity_weight: float = 0.0,
    min_voter_floor: float | None = None,
) -> dict[str, Any]:
    """Aggregate 100-point scored ballots with noncompensatory hard vetoes.

    Tie-break (strict total order for non-vetoed options):
      1. Higher net score (mean_score - complexity_weight * estimated_cost)
      2. Higher minimum voter score
      3. Reversible before irreversible
      4. Lower estimated cost
      5. Lexicographic option_id (ascending)
    """
    if not options:
        raise AutomataError("No options provided for voting")
    if not ballots:
        raise AutomataError("No ballots provided for voting")
    if isinstance(accept_floor, bool) or not math.isfinite(float(accept_floor)) or not (0.0 <= float(accept_floor) <= 100.0):
        raise AutomataError(f"accept_floor must be finite in [0, 100]: {accept_floor!r}")
    if isinstance(min_margin, bool) or not math.isfinite(float(min_margin)) or float(min_margin) < 0.0:
        raise AutomataError(f"min_margin must be finite and >= 0: {min_margin!r}")
    if isinstance(min_families, bool) or not isinstance(min_families, int) or min_families < 0:
        raise AutomataError(f"min_families must be an integer >= 0: {min_families!r}")
    if isinstance(complexity_weight, bool) or not isinstance(complexity_weight, (int, float)) or not math.isfinite(float(complexity_weight)) or float(complexity_weight) < 0.0:
        raise AutomataError(f"complexity_weight must be finite and >= 0: {complexity_weight!r}")
    if min_voter_floor is not None and (
        isinstance(min_voter_floor, bool)
        or not isinstance(min_voter_floor, (int, float))
        or not math.isfinite(float(min_voter_floor))
        or not (0.0 <= float(min_voter_floor) <= 100.0)
    ):
        raise AutomataError(f"min_voter_floor must be finite in [0, 100]: {min_voter_floor!r}")
    accept_floor = float(accept_floor)
    min_margin = float(min_margin)
    complexity_weight = float(complexity_weight)
    robust_floor = float(min_voter_floor) if min_voter_floor is not None else None
    if min_margin > 0.0 and baseline_id is None:
        raise AutomataError("min_margin > 0 requires baseline_id")

    opt_map = {o.option_id: o for o in options}
    if len(opt_map) != len(options):
        raise AutomataError("Duplicate option_id in options list")
    if baseline_id is not None and baseline_id not in opt_map:
        raise AutomataError(f"baseline_id {baseline_id!r} not found in options")

    seen_pairs: set[tuple[str, str]] = set()
    by_option: dict[str, list[Ballot]] = {o.option_id: [] for o in options}
    voters: set[str] = set()
    voter_family: dict[str, str | None] = {}
    families: set[str] = set()
    for b in ballots:
        if b.option_id not in opt_map:
            raise AutomataError(f"Ballot references unknown option_id {b.option_id!r}")
        vkey = b.voter.casefold()
        key = (vkey, b.option_id)
        if key in seen_pairs:
            raise AutomataError(f"Duplicate ballot for voter={b.voter!r}, option={b.option_id!r}")
        seen_pairs.add(key)
        fam = b.model_family.casefold() if b.model_family else None
        if vkey in voter_family and voter_family[vkey] != fam:
            raise AutomataError(
                f"Conflicting model_family for voter={b.voter!r}: {voter_family[vkey]!r} vs {fam!r}"
            )
        voter_family[vkey] = fam
        by_option[b.option_id].append(b)
        voters.add(vkey)
        if fam:
            families.add(fam)

    n_families = len(families)
    if min_families >= 1 and n_families < min_families:
        raise AutomataError(
            f"Cross-family independence requires >= {min_families} distinct model_family values; got {n_families} ({sorted(families)})"
        )

    if require_full_coverage:
        for oid, blist in by_option.items():
            got = {b.voter.casefold() for b in blist}
            if got != voters:
                missing = sorted(voters - got)
                raise AutomataError(f"Incomplete ballot coverage for option {oid!r}; missing voters={missing}")

    standings: list[dict[str, Any]] = []
    keyed_rows: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    for o in options:
        blist = by_option[o.option_id]
        if not blist:
            raise AutomataError(f"Option {o.option_id!r} received zero ballots")
        scores = [b.score for b in blist]
        vetoes = [
            {"voter": b.voter, "reason": b.veto_reason}
            for b in blist
            if b.veto
        ]
        if o.owner_reserved:
            vetoes.append({"voter": "system", "reason": "OWNER_RESERVED_OPTION"})
        if require_verified and o.option_id != baseline_id and (
            o.evidence_status != "verified" or not o.falsifier
        ):
            vetoes.append({"voter": "system", "reason": "UNVERIFIED_OPTION"})
        mean_score = statistics.fmean(scores)
        min_score = min(scores)
        median_score = statistics.median(scores)
        net_score = mean_score - complexity_weight * o.estimated_cost
        if robust_floor is not None and o.option_id != baseline_id and min_score < robust_floor:
            vetoes.append({"voter": "system", "reason": f"BELOW_ROBUST_FLOOR({min_score:g}<{robust_floor:g})"})
        disqualified = bool(vetoes)
        row = {
            "option_id": o.option_id,
            "title": o.title,
            "lens": o.lens,
            "reversible": o.reversible,
            "owner_reserved": o.owner_reserved,
            "estimated_cost": o.estimated_cost,
            "falsifier": o.falsifier,
            "evidence_status": o.evidence_status,
            "n_voters": len(blist),
            "mean_score": round(mean_score, 4),
            "net_score": round(net_score, 4),
            "median_score": round(median_score, 4),
            "min_score": round(min_score, 4),
            "vetoed": disqualified,
            "vetoes": vetoes,
            "meets_floor": (not disqualified) and (net_score >= accept_floor),
        }
        tie_key = (
            1 if disqualified else 0,
            -net_score,
            -min_score,
            0 if o.reversible else 1,
            o.estimated_cost,
            o.option_id,
        )
        keyed_rows.append((tie_key, row))

    keyed_rows.sort(key=lambda pair: pair[0])
    standings = [row for _, row in keyed_rows]
    eligible = [(tk, row) for tk, row in keyed_rows if not row["vetoed"]]

    raw_nets = {row["option_id"]: -tk[1] for tk, row in keyed_rows}
    baseline_net = raw_nets[baseline_id] if baseline_id is not None else None

    winner = None
    outcome = "NO_ELIGIBLE_OPTION"
    margin_vs_baseline = None
    if eligible:
        _, top = eligible[0]
        raw_margin = (raw_nets[top["option_id"]] - baseline_net) if baseline_net is not None else None
        if raw_margin is not None:
            margin_vs_baseline = round(raw_margin, 4)
        if not top["meets_floor"]:
            outcome = "BELOW_FLOOR"
        elif baseline_net is not None and min_margin > 0.0 and top["option_id"] != baseline_id and raw_margin < min_margin - 1e-9:
            outcome = "BELOW_MARGIN"
        else:
            winner = top["option_id"]
            outcome = "SELECTED"

    return {
        "outcome": outcome,
        "winner": winner,
        "accept_floor": accept_floor,
        "baseline_id": baseline_id,
        "min_margin": min_margin,
        "require_verified": require_verified,
        "min_families": min_families,
        "complexity_weight": complexity_weight,
        "min_voter_floor": robust_floor,
        "margin_vs_baseline": margin_vs_baseline,
        "n_options": len(options),
        "n_voters": len(voters),
        "n_families": n_families,
        "families": sorted(families),
        "single_family_warning": (len(voters) > 1 and n_families < 2),
        "standings": standings,
    }


def _stopped(st: AutomataState, why: str, *, goals_complete: bool | None = None) -> tuple[str, str]:
    """The canonical terminal state when no work is left to do here."""
    if st.open_read_first or st.todo_read_first:
        return "ALL_REMAINING_OWNER_BLOCKED", f"{why}; items that name the owner remain to be read"
    if st.open_owner_blocked or st.todo_owner_blocked:
        return "ALL_REMAINING_OWNER_BLOCKED", f"{why}; owner-blocked items remain"
    if st.open_waiting or st.todo_waiting:
        return "WAITING", f"{why}; only items waiting on others remain"
    if goals_complete is False:
        return "NO_POSITIVE_VALUE_ACTION", f"{why}; goals remain incomplete"
    return "COMPLETE", f"{why}; no item remains"


def next_transition(
    st: AutomataState,
    *,
    vote_result: dict[str, Any] | None = None,
    checkpoint_sha: str | None = None,
    creative_proposals_admitted: list[dict[str, Any]] | None = None,
    direct_execution: bool = False,
    verify_outcome: str | None = None,
    goals_complete: bool | None = None,
    vote_owner_reserved: bool | None = None,
) -> tuple[str, str]:
    """Compute the deterministic next state and human-readable reason."""
    if st.budget_remaining is not None and st.budget_remaining <= 0.0:
        return "RESOURCES_EXHAUSTED", "Remaining budget <= 0"

    if st.posture == "frozen":
        return "ALL_REMAINING_OWNER_BLOCKED", "Repository posture is frozen; owner ruling required before edits"

    n_read = len(st.open_read_first) + len(st.todo_read_first)
    has_actionable = bool(st.open_actionable or st.todo_actionable or n_read)

    if st.state == "SYNC_STACKS":
        n_wait = len(st.open_waiting) + len(st.todo_waiting)
        note = f"; {n_wait} waiting on others, check that each block still holds" if n_wait else ""
        if has_actionable:
            if direct_execution:
                return (
                    "EXECUTE_VERIFY",
                    f"Direct NO_FORMATION fast path for routine reversible item; skipping vote ceremony{note}",
                )
            return "PREE_GDSS_LOOP", f"{len(st.open_actionable)} open and {len(st.todo_actionable)} todo actionable, {n_read} to read first{note}"
        return "CHECKPOINT_SEAL", f"Zero actionable open/todo items; sealing checkpoint before creative inspection{note}"

    if st.state == "PREE_GDSS_LOOP":
        return "VOTE_DECISION", "Options proposed, attacked, and defended; moving to 100-point vote"

    if st.state == "VOTE_DECISION":
        if vote_result is None:
            raise AutomataError("VOTE_DECISION transition requires vote_result")
        if vote_result.get("outcome") == "SELECTED" and vote_result.get("winner"):
            return "EXECUTE_VERIFY", f"Selected option {vote_result['winner']}"
        reasons = {"BELOW_FLOOR": "Top option below acceptance floor",
                   "BELOW_MARGIN": "Top option below required baseline margin",
                   "NO_ELIGIBLE_OPTION": "No eligible non-vetoed option remained"}
        reason = reasons.get(vote_result.get("outcome"))
        if reason is None:
            raise AutomataError(f"VOTE_DECISION got an unusable vote_result: {vote_result!r}")
        actionable = st.open_actionable + st.todo_actionable + st.open_read_first + st.todo_read_first
        if len(actionable) > 1:
            return "SYNC_STACKS", f"{reason}; leave the voted item open and take the next one"
        if vote_owner_reserved is False:
            if actionable:
                return "PREE_GDSS_LOOP", f"{reason}; reformulating via local GDSS"
            return "NO_POSITIVE_VALUE_ACTION", f"{reason}; NO_POSITIVE_VALUE_ACTION"
        return "ALL_REMAINING_OWNER_BLOCKED", reason

    if st.state == "EXECUTE_VERIFY":
        if verify_outcome == "fail":
            return "PREE_GDSS_LOOP", "Verification failed; entering local GDSS diagnosis and repair"
        return "SYNC_STACKS", "Executed and verified winning option; re-syncing stacks"

    if st.state == "CHECKPOINT_SEAL":
        if not checkpoint_sha:
            raise AutomataError("CHECKPOINT_SEAL transition requires verified checkpoint_sha")
        if st.posture == "maintenance_only" or st.localized_freeze:
            return _stopped(st, "Posture/freeze restricts run to localized repairs; skipping creative expansion", goals_complete=goals_complete)
        if st.creative_cycles >= st.max_creative_cycles:
            return _stopped(st, f"Max creative cycles ({st.max_creative_cycles}) reached", goals_complete=goals_complete)
        return "CREATIVE_INSPECT", f"Checkpoint {checkpoint_sha[:8]} sealed; launching creative whole-project inspection"

    if st.state == "CREATIVE_INSPECT":
        admitted = creative_proposals_admitted or []
        if admitted:
            return "SYNC_STACKS", f"Caller admitted {len(admitted)} creative proposal(s); re-syncing stacks"
        return _stopped(st, "No creative proposal met floor", goals_complete=goals_complete)

    canonical = LEGACY_STATE_ALIASES.get(st.state, st.state)
    return canonical, f"Terminal state {canonical}"


def _compute_record_hash(record: dict[str, Any]) -> str:
    payload = {k: v for k, v in record.items() if k != "block_hash"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def append_ledger(ledger_path: Path, event: dict[str, Any], *, chain: bool = True) -> dict[str, Any]:
    """Append a strict-JSON JSONL record with UTC timestamp, optional SHA-256 chain link, and fsync."""
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **event}
    with ledger_path.open("ab+", buffering=0) as f:  # one unbuffered write under a lock keeps parallel records whole
        if fcntl is not None:
            fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        raw = f.read()
        nonempty = [ln for ln in raw.split(b"\n") if ln.strip()]
        if chain:
            seq = len(nonempty)
            if not nonempty:
                prev_hash = GENESIS_HASH
            else:
                last_bytes = nonempty[-1]
                try:
                    last_obj = json.loads(last_bytes.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    prev_hash = hashlib.sha256(last_bytes).hexdigest()
                else:
                    if isinstance(last_obj, dict) and isinstance(last_obj.get("block_hash"), str) and _HEX64_RE.fullmatch(last_obj["block_hash"]):
                        prev_hash = last_obj["block_hash"]
                        if isinstance(last_obj.get("seq"), int) and not isinstance(last_obj.get("seq"), bool):
                            seq = last_obj["seq"] + 1
                    else:
                        prev_hash = hashlib.sha256(last_bytes).hexdigest()
            record["seq"] = seq
            record["prev_hash"] = prev_hash
            record["block_hash"] = _compute_record_hash(record)
        data = (json.dumps(record, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
        if raw and not raw.endswith(b"\n"):  # the last record was cut off
            data = b"\n" + data
        f.seek(0, os.SEEK_END)
        if f.write(data) != len(data):
            raise OSError(f"record not written in full: {ledger_path}")
        os.fsync(f.fileno())
    return record


def verify_ledger_chain(ledger_path: Path) -> dict[str, Any]:
    """Verify hash-chain integrity of a JSONL ledger, tolerating a legacy unchained prefix via SHA-256 bridge."""
    if not ledger_path.is_file():
        return {
            "ok": False,
            "total_records": 0,
            "chained_records": 0,
            "legacy_records": 0,
            "head_hash": None,
            "errors": [f"file not found: {ledger_path}"],
        }
    raw_lines = [ln for ln in ledger_path.read_bytes().split(b"\n") if ln.strip()]
    errors: list[str] = []
    chained = 0
    legacy = 0
    expected_prev: str | None = GENESIS_HASH
    head_hash: str | None = None
    in_chain = False
    for idx, raw_line in enumerate(raw_lines, start=1):
        try:
            obj = json.loads(raw_line.decode("utf-8"))
            if not isinstance(obj, dict):
                raise ValueError("record is not a JSON object")
        except (UnicodeDecodeError, ValueError) as exc:
            if in_chain:
                errors.append(f"record {idx}: invalid JSON inside chained region: {exc}")
            else:
                legacy += 1
                expected_prev = hashlib.sha256(raw_line).hexdigest()
            continue
        bhash = obj.get("block_hash")
        phash = obj.get("prev_hash")
        if bhash is None and phash is None:
            if in_chain:
                errors.append(f"record {idx}: unchained record found after chain began")
            else:
                legacy += 1
                expected_prev = hashlib.sha256(raw_line).hexdigest()
            continue
        in_chain = True
        chained += 1
        if phash != expected_prev:
            errors.append(f"record {idx}: prev_hash mismatch (expected {expected_prev!r}, got {phash!r})")
        if not isinstance(bhash, str) or not _HEX64_RE.fullmatch(bhash):
            errors.append(f"record {idx}: invalid or missing block_hash")
            head_hash = None
            expected_prev = None
            continue
        recomputed = _compute_record_hash(obj)
        if bhash != recomputed:
            errors.append(f"record {idx}: block_hash mismatch (expected {recomputed}, got {bhash})")
        expected_prev = bhash
        head_hash = bhash
    return {
        "ok": not errors,
        "total_records": len(raw_lines),
        "chained_records": chained,
        "legacy_records": legacy,
        "head_hash": head_hash,
        "errors": errors,
    }


def summarize_lessons(ledger_path: Path) -> dict[str, Any]:
    """Group logged generalized lessons by target_layer and mechanism; flag recurring prose-layer lessons."""
    if not ledger_path.is_file():
        return {"total_lessons": 0, "malformed_lines": 0, "by_layer": {}, "promotion_candidates": []}
    by_layer: dict[str, int] = {}
    by_mechanism: dict[str, dict[str, Any]] = {}
    total = 0
    malformed = 0
    for raw_line in ledger_path.read_text(encoding="utf-8", errors="replace").split("\n"):
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError:
            malformed += 1
            continue
        if not isinstance(obj, dict):
            malformed += 1
            continue
        if obj.get("event") != "lesson":
            continue
        total += 1
        layer = str(obj.get("target_layer") or "none").strip().lower()
        mech = str(obj.get("mechanism") or "").strip()
        by_layer[layer] = by_layer.get(layer, 0) + 1
        if mech:
            key = mech.casefold()
            entry = by_mechanism.setdefault(
                key, {"mechanism": mech, "count": 0, "layers": set(), "case_refs": []}
            )
            entry["count"] += 1
            entry["layers"].add(layer)
            ref = str(obj.get("case_ref") or "").strip()
            if ref:
                entry["case_refs"].append(ref)
    candidates = []
    for entry in sorted(by_mechanism.values(), key=lambda e: (-e["count"], e["mechanism"].casefold())):
        layers = sorted(entry["layers"])
        if entry["count"] >= 2 and any(l in ("skill", "formation", "rule") for l in layers) and not any(
            l in ("validator", "test") for l in layers
        ):
            candidates.append(
                {
                    "mechanism": entry["mechanism"],
                    "count": entry["count"],
                    "current_layers": layers,
                    "recommended_target": "validator/test",
                    "case_refs": entry["case_refs"],
                }
            )
    return {
        "total_lessons": total,
        "malformed_lines": malformed,
        "by_layer": dict(sorted(by_layer.items())),
        "promotion_candidates": candidates,
    }


def _check_public_firewall(record: dict[str, Any]) -> None:
    """Reject any public WorkScroll record containing local paths, private repos, or grant IDs."""
    for text in _ws._iter_strings(record):
        for pat in _PUBLIC_FIREWALL_PATTERNS:
            if pat.search(text):
                raise AutomataError(
                    f"Public export blocked by privacy firewall for {record.get('event_id')!r}: {text!r}"
                )


def _load_sealed_paths(repo_root: Path) -> set[str]:
    """Collect sealed relative POSIX paths from B5/V2 seal manifests under repo_root."""
    sealed: set[str] = set()
    for rel in SEAL_MANIFEST_RELS:
        manifest_path = repo_root / rel
        if not manifest_path.is_file():
            continue
        sealed.add(rel)
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise AutomataError(f"Unreadable seal manifest {rel}: {exc}") from exc
        if not isinstance(data, dict):
            raise AutomataError(f"Seal manifest {rel} must be a JSON object")
        for key in ("frozen_files", "files"):
            mapping = data.get(key)
            if isinstance(mapping, dict):
                for entry in mapping:
                    if isinstance(entry, str) and entry.strip():
                        sealed.add(Path(entry.strip()).as_posix().removeprefix("./"))
    return sealed


def _normalize_target_path(repo_root: Path, raw_path: str) -> str:
    """Validate target_path stays inside repo_root and return its relative POSIX path."""
    cleaned = raw_path.strip().replace("\\", "/")
    if not cleaned:
        raise AutomataError("target_path must be non-empty")
    p = Path(cleaned)
    if p.is_absolute():
        raise AutomataError(f"target_path must be relative to repo root: {raw_path!r}")
    root_resolved = repo_root.resolve()
    resolved = (root_resolved / p).resolve()
    try:
        rel = resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise AutomataError(f"target_path escapes repo root: {raw_path!r}") from exc
    return rel.as_posix()


def _load_ledger_records(ledger_path: Path) -> list[dict[str, Any]]:
    """Load JSONL dict records from an existing ledger, failing closed on corruption or broken chain."""
    if not ledger_path.is_file():
        return []
    chain = verify_ledger_chain(ledger_path)
    if not chain["ok"]:
        raise AutomataError(f"Ledger failed hash-chain verification: {chain.get('errors')}")
    out: list[dict[str, Any]] = []
    for idx, raw_line in enumerate(ledger_path.read_text(encoding="utf-8").split("\n"), start=1):
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise AutomataError(f"Corrupt JSON at ledger line {idx}: {exc}") from exc
        if not isinstance(obj, dict):
            raise AutomataError(f"Non-object JSON at ledger line {idx}")
        out.append(obj)
    return out


def _read_budget_ledger(ledger_path: Path) -> dict[str, Any]:
    """Read-only parser for ExpenditureGuard JSONL ledgers (fail-closed)."""
    if not ledger_path.is_file():
        raise AutomataError(f"Budget ledger not found: {ledger_path}")
    text = ledger_path.read_text(encoding="utf-8")
    if not text.strip():
        raise AutomataError(f"Budget ledger is empty: {ledger_path}")
    lines = text.splitlines()
    authorized_cap: float | None = None
    credit_cap: float | None = None
    overage_cap: float | None = None
    unit: str | None = None
    in_flight: dict[str, dict[str, float]] = {}
    settled: set[str] = set()
    committed_billed = 0.0
    credits_billed = 0.0
    overage_billed = 0.0

    def _num(val: Any, name: str, *, allow_zero: bool) -> float:
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise AutomataError(f"Budget ledger invalid {name}: {val!r}")
        fval = float(val)
        if not math.isfinite(fval) or (fval < 0.0 if allow_zero else fval <= 0.0):
            raise AutomataError(f"Budget ledger out-of-range {name}: {val!r}")
        return fval

    for idx, line in enumerate(lines, start=1):
        if not line.strip():
            raise AutomataError(f"Budget ledger blank line at {idx}")
        try:
            ev = json.loads(line)
        except json.JSONDecodeError as exc:
            raise AutomataError(f"Budget ledger corrupt JSON at line {idx}: {exc}") from exc
        if not isinstance(ev, dict):
            raise AutomataError(f"Budget ledger non-object at line {idx}")
        ev_type = ev.get("type")
        if ev_type not in _EXP_VALID_TYPES:
            raise AutomataError(f"Budget ledger unknown event {ev_type!r} at line {idx}")
        if ev_type == "init":
            if idx != 1 or authorized_cap is not None:
                raise AutomataError(f"Budget ledger misplaced init at line {idx}")
            authorized_cap = _num(ev.get("authorized_cap"), "authorized_cap", allow_zero=False)
            if ev.get("credit_cap") is not None:
                credit_cap = _num(ev.get("credit_cap"), "credit_cap", allow_zero=False)
            if ev.get("monetary_overage_cap_usd") is not None:
                overage_cap = _num(ev.get("monetary_overage_cap_usd"), "monetary_overage_cap_usd", allow_zero=True)
            unit = ev.get("unit")
            if not isinstance(unit, str) or not unit.strip():
                raise AutomataError(f"Budget ledger invalid unit at line {idx}")
        elif ev_type == "reserve":
            rid = ev.get("reservation_id")
            if not isinstance(rid, str) or not rid or rid in in_flight or rid in settled:
                raise AutomataError(f"Budget ledger invalid reservation_id {rid!r} at line {idx}")
            in_flight[rid] = {
                "units": _num(ev.get("reserved_units"), "reserved_units", allow_zero=False),
                "credits": _num(ev.get("reserved_credits", 0.0), "reserved_credits", allow_zero=True),
                "overage": _num(ev.get("reserved_overage_usd", 0.0), "reserved_overage_usd", allow_zero=True),
            }
        elif ev_type in ("settle", "reconcile"):
            rid = ev.get("reservation_id")
            if not isinstance(rid, str) or rid not in in_flight:
                raise AutomataError(f"Budget ledger settle for unknown reservation_id {rid!r} at line {idx}")
            in_flight.pop(rid)
            settled.add(rid)
            committed_billed += _num(ev.get("billed_units"), "billed_units", allow_zero=True)
            credits_billed += _num(ev.get("billed_credits", 0.0), "billed_credits", allow_zero=True)
            overage_billed += _num(ev.get("billed_overage_usd", 0.0), "billed_overage_usd", allow_zero=True)

    if authorized_cap is None:
        raise AutomataError("Budget ledger missing init header")
    in_flight_units = sum(v["units"] for v in in_flight.values())
    in_flight_credits = sum(v["credits"] for v in in_flight.values())
    in_flight_overage = sum(v["overage"] for v in in_flight.values())
    remaining = authorized_cap - committed_billed - in_flight_units
    credit_exhausted = credit_cap is not None and (credits_billed + in_flight_credits) >= (credit_cap - _EXP_EPS)
    overage_exhausted = overage_cap is not None and (overage_billed + in_flight_overage) > (overage_cap + _EXP_EPS)
    cap_exceeded = (
        (committed_billed + in_flight_units) > (authorized_cap + _EXP_EPS)
        or (credit_cap is not None and (credits_billed + in_flight_credits) > (credit_cap + _EXP_EPS))
        or (overage_cap is not None and (overage_billed + in_flight_overage) > (overage_cap + _EXP_EPS))
    )
    return {
        "authorized_cap": authorized_cap,
        "credit_cap": credit_cap,
        "monetary_overage_cap_usd": overage_cap,
        "unit": unit,
        "committed_billed": committed_billed,
        "in_flight_reserved": in_flight_units,
        "remaining_available": remaining,
        "credit_exhausted": credit_exhausted,
        "overage_exhausted": overage_exhausted,
        "cap_exceeded": cap_exceeded,
    }


def _load_horizon_dag(dag_path: Path, budget_remaining: float | None) -> dict[str, Any]:
    """Query sibling adaptive_horizon.py on a JSON list of HorizonTask dicts."""
    import adaptive_horizon as _ah  # noqa: PLC0415

    raw = json.loads(dag_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise AutomataError(f"Horizon DAG must be a JSON list: {dag_path}")
    tasks = []
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            raise AutomataError(f"Horizon DAG item {idx} must be a JSON object")
        for req in ("task_id", "title"):
            if not isinstance(item.get(req), str) or not item[req].strip():
                raise AutomataError(f"Horizon DAG item {idx} missing non-empty string {req!r}")
        deps = item.get("dependencies", [])
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            raise AutomataError(f"Horizon DAG item {idx} dependencies must be a list of strings")
        for bkey in ("authorized", "owner_blocked", "requires_gate", "gate_passed"):
            if bkey in item and not isinstance(item[bkey], bool):
                raise AutomataError(f"Horizon DAG item {idx} {bkey!r} must be a boolean")
        prio = item.get("priority", 0)
        if isinstance(prio, bool) or not isinstance(prio, int):
            raise AutomataError(f"Horizon DAG item {idx} priority must be an integer")
        cost = item.get("estimated_cost", 0.0)
        if isinstance(cost, bool) or not isinstance(cost, (int, float)):
            raise AutomataError(f"Horizon DAG item {idx} estimated_cost must be numeric")
        tasks.append(
            _ah.HorizonTask(
                task_id=item["task_id"],
                title=item["title"],
                dependencies=tuple(deps),
                authorized=item.get("authorized", True),
                owner_blocked=item.get("owner_blocked", False),
                requires_gate=item.get("requires_gate", True),
                gate_passed=item.get("gate_passed", False),
                status=str(item.get("status", "pending")),
                priority=prio,
                estimated_cost=float(cost),
            )
        )
    state, nxt = _ah.next_ready_task(tasks, budget_remaining=budget_remaining)
    reachable = _ah.reachable_horizon(tasks, budget_remaining=budget_remaining)
    return {
        "state": state,
        "next_task_id": nxt.task_id if nxt is not None else None,
        "reachable_task_ids": [t.task_id for t in reachable],
    }


def _verify_review_record_file(
    review_path: Path,
    *,
    review_root: Path | None = None,
    proposers: Iterable[str] = (),
    expected_work: str = "",
) -> dict[str, Any]:
    """Validate a review_record.json via sibling tools/review_record.py (closed + non-writer)."""
    import review_record as _rr  # noqa: PLC0415

    rec = json.loads(review_path.read_text(encoding="utf-8"))
    if not isinstance(rec, dict):
        raise AutomataError("Review record must be a JSON object")
    probs = _rr.problems(rec, review_root)
    if probs:
        raise AutomataError(f"Review record invalid: {'; '.join(probs)}")
    rep = _rr.summary(rec)
    if not rep.get("closed"):
        raise AutomataError("Review record is not closed (open or unrepaired attacks remain)")
    if expected_work.strip() and str(rec.get("work") or "").strip() != expected_work.strip():
        raise AutomataError(
            f"Review record work {rec.get('work')!r} does not match proposal_id {expected_work!r}"
        )
    prop_norms = {p.strip().casefold() for p in proposers if isinstance(p, str) and p.strip()}
    if not prop_norms:
        raise AutomataError("Non-writer verification requires a non-empty proposer identifier")
    for group_name in ("reviews", "blind"):
        for rev in rec.get(group_name) or ():
            who = str(rev.get("by") or "").strip().casefold()
            if who in prop_norms:
                raise AutomataError(f"Non-writer violation: proposer {rev.get('by')!r} authored a {group_name} entry")
    for atk in rec.get("attacks") or ():
        if str(atk.get("by") or "").strip().casefold() in prop_norms:
            raise AutomataError(f"Non-writer violation: proposer {atk.get('by')!r} authored attack {atk.get('id')!r}")
        ruling = atk.get("ruling") or {}
        if ruling and str(ruling.get("by") or "").strip().casefold() in prop_norms:
            raise AutomataError(f"Non-writer violation: proposer {ruling.get('by')!r} ruled on attack {atk.get('id')!r}")
        recheck = ((atk.get("repair") or {}).get("recheck") or {})
        if recheck and str(recheck.get("by") or "").strip().casefold() in prop_norms:
            raise AutomataError(f"Non-writer violation: proposer {recheck.get('by')!r} re-checked attack {atk.get('id')!r}")
    return rep


def evaluate_retire_check(ledger_path: Path) -> dict[str, Any]:
    """Check APPLIED proposals for low catch rate over window_blocks passing blocks."""
    records = _load_ledger_records(ledger_path)
    proposals: dict[str, dict[str, Any]] = {}
    for idx, obj in enumerate(records):
        ev = obj.get("event")
        pid = str(obj.get("proposal_id") or "").strip()
        if ev == "proposal" and pid:
            proposals[pid] = {
                "proposal_id": pid,
                "state": "PROPOSED",
                "target_layer": obj.get("target_layer"),
                "authority_class": obj.get("authority_class"),
                "window_blocks": int(obj.get("window_blocks", 3)),
                "min_catches": int(obj.get("min_catches", 1)),
                "applied_index": None,
                "blocks_elapsed": 0,
                "catches": 0,
            }
        elif ev == "proposal_verify" and pid in proposals:
            st = str(obj.get("state") or "").strip()
            if not st:
                continue
            proposals[pid]["state"] = st
            if st == "APPLIED" and proposals[pid]["applied_index"] is None:
                proposals[pid]["applied_index"] = idx
                proposals[pid]["blocks_elapsed"] = 0
                proposals[pid]["catches"] = 0
        elif ev in ("checkpoint", "transition") and str(obj.get("outcome") or "").lower() == "pass":
            for entry in proposals.values():
                if entry["state"] == "APPLIED" and entry["applied_index"] is not None and idx > entry["applied_index"]:
                    entry["blocks_elapsed"] += 1
        elif ev == "proposal_catch" and pid in proposals and str(obj.get("outcome") or "").lower() == "pass":
            entry = proposals[pid]
            if entry["state"] == "APPLIED" and entry["applied_index"] is not None and idx > entry["applied_index"]:
                entry["catches"] += 1

    out: list[dict[str, Any]] = []
    retire_candidates: list[str] = []
    for pid in sorted(proposals):
        entry = proposals[pid]
        if entry["state"] != "APPLIED":
            continue
        is_retire = (
            entry["blocks_elapsed"] >= entry["window_blocks"]
            and entry["catches"] < entry["min_catches"]
        )
        status = "RETIRE_CANDIDATE" if is_retire else "ACTIVE"
        if is_retire:
            retire_candidates.append(pid)
        out.append({
            "proposal_id": pid,
            "target_layer": entry["target_layer"],
            "blocks_elapsed": entry["blocks_elapsed"],
            "window_blocks": entry["window_blocks"],
            "catches": entry["catches"],
            "min_catches": entry["min_catches"],
            "status": status,
        })
    return {
        "proposals": out,
        "retire_candidates": retire_candidates,
    }


def summarize_ledger_state(ledger_path: Path) -> dict[str, Any]:
    """Read-only replay of an existing JSONL ledger for crash recovery and mode selection."""
    chain = verify_ledger_chain(ledger_path)
    lesson_summary = summarize_lessons(ledger_path)
    last_event: str | None = None
    last_outcome: str | None = None
    last_sha: str | None = None
    last_checkpoint_sha: str | None = None
    creative_cycles_done = 0
    consecutive_failures = 0
    consecutive_non_advancing = 0
    stream_id: str | None = None
    stream_checkpoint_sha: str | None = None
    stream_creative_cycles_done = 0
    handoff_cursor: str | None = None
    claim_ids: set[str] = set()
    proposal_states: dict[str, str] = {}

    if ledger_path.is_file():
        for raw_line in ledger_path.read_text(encoding="utf-8", errors="replace").split("\n"):
            if not raw_line.strip():
                continue
            try:
                obj = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            ev = str(obj.get("event") or "").strip()
            out = str(obj.get("outcome") or "").strip().lower()
            sha = obj.get("sha")
            if ev:
                last_event = ev
            if out:
                last_outcome = out
            if isinstance(sha, str) and sha.strip():
                last_sha = sha.strip()
            if ev == "checkpoint":
                if isinstance(sha, str) and sha.strip() and out == "pass":
                    last_checkpoint_sha = sha.strip()
                    consecutive_non_advancing = 0
                elif out in ("fail", "blocked", "null"):
                    consecutive_non_advancing += 1
            elif ev == "transition" and "creative" in str(obj.get("summary") or "").lower():
                creative_cycles_done += 1
            elif ev == "stream_cursor":
                if isinstance(obj.get("stream_id"), str) and obj["stream_id"].strip():
                    stream_id = obj["stream_id"].strip()
                if isinstance(obj.get("checkpoint_sha"), str) and obj["checkpoint_sha"].strip():
                    stream_checkpoint_sha = obj["checkpoint_sha"].strip()
                    last_checkpoint_sha = stream_checkpoint_sha
                if isinstance(obj.get("creative_cycles_done"), int) and not isinstance(obj.get("creative_cycles_done"), bool):
                    stream_creative_cycles_done = max(stream_creative_cycles_done, obj["creative_cycles_done"])
                if isinstance(obj.get("handoff_cursor"), str) and obj["handoff_cursor"].strip():
                    handoff_cursor = obj["handoff_cursor"].strip()
            elif ev == "falsifier":
                cid = str(obj.get("claim_id") or "").strip()
                if cid:
                    claim_ids.add(cid)
            elif ev in ("proposal", "proposal_verify"):
                pid = str(obj.get("proposal_id") or "").strip()
                st = str(obj.get("state") or "").strip()
                if pid and st:
                    proposal_states[pid] = st
            if out == "fail":
                consecutive_failures += 1
            elif out == "pass":
                consecutive_failures = 0

    retire_report = evaluate_retire_check(ledger_path) if ledger_path.is_file() else {"retire_candidates": []}
    distinct_claims = len(claim_ids)
    in_flight = last_event in ("vote_decision", "experiment", "transition")
    return {
        "chain_ok": chain["ok"],
        "total_records": chain["total_records"],
        "last_event": last_event,
        "last_outcome": last_outcome,
        "last_sha": last_sha,
        "last_checkpoint_sha": last_checkpoint_sha,
        "stream_id": stream_id,
        "checkpoint_sha": stream_checkpoint_sha or last_checkpoint_sha,
        "handoff_cursor": handoff_cursor,
        "creative_cycles_done": max(creative_cycles_done, stream_creative_cycles_done),
        "consecutive_failures": consecutive_failures,
        "consecutive_non_advancing": consecutive_non_advancing,
        "in_flight": in_flight,
        "promotion_candidates": len(lesson_summary.get("promotion_candidates") or []),
        "distinct_claim_ids": distinct_claims,
        "claim_card_audit_due": distinct_claims >= CLAIM_CARD_AUDIT_THRESHOLD,
        "proposals_total": len(proposal_states),
        "proposals_applied": sum(1 for v in proposal_states.values() if v == "APPLIED"),
        "proposals_awaiting_owner": sum(1 for v in proposal_states.values() if v == "AWAITING_OWNER"),
        "proposals_retire_candidates": len(retire_report.get("retire_candidates") or []),
    }


def _recommend_action(
    st: AutomataState,
    ctx: dict[str, Any],
    resume: dict[str, Any] | None,
    *,
    budget_remaining: float | None = None,
    max_lanes: int = 3,
) -> dict[str, Any]:
    """Derive advisory adaptive PREE/GDSS/NO_FORMATION mode and canonical stop state."""
    reasons: list[str] = []
    n_open_act = len(st.open_actionable)
    n_todo_act = len(st.todo_actionable)
    n_read = len(st.open_read_first) + len(st.todo_read_first)
    n_owner = len(st.open_owner_blocked) + len(st.todo_owner_blocked)
    n_wait = len(st.open_waiting) + len(st.todo_waiting)
    has_actionable = bool(n_open_act or n_todo_act or n_read)

    goals = ctx.get("goals") or []
    authorized_goals = [g for g in goals if g.get("authorized", not g.get("proposed", False))]
    unauthorized_goals = [g for g in goals if not g.get("authorized", not g.get("proposed", False))]
    active_goal_ids = [g["id"] for g in authorized_goals]
    excluded_goal_ids = [g["id"] for g in unauthorized_goals]
    checklist = ctx.get("checklist")
    has_unchecked_checklist = bool(checklist and checklist.get("unchecked", 0) > 0)
    has_active_goals = bool(authorized_goals)
    goal_elaboration_needed = (
        (not has_actionable)
        and st.posture == "active"
        and (not st.localized_freeze)
        and (has_active_goals or has_unchecked_checklist)
    )

    gdss_triggers: list[str] = []
    if resume is not None:
        if not resume.get("chain_ok", True):
            gdss_triggers.append("ledger hash-chain integrity failure")
        if resume.get("consecutive_failures", 0) >= 2:
            gdss_triggers.append(f"{resume['consecutive_failures']} consecutive failures")
        if resume.get("consecutive_non_advancing", 0) >= 2:
            gdss_triggers.append(f"{resume['consecutive_non_advancing']} consecutive non-advancing checkpoints")
        if resume.get("promotion_candidates", 0) > 0:
            gdss_triggers.append(f"{resume['promotion_candidates']} recurring lesson promotion candidate(s)")
        if resume.get("claim_card_audit_due", False):
            gdss_triggers.append(f"claim card audit due ({resume['distinct_claim_ids']} distinct claims)")
        if resume.get("proposals_retire_candidates", 0) > 0:
            gdss_triggers.append(f"{resume['proposals_retire_candidates']} applied proposal(s) flagged for retirement check")
    if n_open_act > 0:
        gdss_triggers.append(f"{n_open_act} actionable open problem(s)")

    if budget_remaining is not None and budget_remaining <= 0.0:
        return {
            "mode": "STOP",
            "scale": "project",
            "goal_elaboration_needed": False,
            "canonical_stop": "RESOURCES_EXHAUSTED",
            "active_goal_ids": active_goal_ids,
            "excluded_goal_ids": excluded_goal_ids,
            "verification_tier": "none (budget exhausted)",
            "max_concurrent_lanes": max_lanes,
            "exploration": _exploration_schedule(
                resume,
                non_stagnation_cause="resource_unavailable",
            ),
            "reasons": ["remaining budget <= 0"],
        }
    if st.posture == "frozen":
        return {
            "mode": "STOP",
            "scale": "strategic",
            "goal_elaboration_needed": False,
            "canonical_stop": "ALL_REMAINING_OWNER_BLOCKED",
            "active_goal_ids": active_goal_ids,
            "excluded_goal_ids": excluded_goal_ids,
            "verification_tier": "owner ruling required",
            "max_concurrent_lanes": max_lanes,
            "exploration": _exploration_schedule(
                resume,
                non_stagnation_cause="owner_hold",
            ),
            "reasons": ["repository posture is frozen"],
        }

    if not has_actionable:
        if goal_elaboration_needed:
            reasons.append("todo/open actionable empty while posture=active and authorized goals/checklist remain open")
            return {
                "mode": "PREE",
                "scale": "project",
                "goal_elaboration_needed": True,
                "canonical_stop": "CONTINUE",
                "active_goal_ids": active_goal_ids,
                "excluded_goal_ids": excluded_goal_ids,
                "verification_tier": "S_code: non-writer reviewer; S_docs/S_state: gates + diff read",
                "max_concurrent_lanes": max_lanes,
                "exploration": _exploration_schedule(resume),
                "reasons": reasons,
            }
        if n_owner:
            canonical_stop = "ALL_REMAINING_OWNER_BLOCKED"
            non_stag = "owner_hold"
            reasons.append(f"{n_owner} owner-blocked item(s) remain")
        elif n_wait:
            canonical_stop = "WAITING"
            non_stag = "ordinary_waiting"
            reasons.append(f"{n_wait} externally blocked item(s) remain")
        elif unauthorized_goals and not authorized_goals and not has_unchecked_checklist:
            canonical_stop = "ALL_REMAINING_OWNER_BLOCKED"
            non_stag = "owner_hold"
            reasons.append(
                f"only proposed or unauthorized goal(s) present ({', '.join(excluded_goal_ids)}); owner ratification required before elaboration"
            )
        elif has_unchecked_checklist or (has_active_goals and st.posture == "maintenance_only"):
            canonical_stop = "NO_POSITIVE_VALUE_ACTION"
            non_stag = "objective_complete"
            reasons.append("standby peak checkpoint; authorized goals remain open or posture is maintenance_only")
        else:
            canonical_stop = "COMPLETE"
            non_stag = "objective_complete"
            reasons.append("no actionable, waiting, or owner-blocked items remain and checklist is clear")
        return {
            "mode": "STOP",
            "scale": "project",
            "goal_elaboration_needed": False,
            "canonical_stop": canonical_stop,
            "active_goal_ids": active_goal_ids,
            "excluded_goal_ids": excluded_goal_ids,
            "verification_tier": "checkpoint seal + remote_synced check",
            "max_concurrent_lanes": max_lanes,
            "exploration": _exploration_schedule(
                resume,
                non_stagnation_cause=non_stag,
            ),
            "reasons": reasons,
        }

    if gdss_triggers:
        return {
            "mode": "GDSS",
            "scale": "work_package",
            "goal_elaboration_needed": False,
            "canonical_stop": "CONTINUE",
            "active_goal_ids": active_goal_ids,
            "excluded_goal_ids": excluded_goal_ids,
            "verification_tier": "S_code: full gates + non-writer reviewer; S_docs/S_state: gates + diff read",
            "max_concurrent_lanes": max_lanes,
            "exploration": _exploration_schedule(resume),
            "reasons": gdss_triggers,
        }

    if n_open_act == 0 and n_todo_act == 1 and n_read == 0:
        return {
            "mode": "NO_FORMATION",
            "scale": "local",
            "goal_elaboration_needed": False,
            "canonical_stop": "CONTINUE",
            "active_goal_ids": active_goal_ids,
            "excluded_goal_ids": excluded_goal_ids,
            "verification_tier": "inline deterministic check (non-writer review if S_code)",
            "max_concurrent_lanes": max_lanes,
            "exploration": _exploration_schedule(resume),
            "reasons": ["single bounded todo item with zero open problems or GDSS triggers"],
        }

    reasons.append(f"{n_todo_act} todo actionable and {n_read} read-first item(s)")
    return {
        "mode": "PREE",
        "scale": "work_package",
        "goal_elaboration_needed": False,
        "canonical_stop": "CONTINUE",
        "active_goal_ids": active_goal_ids,
        "excluded_goal_ids": excluded_goal_ids,
        "verification_tier": "S_code: full gates + non-writer reviewer; S_docs/S_state: gates + diff read",
        "max_concurrent_lanes": max_lanes,
        "exploration": _exploration_schedule(resume),
        "reasons": reasons,
    }


def _exploration_schedule(
    resume: dict[str, Any] | None,
    *,
    non_stagnation_cause: str | None = None,
) -> dict[str, Any]:
    """Advisory AGSDR-inspired exploration schedule (prospective hypothesis; zero mandatory scoring)."""
    streak = 0
    if resume is not None:
        streak = max(
            int(resume.get("consecutive_failures") or 0),
            int(resume.get("consecutive_non_advancing") or 0),
        )
    if non_stagnation_cause is not None:
        return {
            "state": "paused_non_stagnation",
            "genuine_stagnation": False,
            "non_stagnation_cause": non_stagnation_cause,
            "stagnation_streak": streak,
            "guidance": f"Non-stagnation state ({non_stagnation_cause}); do not escalate exploration.",
        }
    if streak < 2:
        return {
            "state": "exploit",
            "genuine_stagnation": False,
            "non_stagnation_cause": None,
            "stagnation_streak": streak,
            "guidance": "Conservative exploitation: keep current productive strategy as the core.",
        }
    if streak == 2:
        return {
            "state": "explore_low",
            "genuine_stagnation": True,
            "non_stagnation_cause": None,
            "stagnation_streak": streak,
            "guidance": "Evidenced stagnation (streak=2): allocate one small, reversible alternative probe (optional orthogonal EMS shift); retain negatives and consolidate winner via GDSS.",
        }
    return {
        "state": "explore_moderate",
        "genuine_stagnation": True,
        "non_stagnation_cause": None,
        "stagnation_streak": streak,
        "guidance": "Sustained stagnation (streak>=3): gradually expand bounded reversible alternatives within authority, controls, and budget; decay back to exploit once verified progress resumes.",
    }


def export_work_scroll(
    ledger_path: Path,
    *,
    project: str,
    visibility: str = "private",
    default_evidence_ref: str = "",
) -> list[dict[str, Any]]:
    """Export eligible automata ledger records into canonical SHA-256 hash-chained WorkScroll dicts."""
    if not ledger_path.is_file():
        raise AutomataError(f"ledger not found: {ledger_path}")
    chain_report = verify_ledger_chain(ledger_path)
    if not chain_report["ok"]:
        raise AutomataError(
            f"refusing to export tampered or corrupted ledger: {'; '.join(chain_report['errors'])}"
        )
    proj = project.strip()
    if not proj:
        raise AutomataError("export_work_scroll requires non-empty project name")
    vis = visibility.strip().lower()
    if vis not in SCROLL_VISIBILITIES:
        raise AutomataError(f"invalid visibility {visibility!r}; expected one of {SCROLL_VISIBILITIES}")
    ev_default = default_evidence_ref.strip()
    proj_slug = proj.lower()

    exported: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    prev_hash = GENESIS_HASH
    fallback_seq = 0
    for raw_line in ledger_path.read_text(encoding="utf-8", errors="replace").split("\n"):
        if not raw_line.strip():
            continue
        seq = fallback_seq
        fallback_seq += 1
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise AutomataError(f"malformed JSON in ledger at record {fallback_seq}: {exc}") from None
        if not isinstance(obj, dict):
            raise AutomataError(f"ledger record {fallback_seq} must be a JSON object")
        event_name = str(obj.get("event") or "").strip()
        if event_name not in SCROLL_EXPORT_EVENTS:
            continue
        if isinstance(obj.get("seq"), int) and not isinstance(obj.get("seq"), bool):
            seq = obj["seq"]
        sha_raw = obj.get("sha")
        sha = sha_raw.strip() if isinstance(sha_raw, str) and sha_raw.strip() else "unknown"
        base_sha_raw = obj.get("baseline_sha")
        baseline_rev = base_sha_raw.strip() if isinstance(base_sha_raw, str) and base_sha_raw.strip() else sha
        mode_raw = obj.get("mode")
        formation = mode_raw.strip() if isinstance(mode_raw, str) and mode_raw.strip() else "ocma-automata"
        summary_raw = obj.get("summary")
        objective = summary_raw.strip() if isinstance(summary_raw, str) and summary_raw.strip() else f"{event_name} seq={seq}"
        raw_outcome = str(obj.get("outcome") or "").strip().lower()
        outcome = _SCROLL_OUTCOME_MAP.get(raw_outcome, "unknown")
        phase_raw = obj.get("phase")
        phase = phase_raw.strip() if isinstance(phase_raw, str) and phase_raw.strip() in _VALID_SCROLL_PHASES else _SCROLL_PHASE_MAP[event_name]
        cost_raw = obj.get("cost")
        costs = {"cost": cost_raw} if isinstance(cost_raw, (int, float)) and not isinstance(cost_raw, bool) and math.isfinite(cost_raw) and cost_raw >= 0 else None
        evidence_refs = [ev_default] if ev_default else [f"ledger:seq={seq}"]
        ts_raw = obj.get("timestamp")
        timestamp_utc = ts_raw.strip() if isinstance(ts_raw, str) and ts_raw.strip() else None
        notes_raw = obj.get("notes")
        feedback = notes_raw.strip() if isinstance(notes_raw, str) and notes_raw.strip() else None
        case_raw = obj.get("case_ref")
        source_record = case_raw.strip() if isinstance(case_raw, str) and case_raw.strip() else f"automata:{event_name}:seq={seq}"

        digest = hashlib.sha256(f"{proj_slug}|{seq}|{sha}|{objective}".encode("utf-8")).hexdigest()[:10]
        base_id = f"scroll-{proj_slug}-{sha[:12]}-{digest}"
        event_id = base_id
        suffix = 2
        while event_id in seen_ids:
            event_id = f"{base_id}-{suffix}"
            suffix += 1
        seen_ids.add(event_id)

        scroll = _ws.WorkScroll(
            event_id=event_id,
            project=proj,
            objective=objective,
            baseline_rev=baseline_rev,
            result_rev=sha,
            outcome=outcome,
            evidence_refs=tuple(evidence_refs),
            visibility=vis,
            formation=formation,
            timestamp_utc=timestamp_utc,
            costs=costs,
            failures=None,
            owner_interventions=None,
            feedback=feedback,
            source_record=source_record,
            phase=phase,
            prev_hash=prev_hash,
        )
        block_hash = _ws.compute_block_hash(scroll, prev_hash=prev_hash)
        chained_scroll = replace(scroll, block_hash=block_hash)
        payload = chained_scroll.to_dict()
        if vis == "public":
            _check_public_firewall(payload)
        _ws.validate_scroll(chained_scroll)
        prev_hash = block_hash
        exported.append(payload)
    return exported


def cmd_status(
    repo: Path,
    *,
    ledger_path: Path | None = None,
    budget_remaining: float | None = None,
    budget_ledger_path: Path | None = None,
    horizon_dag_path: Path | None = None,
    max_lanes: int = 3,
) -> int:
    warnings: list[str] = []
    try:
        parsed = parse_jstack(repo, warnings)
    except AutomataError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    ctx = parse_repo_context(repo, warnings)
    budget_ledger: dict[str, Any] | None = None
    effective_budget = budget_remaining
    if budget_ledger_path is not None:
        budget_ledger = _read_budget_ledger(budget_ledger_path)
        rem = 0.0 if (budget_ledger["cap_exceeded"] or budget_ledger["credit_exhausted"] or budget_ledger["overage_exhausted"]) else float(budget_ledger["remaining_available"])
        effective_budget = rem if effective_budget is None else min(effective_budget, rem)
    horizon: dict[str, Any] | None = None
    if horizon_dag_path is not None:
        horizon = _load_horizon_dag(horizon_dag_path, effective_budget)
    resume: dict[str, Any] | None = None
    if ledger_path is not None:
        resume = summarize_ledger_state(ledger_path)
        if not resume["chain_ok"]:
            warnings.append(f"ledger hash-chain failed verification: {ledger_path}")
        if resume["in_flight"]:
            warnings.append(f"ledger indicates in-flight event {resume['last_event']!r} without closing checkpoint")
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    st = AutomataState(
        grand_goal=ctx["grand_goal"],
        posture=ctx["posture"],
        localized_freeze=bool(ctx.get("localized_freeze", False)),
        budget_remaining=effective_budget,
        **parsed,
    )
    nxt, reason = next_transition(st)
    rec = _recommend_action(st, ctx, resume, budget_remaining=effective_budget, max_lanes=max_lanes)
    payload: dict[str, Any] = {
        "repo": str(repo),
        "current_state": st.state,
        "next_state": nxt,
        "reason": reason,
        "context": ctx,
        "resume": resume,
        "recommendation": rec,
        "counts": {k: len(v) for k, v in parsed.items()},
        "items": parsed,
        "warnings": warnings,
        "role_ring": list(ROLE_RING),
    }
    if budget_ledger is not None:
        payload["budget_ledger"] = budget_ledger
    if horizon is not None:
        payload["horizon"] = horizon
    print(json.dumps(payload, indent=2))
    return 0


def _load(path: Path, cls: type) -> list[Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(d, dict) for d in data):
        raise AutomataError(f"{path} must be a JSON list of {cls.__name__} objects")
    return [cls.from_dict(d) for d in data]


def cmd_vote(
    options_path: Path,
    ballots_path: Path,
    accept_floor: float,
    ledger_path: Path | None,
    *,
    baseline_id: str | None = None,
    min_margin: float = 0.0,
    require_verified: bool = False,
    min_families: int = 0,
    complexity_weight: float = 0.0,
    min_voter_floor: float | None = None,
) -> int:
    opts = _load(options_path, Option)
    bals = _load(ballots_path, Ballot)
    result = vote_options(
        opts,
        bals,
        accept_floor=accept_floor,
        baseline_id=baseline_id,
        min_margin=min_margin,
        require_verified=require_verified,
        min_families=min_families,
        complexity_weight=complexity_weight,
        min_voter_floor=min_voter_floor,
    )
    if ledger_path is not None:
        append_ledger(ledger_path, {"event": "vote_decision", "result": result})
    print(json.dumps(result, indent=2))
    return 0


def cmd_record(
    *,
    event: str,
    ledger_path: Path,
    summary: str,
    sha: str = "",
    estimand: str = "",
    command: str = "",
    outcome: str = "info",
    notes: str = "",
    case_ref: str = "",
    mechanism: str = "",
    target_layer: str = "",
    falsifier: str = "",
    baseline_sha: str = "",
    mode: str = "",
    scope_class: str = "",
    reviewer: str = "",
    phase: str = "",
    cost: float | None = None,
    goal_id: str = "",
    stream_id: str = "",
    checkpoint_sha: str = "",
    creative_cycles_done: int | None = None,
    handoff_cursor: str = "",
    claim_id: str = "",
    changed_lines: int | None = None,
    proposal_id: str = "",
) -> int:
    record: dict[str, Any] = {
        "event": event,
        "summary": summary.strip(),
        "outcome": outcome,
        "sha": sha.strip(),
        "estimand": estimand.strip(),
        "command": command.strip(),
        "notes": notes.strip(),
    }
    if event == "lesson":
        missing = [
            name for name, val in (
                ("--case-ref", case_ref),
                ("--mechanism", mechanism),
                ("--target-layer", target_layer),
                ("--falsifier", falsifier),
            ) if not val.strip()
        ]
        if missing:
            print(f"ERROR: lesson record requires {', '.join(missing)}", file=sys.stderr)
            return 2
    if case_ref.strip():
        record["case_ref"] = case_ref.strip()
    if mechanism.strip():
        record["mechanism"] = mechanism.strip()
    if target_layer.strip():
        tl = target_layer.strip()
        if tl not in LESSON_LAYERS:
            print(f"ERROR: invalid target_layer {tl!r}; expected one of {LESSON_LAYERS}", file=sys.stderr)
            return 2
        record["target_layer"] = tl
    if falsifier.strip():
        record["falsifier"] = falsifier.strip()
    if baseline_sha.strip():
        record["baseline_sha"] = baseline_sha.strip()
    if mode.strip():
        if mode.strip() not in _SCROLL_MODES:
            print(f"ERROR: invalid mode {mode!r}; expected one of {_SCROLL_MODES}", file=sys.stderr)
            return 2
        record["mode"] = mode.strip()
    if scope_class.strip():
        if scope_class.strip() not in _SCOPE_CLASSES:
            print(f"ERROR: invalid scope_class {scope_class!r}; expected one of {_SCOPE_CLASSES}", file=sys.stderr)
            return 2
        record["scope_class"] = scope_class.strip()
    if reviewer.strip():
        record["reviewer"] = reviewer.strip()
    if phase.strip():
        if phase.strip() not in _VALID_SCROLL_PHASES:
            print(f"ERROR: invalid phase {phase!r}; expected one of {_VALID_SCROLL_PHASES}", file=sys.stderr)
            return 2
        record["phase"] = phase.strip()
    if cost is not None:
        if isinstance(cost, bool) or not math.isfinite(cost) or cost < 0.0:
            print(f"ERROR: invalid cost {cost!r}; must be a finite non-negative number", file=sys.stderr)
            return 2
        record["cost"] = cost
    if goal_id.strip():
        record["goal_id"] = goal_id.strip()
    if stream_id.strip():
        record["stream_id"] = stream_id.strip()
    if checkpoint_sha.strip():
        record["checkpoint_sha"] = checkpoint_sha.strip()
    if creative_cycles_done is not None:
        if isinstance(creative_cycles_done, bool) or creative_cycles_done < 0:
            print("ERROR: --creative-cycles-done must be a non-negative integer", file=sys.stderr)
            return 2
        record["creative_cycles_done"] = creative_cycles_done
    if handoff_cursor.strip():
        record["handoff_cursor"] = handoff_cursor.strip()
    if claim_id.strip():
        record["claim_id"] = claim_id.strip()
    if changed_lines is not None:
        if isinstance(changed_lines, bool) or changed_lines < 0:
            print("ERROR: --changed-lines must be a non-negative integer", file=sys.stderr)
            return 2
        record["changed_lines"] = changed_lines
    if proposal_id.strip():
        record["proposal_id"] = proposal_id.strip()
    if event == "proposal_catch" and not proposal_id.strip():
        print("ERROR: proposal_catch record requires --proposal-id", file=sys.stderr)
        return 2
    if not record["summary"]:
        print("ERROR: record requires non-empty --summary", file=sys.stderr)
        return 2
    if event == "checkpoint" and outcome == "pass" and not record["sha"]:
        print("ERROR: passing checkpoint record requires --sha", file=sys.stderr)
        return 2
    written = append_ledger(ledger_path, record)
    print(json.dumps(written, indent=2))
    return 0


def cmd_propose(
    *,
    ledger_path: Path,
    repo: Path,
    proposal_id: str,
    source_workflow: str,
    trigger_type: str,
    evidence_refs: list[str],
    mechanism: str,
    target_layer: str,
    authority_class: str,
    target_paths: list[str],
    planted_defect_check: str,
    metric: str,
    window_blocks: int,
    min_catches: int,
    review_after: str,
    proposer: str = "",
) -> int:
    pid = proposal_id.strip()
    if not pid:
        raise AutomataError("--proposal-id must be non-empty")
    for flag, val in (
        ("--source-workflow", source_workflow),
        ("--mechanism", mechanism),
        ("--planted-defect-check", planted_defect_check),
        ("--metric", metric),
        ("--review-after", review_after),
    ):
        if not val.strip():
            raise AutomataError(f"{flag} must be non-empty")
    if isinstance(window_blocks, bool) or window_blocks < 1 or isinstance(min_catches, bool) or min_catches < 1:
        raise AutomataError("--window-blocks and --min-catches must be integers >= 1")
    existing = _load_ledger_records(ledger_path)
    if any(r.get("event") == "proposal" and r.get("proposal_id") == pid for r in existing):
        raise AutomataError(f"Duplicate proposal_id in ledger: {pid!r}")
    clean_refs = [r.strip() for r in evidence_refs if r.strip()]
    if not clean_refs:
        raise AutomataError("At least one non-empty --evidence-ref is required")
    sealed = _load_sealed_paths(repo)
    clean_targets: list[str] = []
    for raw_t in target_paths:
        rel = _normalize_target_path(repo, raw_t)
        if rel == "." or any(s == rel or s.startswith(rel + "/") for s in sealed):
            raise AutomataError(f"Proposal target is sealed or contains sealed files: {rel}")
        clean_targets.append(rel)
    if not clean_targets:
        raise AutomataError("At least one --target-path is required")
    rec: dict[str, Any] = {
        "event": "proposal",
        "outcome": "info",
        "summary": f"proposal {pid}: {mechanism.strip()}",
        "proposal_id": pid,
        "state": "PROPOSED",
        "source_workflow": source_workflow.strip(),
        "trigger_type": trigger_type,
        "evidence_refs": clean_refs,
        "mechanism": mechanism.strip(),
        "target_layer": target_layer,
        "authority_class": authority_class,
        "target_paths": clean_targets,
        "planted_defect_check": planted_defect_check.strip(),
        "metric": metric.strip(),
        "window_blocks": window_blocks,
        "min_catches": min_catches,
        "review_after": review_after.strip(),
    }
    if proposer.strip():
        rec["proposer"] = proposer.strip()
    written = append_ledger(ledger_path, rec)
    print(json.dumps(written, indent=2))
    return 0


def cmd_verify_proposal(
    *,
    ledger_path: Path,
    proposal_id: str,
    baseline_sha: str,
    candidate_sha: str,
    planted_defect_red: bool,
    post_fix_green: bool,
    regression_suite_ok: bool,
    cost_delta: float = 0.0,
    review_record_path: Path | None = None,
    review_root: Path | None = None,
    proposer: str = "",
) -> int:
    pid = proposal_id.strip()
    if not pid:
        raise AutomataError("--proposal-id must be non-empty")
    for flag, val in (("--baseline-sha", baseline_sha), ("--candidate-sha", candidate_sha)):
        if not val.strip():
            raise AutomataError(f"{flag} must be non-empty")
    if isinstance(cost_delta, bool) or not math.isfinite(cost_delta):
        raise AutomataError("--cost-delta must be finite")
    records = _load_ledger_records(ledger_path)
    prop = next((r for r in records if r.get("event") == "proposal" and r.get("proposal_id") == pid), None)
    if prop is None:
        raise AutomataError(f"Unknown proposal_id: {pid!r}")
    if not (planted_defect_red and post_fix_green and regression_suite_ok):
        raise AutomataError(
            "Verification failed closed: --planted-defect-red, --post-fix-green, and --regression-suite-ok are all required"
        )
    proposers = [str(prop.get("proposer") or "").strip(), proposer.strip()]
    review_verified = False
    review_summary: dict[str, Any] | None = None
    if review_record_path is not None:
        review_summary = _verify_review_record_file(
            review_record_path,
            review_root=review_root,
            proposers=proposers,
            expected_work=pid,
        )
        review_verified = True
    is_agent_gate = (
        prop.get("authority_class") == "agent_reversible_gate"
        and prop.get("target_layer") in ("validator", "test")
    )
    if is_agent_gate:
        new_state = "APPLIED" if review_verified else "VERIFIED_CANDIDATE"
    else:
        new_state = "AWAITING_OWNER"
    rec: dict[str, Any] = {
        "event": "proposal_verify",
        "outcome": "pass",
        "summary": f"verify {pid}: {new_state}",
        "proposal_id": pid,
        "state": new_state,
        "baseline_sha": baseline_sha.strip(),
        "candidate_sha": candidate_sha.strip(),
        "planted_defect_red": planted_defect_red,
        "post_fix_green": post_fix_green,
        "regression_suite_ok": regression_suite_ok,
        "cost_delta": cost_delta,
        "review_verified": review_verified,
    }
    if review_summary is not None:
        rec["review_work"] = review_summary.get("work")
        rec["review_families"] = review_summary.get("families")
    written = append_ledger(ledger_path, rec)
    print(json.dumps(written, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except (OSError, ValueError, OverflowError, RecursionError) as e:  # AutomataError and bad JSON are ValueErrors
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


def _main(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(description="ocma-automata state machine and 100-point voter")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status", help="Inspect a repo's jstack and next automata transition")
    p_status.add_argument("--repo", type=Path, default=Path("."))
    p_status.add_argument("--ledger", type=Path, default=None,
                          help="Optional existing ledger JSONL for read-only crash-recovery & mode recommendation")
    p_status.add_argument("--budget", type=float, default=None,
                          help="Optional remaining budget scalar (<= 0 reports RESOURCES_EXHAUSTED)")
    p_status.add_argument("--budget-ledger", type=Path, default=None,
                          help="Optional ExpenditureGuard JSONL ledger read strictly read-only")
    p_status.add_argument("--horizon-dag", type=Path, default=None,
                          help="Optional JSON list of HorizonTask nodes evaluated via adaptive_horizon.py")
    p_status.add_argument("--max-lanes", type=int, default=3,
                          help="Concurrent lane cap reported in recommendation (default: 3)")
    p_status.add_argument("--owner-aliases", type=str, default=None,
                          help="Comma-separated owner identifier aliases (default: OCMA_OWNER_ALIASES or 'owner')")

    p_vote = sub.add_parser("vote", help="Aggregate 100-point ballots with hard vetoes")
    p_vote.add_argument("--options", type=Path, required=True)
    p_vote.add_argument("--ballots", type=Path, required=True)
    floor = p_vote.add_mutually_exclusive_group()
    floor.add_argument("--floor", type=float, default=DEFAULT_DECISION_FLOOR)
    floor.add_argument("--creative", dest="floor", action="store_const", const=DEFAULT_CREATIVE_FLOOR,
                       help=f"post-seal creative proposals: floor {DEFAULT_CREATIVE_FLOOR:g}")
    p_vote.add_argument("--baseline", dest="baseline_id", default=None,
                        help="option_id of the option that means change nothing; exempt from --min-margin and --require-verified")
    p_vote.add_argument("--min-margin", type=float, default=0.0,
                        help="minimum mean-score margin above --baseline required to select a challenger")
    p_vote.add_argument("--require-verified", action="store_true",
                        help="veto any non-baseline option without a falsifier and evidence_status 'verified'")
    p_vote.add_argument("--min-families", type=int, default=0,
                        help="require ballots from at least N distinct model_family values")
    p_vote.add_argument("--complexity-weight", type=float, default=0.0,
                        help="penalty per unit estimated_cost subtracted from mean_score (net_score = mean - weight*cost)")
    p_vote.add_argument("--min-voter-floor", type=float, default=None,
                        help="veto any non-baseline option whose minimum voter score is below this floor")
    p_vote.add_argument("--ledger", type=Path, default=None)

    p_rec = sub.add_parser("record", help="Append a structured scientific event to the JSONL ledger")
    p_rec.add_argument("--event", required=True, choices=RECORD_EVENTS)
    p_rec.add_argument("--ledger", type=Path, required=True)
    p_rec.add_argument("--summary", required=True)
    p_rec.add_argument("--outcome", default="info", choices=RECORD_OUTCOMES)
    p_rec.add_argument("--sha", default="")
    p_rec.add_argument("--estimand", default="")
    p_rec.add_argument("--command", default="")
    p_rec.add_argument("--notes", default="")
    p_rec.add_argument("--case-ref", default="")
    p_rec.add_argument("--mechanism", default="")
    p_rec.add_argument("--target-layer", default="", choices=("", *LESSON_LAYERS))
    p_rec.add_argument("--falsifier", default="")
    p_rec.add_argument("--baseline-sha", default="")
    p_rec.add_argument("--mode", default="", choices=("", *_SCROLL_MODES))
    p_rec.add_argument("--scope-class", default="", choices=("", *_SCOPE_CLASSES))
    p_rec.add_argument("--reviewer", default="")
    p_rec.add_argument("--phase", default="", choices=("", *_VALID_SCROLL_PHASES))
    p_rec.add_argument("--cost", type=float, default=None)
    p_rec.add_argument("--goal-id", default="")
    p_rec.add_argument("--stream-id", default="")
    p_rec.add_argument("--checkpoint-sha", default="")
    p_rec.add_argument("--creative-cycles-done", type=int, default=None)
    p_rec.add_argument("--handoff-cursor", default="")
    p_rec.add_argument("--claim-id", default="")
    p_rec.add_argument("--changed-lines", type=int, default=None)
    p_rec.add_argument("--proposal-id", default="")

    p_vled = sub.add_parser("verify-ledger", help="Verify SHA-256 hash chain integrity of a JSONL ledger")
    p_vled.add_argument("--ledger", type=Path, required=True)

    p_less = sub.add_parser("lessons", help="Summarize generalized lessons and flag recurring prose-layer candidates")
    p_less.add_argument("--ledger", type=Path, required=True)

    p_exp = sub.add_parser("export-scroll", help="Export eligible ledger records as hash-chained WorkScroll JSONL")
    p_exp.add_argument("--ledger", type=Path, required=True)
    p_exp.add_argument("--project", required=True)
    p_exp.add_argument("--visibility", default="private", choices=SCROLL_VISIBILITIES)
    p_exp.add_argument("--evidence-ref", default="")
    p_exp.add_argument("--out", type=Path, default=None)

    p_prop = sub.add_parser("propose", help="Record an evidence-bound self-improvement proposal (fail-closed on sealed paths)")
    p_prop.add_argument("--ledger", type=Path, required=True)
    p_prop.add_argument("--repo", type=Path, default=Path("."))
    p_prop.add_argument("--proposal-id", required=True)
    p_prop.add_argument("--source-workflow", required=True)
    p_prop.add_argument("--trigger-type", required=True, choices=PROPOSAL_TRIGGERS)
    p_prop.add_argument("--evidence-ref", action="append", required=True)
    p_prop.add_argument("--mechanism", required=True)
    p_prop.add_argument("--target-layer", required=True, choices=PROPOSAL_LAYERS)
    p_prop.add_argument("--authority-class", required=True, choices=PROPOSAL_AUTHORITIES)
    p_prop.add_argument("--target-path", action="append", required=True)
    p_prop.add_argument("--planted-defect-check", required=True)
    p_prop.add_argument("--metric", required=True)
    p_prop.add_argument("--window-blocks", type=int, default=3)
    p_prop.add_argument("--min-catches", type=int, default=1)
    p_prop.add_argument("--review-after", required=True)
    p_prop.add_argument("--proposer", default="")

    p_vp = sub.add_parser("verify-proposal", help="Verify a proposal via red/green/regression + optional review_record")
    p_vp.add_argument("--ledger", type=Path, required=True)
    p_vp.add_argument("--proposal-id", required=True)
    p_vp.add_argument("--baseline-sha", required=True)
    p_vp.add_argument("--candidate-sha", required=True)
    p_vp.add_argument("--planted-defect-red", action="store_true")
    p_vp.add_argument("--post-fix-green", action="store_true")
    p_vp.add_argument("--regression-suite-ok", action="store_true")
    p_vp.add_argument("--cost-delta", type=float, default=0.0)
    p_vp.add_argument("--review-record", type=Path, default=None)
    p_vp.add_argument("--review-root", type=Path, default=None)
    p_vp.add_argument("--proposer", default="")

    p_ret = sub.add_parser("retire-check", help="Flag APPLIED proposals whose catch count stays below min_catches")
    p_ret.add_argument("--ledger", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "status":
        if args.owner_aliases is not None:
            configure_owner_aliases(_parse_owner_aliases_str(args.owner_aliases))
        else:
            configure_owner_aliases()
        return cmd_status(
            args.repo,
            ledger_path=args.ledger,
            budget_remaining=args.budget,
            budget_ledger_path=args.budget_ledger,
            horizon_dag_path=args.horizon_dag,
            max_lanes=args.max_lanes,
        )
    if args.cmd == "vote":
        return cmd_vote(
            args.options,
            args.ballots,
            args.floor,
            args.ledger,
            baseline_id=args.baseline_id,
            min_margin=args.min_margin,
            require_verified=args.require_verified,
            min_families=args.min_families,
            complexity_weight=args.complexity_weight,
            min_voter_floor=args.min_voter_floor,
        )
    if args.cmd == "record":
        return cmd_record(
            event=args.event,
            ledger_path=args.ledger,
            summary=args.summary,
            sha=args.sha,
            estimand=args.estimand,
            command=args.command,
            outcome=args.outcome,
            notes=args.notes,
            case_ref=args.case_ref,
            mechanism=args.mechanism,
            target_layer=args.target_layer,
            falsifier=args.falsifier,
            baseline_sha=args.baseline_sha,
            mode=args.mode,
            scope_class=args.scope_class,
            reviewer=args.reviewer,
            phase=args.phase,
            cost=args.cost,
            goal_id=args.goal_id,
            stream_id=args.stream_id,
            checkpoint_sha=args.checkpoint_sha,
            creative_cycles_done=args.creative_cycles_done,
            handoff_cursor=args.handoff_cursor,
            claim_id=args.claim_id,
            changed_lines=args.changed_lines,
            proposal_id=args.proposal_id,
        )
    if args.cmd == "verify-ledger":
        if not args.ledger.is_file():
            print(f"ERROR: ledger not found: {args.ledger}", file=sys.stderr)
            return 2
        report = verify_ledger_chain(args.ledger)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    if args.cmd == "lessons":
        if not args.ledger.is_file():
            print(f"ERROR: ledger not found: {args.ledger}", file=sys.stderr)
            return 2
        print(json.dumps(summarize_lessons(args.ledger), indent=2))
        return 0
    if args.cmd == "export-scroll":
        records = export_work_scroll(
            args.ledger,
            project=args.project,
            visibility=args.visibility,
            default_evidence_ref=args.evidence_ref,
        )
        text = "".join(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n" for rec in records)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        return 0
    if args.cmd == "propose":
        return cmd_propose(
            ledger_path=args.ledger,
            repo=args.repo,
            proposal_id=args.proposal_id,
            source_workflow=args.source_workflow,
            trigger_type=args.trigger_type,
            evidence_refs=args.evidence_ref,
            mechanism=args.mechanism,
            target_layer=args.target_layer,
            authority_class=args.authority_class,
            target_paths=args.target_path,
            planted_defect_check=args.planted_defect_check,
            metric=args.metric,
            window_blocks=args.window_blocks,
            min_catches=args.min_catches,
            review_after=args.review_after,
            proposer=args.proposer,
        )
    if args.cmd == "verify-proposal":
        return cmd_verify_proposal(
            ledger_path=args.ledger,
            proposal_id=args.proposal_id,
            baseline_sha=args.baseline_sha,
            candidate_sha=args.candidate_sha,
            planted_defect_red=args.planted_defect_red,
            post_fix_green=args.post_fix_green,
            regression_suite_ok=args.regression_suite_ok,
            cost_delta=args.cost_delta,
            review_record_path=args.review_record,
            review_root=args.review_root,
            proposer=args.proposer,
        )
    if args.cmd == "retire-check":
        if not args.ledger.is_file():
            print(f"ERROR: ledger not found: {args.ledger}", file=sys.stderr)
            return 2
        print(json.dumps(evaluate_retire_check(args.ledger), indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
