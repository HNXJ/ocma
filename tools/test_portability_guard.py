"""Portability regression guard across OCMA scripts and unit tests for remaining entrypoints (P-7)."""
import ast
import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = ("tools", "cases", "paper")
DRIVE_RE = re.compile(r"[A-Za-z]:[/\\]")
SESSION_RE = re.compile(r"(D:/tmp/|scratchpad|/Users/|/tmp/claude|/home/[A-Za-z0-9._-]+/|/mnt/[a-z]/(?!\.\.\.))", re.I)


def _docstring_nodes(tree):
    ids = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body:
            first = body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                ids.add(id(first.value))
    return ids


def _allowed_default_nodes(tree):
    allowed = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if names and all(n.startswith("DEFAULT_") for n in names):
                for sub in ast.walk(node.value):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        allowed.add(id(sub))
    return allowed


def _scan_source(source: str, label: str = "<mem>"):
    tree = ast.parse(source, filename=label)
    skip = _docstring_nodes(tree) | _allowed_default_nodes(tree)
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
            val = node.value
            if SESSION_RE.search(val) or DRIVE_RE.search(val):
                hits.append((label, getattr(node, "lineno", 0), val))
    return hits


def _load(rel_path: str, name: str):
    path = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_portability_guard_detects_planted_defect():
    assert _scan_source('REPO = "X:/synthetic/repo"\n') == [("<mem>", 1, "X:/synthetic/repo")]
    assert _scan_source('DEFAULT_REPOS = ("X:/synthetic/repo", "/nonexistent/repo")\n') == []


def test_no_unguarded_windows_or_session_paths_in_repo_scripts():
    findings = []
    for folder in SCAN_DIRS:
        for path in sorted((ROOT / folder).rglob("*.py")):
            if path.name.startswith("test_"):
                continue
            src = path.read_text(encoding="utf-8")
            findings.extend(_scan_source(src, path.relative_to(ROOT).as_posix()))
    assert findings == [], f"unguarded hardcoded paths: {findings}"


def test_inventory_resolves_ocma_repo_and_avoids_cwd_prefix(tmp_path, monkeypatch):
    mod = _load("cases/jaxfne/tools/inventory.py", "jaxfne_inventory")
    env_repo = tmp_path / "env_jaxfne"
    env_repo.mkdir()
    assert mod.resolve_root({"OCMA_REPO": str(env_repo)}) == env_repo.resolve()

    fb = tmp_path / "fb_jaxfne"
    fb.mkdir()
    monkeypatch.setattr(mod, "DEFAULT_REPOS", ("/nonexistent/jaxfne", str(fb)))
    assert mod.resolve_root({}) == fb.resolve()

    monkeypatch.setattr(mod, "DEFAULT_REPOS", ("/nonexistent/jaxfne",))
    assert mod.resolve_root({}) == Path("/nonexistent/jaxfne")
