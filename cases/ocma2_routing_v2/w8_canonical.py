"""Canonical W8 audit, v2: command locators must be recorded; an audit timeout is not free."""
from __future__ import annotations

import re
from contextvars import ContextVar
from pathlib import Path

from cases.ocma2_routing_v2 import charge_timeout, load_sealed

_base = load_sealed("w8_canonical")

CANONICAL_FACTORS = _base.CANONICAL_FACTORS
DEFAULT_ALLOW_NULL_FACTORS = _base.DEFAULT_ALLOW_NULL_FACTORS
ISOLATION_FLAGS = _base.ISOLATION_FLAGS
evaluate_repair_triggers = _base.evaluate_repair_triggers

# Commands whose output the host attaches to an audit prompt. The auditor itself only reads files.
HOST_COMMANDS = ("pytest", "python -B -m pytest -q -p no:cacheprovider", "git diff", "git diff HEAD")

_RECORDED: ContextVar[frozenset[str]] = ContextVar("ocma2_recorded_commands", default=frozenset())
_sealed_validate = _base.validate_and_aggregate_w8
_sealed_single = _base._resolve_single_locator
_sealed_audit = _base.run_canonical_w8_audit


def _command(text: str) -> str:
    """Command named by a locator segment: no ``cmd:`` prefix, no trailing ``(note)``, single spaces."""
    return " ".join(re.sub(r"\s*\([^()]*\)\s*$", "", text.removeprefix("cmd:")).split())


def _resolve_one(seg: str, repo_dir: Path | None) -> bool:
    command = _command(seg)
    if (seg.startswith("cmd:") or command.startswith("git ")) and command in _RECORDED.get():
        return True
    if seg == "task_prompt":
        return True
    if seg.startswith("cmd:") or repo_dir is None:
        return False
    # "./" keeps a file named like "diff..." away from the sealed prefix shortcut.
    return _sealed_single(seg if seg.startswith("/") else f"./{seg}", repo_dir)


def _resolve(locator: str | None, repo_dir: Path | None) -> bool:
    if not isinstance(locator, str) or not locator.strip():
        return False
    for seg in _base._split_top_level(locator, ";"):
        if not seg:
            return False
        if _resolve_one(seg, repo_dir):
            continue
        subs = _base._coalesce_comma_spans(_base._split_top_level(seg, ","))
        if not subs or len(subs) < 2 or not all(_resolve_one(sub, repo_dir) for sub in subs):
            return False
    return True


_base._resolve_locator = _resolve


def _with_recorded(recorded_commands: tuple[str, ...], func, *args, **kwargs):
    token = _RECORDED.set(frozenset(_command(c) for c in recorded_commands))
    try:
        return func(*args, **kwargs)
    finally:
        _RECORDED.reset(token)


def _resolve_locator(locator: str | None, repo_dir: Path | None, recorded_commands: tuple[str, ...] = ()) -> bool:
    return _with_recorded(recorded_commands, _resolve, locator, repo_dir)


def validate_and_aggregate_w8(
    raw_payload: dict | str | None,
    repo_dir: Path | None = None,
    allow_null_factors: tuple[str, ...] = DEFAULT_ALLOW_NULL_FACTORS,
    recorded_commands: tuple[str, ...] = (),
) -> dict:
    """Sealed validation, except that no command or path resolves unchecked. No recorded commands: none count.

    The literal locator ``task_prompt`` still resolves unchecked, as in the sealed version.
    """
    return _with_recorded(recorded_commands, _sealed_validate, raw_payload, repo_dir, allow_null_factors)


def run_canonical_w8_audit(
    repo_dir: Path,
    task_prompt: str,
    allowed_paths: list[str],
    diff_text: str,
    test_summary: str,
    model: str = "claude-haiku-5-5",
    budget_usd: float = 0.25,
    timeout_s: int = 120,
    is_post_patch_review: bool = True,
    worker_report: str = "",
) -> dict:
    """Sealed audit with the recorded commands stated to the auditor and enforced on its locators."""
    # After the task, which the sealed prompt does not truncate; its pytest and diff blocks stay as they were.
    listed = "RECORDED COMMANDS (no other cmd: locator counts): cmd:pytest, cmd:git diff"
    res = _with_recorded(
        HOST_COMMANDS, _sealed_audit, repo_dir, f"{task_prompt}\n\n{listed}", allowed_paths, diff_text, test_summary,
        model=model, budget_usd=budget_usd, timeout_s=timeout_s,
        is_post_patch_review=is_post_patch_review, worker_report=worker_report,
    )
    return charge_timeout(res, budget_usd)
