"""Seal of the OCMA-2 v2 run package.

The manifest hashes every file of the sealed folders (except itself) and the files outside them that the package
reads. ``--verify`` fails on a changed, missing or extra file there, and on any file or package in the repository root
or in ``cases/`` that Python could import and the manifest does not list: from there it would run in place of, or
before, the sealed code. A file cannot contain its own commit id, so the seal commit is an argument of the runner.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from importlib.machinery import all_suffixes
from importlib.metadata import version
from pathlib import Path

from cases.ocma2_routing_v2 import bank_check, qualify_v2
from cases.ocma2_routing_v2.design import DESIGN, check_design

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_REL = "cases/ocma2_routing_v2/V2_SEAL_MANIFEST.json"
PREREGISTRATION_REL = "cases/ocma2_routing_v2/PREREGISTRATION.md"
B6_RECEIPTS_REL = "evidence/ocma2_routing/b6_confirmatory/receipts.jsonl"
SEALED_FOLDERS = ("cases/ocma1_eval", "cases/ocma2_routing", "cases/ocma2_routing_v2")
IMPORT_FOLDERS = (".", "cases")
EXTERNAL_FILES = (
    B6_RECEIPTS_REL,  # input of the power simulation only
    "formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json",
    "formations/ocma-adaptive-routing/EVAL_PROTOCOL.md",
    "formations/ocma-adaptive-routing/README.md",
    "pyproject.toml",
    "tools/expenditure_guard.py",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli_version() -> str:
    """Version of the ``claude`` on PATH, read from its installed file name, else asked of the program."""
    exe = shutil.which("claude")
    if exe is None:
        raise RuntimeError("no claude on PATH")
    name = Path(exe).resolve().name
    if re.fullmatch(r"\d+(\.\d+)+", name):
        return name
    out = subprocess.run([exe, "--version"], capture_output=True, text=True, check=True, timeout=30).stdout
    return out.split()[0]


def environment() -> dict:
    return {
        "claude_cli": cli_version(),
        "python": ".".join(map(str, sys.version_info[:3])),
        "pytest": version("pytest"),
    }


def files_on_disk(root: Path = REPO_ROOT) -> set[str]:
    """Every file of the sealed folders except the manifest and Python's own cache. A link counts as a file."""
    found = {
        p.relative_to(root).as_posix()
        for folder in SEALED_FOLDERS
        for p in (root / folder).rglob("*")
        if (p.is_symlink() or not p.is_dir()) and "__pycache__" not in p.parts
    }
    return found - {MANIFEST_REL}


def importable(root: Path = REPO_ROOT) -> set[str]:
    """What Python would import by name from the root or from ``cases/``: modules, and folders with an ``__init__``.

    The names of a folder without one cannot hide a module that exists elsewhere.
    """
    suffixes = tuple(all_suffixes())
    found = set()
    beside_guard = (root / "tools").glob("expenditure_guard*")  # a package or binary there would win over the .py
    for entries in (*((root / folder).iterdir() for folder in IMPORT_FOLDERS), beside_guard):
        for p in entries:
            if p.is_dir():
                found |= {p / f"__init__{s}" for s in suffixes if (p / f"__init__{s}").exists()}
            elif p.name.endswith(suffixes):
                found.add(p)
    # ocma3_escalation has a tracked __init__ and its own name; the run never imports it.
    return {p.relative_to(root).as_posix() for p in found} - {"cases/ocma3_escalation/__init__.py"}


def tracked_files(root: Path = REPO_ROOT) -> set[str]:
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--", *SEALED_FOLDERS], capture_output=True, text=True, check=True
    ).stdout
    return {f for f in out.split("\0") if f} - {MANIFEST_REL}


def unready(root: Path = REPO_ROOT) -> list[str]:
    """What keeps the package from being sealed: a draft preregistration, or tasks not written or not checked."""
    out = []
    status = [ln for ln in (root / PREREGISTRATION_REL).read_text(encoding="utf-8").splitlines() if "**Status:**" in ln]
    if len(status) != 1 or "DRAFT" in status[0]:
        out.append("the preregistration is a draft")
    try:
        bank = bank_check.load_bank(root)
    except FileNotFoundError as e:
        return [*out, str(e)]
    out += bank_check.check_bank(bank)["problems"]
    report = root / qualify_v2.REPORT_REL
    if not report.is_file():
        return [*out, "the tasks have not been checked by the qualification model"]
    left = qualify_v2.unfinished(bank["tasks"], json.loads(report.read_text(encoding="utf-8")))
    return out + [f"qualification {k}: {v}" for k, v in left.items() if v]


def build_manifest(root: Path = REPO_ROOT) -> dict:
    check_design()
    if reasons := unready(root):
        raise RuntimeError(f"not ready to seal: {reasons}")
    disk, tracked = files_on_disk(root), tracked_files(root)
    if disk != tracked:
        raise RuntimeError(f"commit or remove first: {sorted(disk ^ tracked)}")
    if stray := importable(root) - disk - set(EXTERNAL_FILES):
        raise RuntimeError(f"importable but not sealed: {sorted(stray)}")
    manifest = {
        "schema_version": "ocma2_v2_seal_manifest_v2",
        "label": DESIGN["label"],
        "design": DESIGN,
        "tasks_sha256": bank_check.load_bank(root)["tasks_sha256"],
        "ledger_id": json.loads((root / qualify_v2.REPORT_REL).read_text(encoding="utf-8"))["ledger_id"],
        "environment": environment(),
        "files": {rel: sha256(root / rel) for rel in sorted(disk | set(EXTERNAL_FILES))},
    }
    (root / MANIFEST_REL).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify(root: Path = REPO_ROOT) -> dict:
    """Compare the tree with the manifest. ``extra``: present, importable or required, but not in the manifest."""
    if not (root / MANIFEST_REL).is_file():
        return {"verified": False, "reason": "not sealed: there is no manifest"}
    sealed = json.loads((root / MANIFEST_REL).read_text(encoding="utf-8"))["files"]
    present = files_on_disk(root) | importable(root) | {f for f in {*EXTERNAL_FILES, *sealed} if (root / f).is_file()}
    missing = sorted((set(sealed) | set(EXTERNAL_FILES)) - present)
    extra = sorted(present - set(sealed))
    changed = sorted(f for f in set(sealed) & present if sha256(root / f) != sealed[f])
    return {
        "verified": not (changed or missing or extra),
        "checked_count": len(sealed),
        "changed": changed,
        "missing": missing,
        "extra": extra,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true")
    if not ap.parse_args(argv).verify:
        build_manifest()
    res = verify()
    print(json.dumps(res, indent=2))
    return 0 if res["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
