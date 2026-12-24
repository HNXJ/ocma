"""OCMA-2 comparators, v2: complete auditor diff, unknown costs charged, repaired audit and router features."""
from __future__ import annotations

import subprocess
from contextvars import ContextVar
from pathlib import Path

from cases.ocma2_routing_v2 import _RecordingSubprocess, charge_unknown, load_sealed
from cases.ocma2_routing_v2.complexity import extract_prospective_features
from cases.ocma2_routing_v2.w8_canonical import run_canonical_w8_audit

_base = load_sealed("router")
NEW_NAMES_CHARS = 1500  # of the 5500 characters of diff that the sealed audit prompt shows

COMPARATORS = _base.COMPARATORS
select_initial_branch = _base.select_initial_branch
audit_controls = _base.audit_controls
_sealed_run_step = _base._run_step
_sealed_record_step = _base._record_step
_sealed_execute = _base.execute_comparator
_sealed_changed_files = _base._git_changed_files

# The repository of the trial in progress and its commit before any agent ran. An agent may commit its changes.
_BASELINE: ContextVar[tuple[Path, str] | None] = ContextVar("ocma2_baseline", default=None)


def _run_step(
    workdir: Path,
    prompt: str,
    tools: str,
    system_prompt: str,
    budget_usd: float,
    timeout_s: int = 150,
) -> dict:
    res = _sealed_run_step(workdir, prompt, tools, system_prompt, budget_usd, timeout_s)
    return charge_unknown(res, budget_usd)


def _record_step(ledger: dict, bucket: str, res: dict) -> None:
    _sealed_record_step(ledger, bucket, res)
    if res.get("cost_unknown"):
        ledger["cost_unknown_usd"] = ledger.get("cost_unknown_usd", 0.0) + res["cost_usd"]


def _git(repo_dir: Path, *args: str, ok: tuple[int, ...] = (0,)) -> str:
    p = subprocess.run(
        ["git", "-C", str(repo_dir), *args], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if p.returncode not in ok:
        raise subprocess.CalledProcessError(p.returncode, p.args, p.stdout, p.stderr)
    return p.stdout


def execute_comparator(arm: str, task: dict, repo_dir: Path, max_budget_usd: float = 1.50) -> dict:
    """Sealed comparator; the commit it starts from stays the baseline of the diff, also after it returned."""
    _BASELINE.set((repo_dir, _git(repo_dir, "rev-parse", "HEAD").strip()))
    return _sealed_execute(arm, task, repo_dir, max_budget_usd=max_budget_usd)


def _baseline(repo_dir: Path) -> str:
    known = _BASELINE.get()
    return known[1] if known and known[0] == repo_dir else "HEAD"


def _git_changed_files(repo_dir: Path) -> list[str]:
    """The sealed list (uncommitted changes), then what was committed since the baseline."""
    committed = _git(repo_dir, "diff", _baseline(repo_dir), "HEAD", "--name-only", "-z").split("\0")
    return list(dict.fromkeys([*_sealed_changed_files(repo_dir), *(f for f in committed if f)]))


def _git_diff(repo_dir: Path) -> str:
    """Working tree against the baseline of the trial, untracked files included, new names first.

    The names lead because the audit prompt truncates a long diff.
    """
    base = _baseline(repo_dir)
    tracked = _git(repo_dir, "diff", base)
    staged = _git(repo_dir, "diff", base, "--name-only", "--diff-filter=A", "-z").split("\0")
    untracked = [f for f in _git(repo_dir, "ls-files", "--others", "--exclude-standard", "-z").split("\0") if f]
    new = [f for f in staged if f] + untracked
    if not new:
        return tracked
    names = ", ".join(new)
    if len(names) > NEW_NAMES_CHARS:
        names = f"{names[:NEW_NAMES_CHARS]} ..."
    parts = [f"NEW FILES ({len(new)}): {names}\n", tracked]
    for rel in untracked:
        if rel.endswith("/"):  # a nested repository; git lists only its directory
            parts.append(f"untracked nested repository: {rel}\n")
        else:
            parts.append(_git(repo_dir, "diff", "--no-index", "--", "/dev/null", rel, ok=(0, 1)))
    return "".join(parts)


_base.subprocess = _RecordingSubprocess()
_base.extract_prospective_features = extract_prospective_features
_base.run_canonical_w8_audit = run_canonical_w8_audit
_base._run_step = _run_step
_base._record_step = _record_step
_base._git_diff = _git_diff
_base._git_changed_files = _git_changed_files
