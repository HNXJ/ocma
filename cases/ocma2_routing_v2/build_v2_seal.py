"""Design constants and seal of the OCMA-2 v2 re-run.

The manifest hashes every file of ``cases/ocma2_routing/`` and ``cases/ocma2_routing_v2/`` (except itself) and
the files outside them that the package reads. ``--verify`` fails on a changed, missing or extra file.
A file cannot contain its own commit id, so the seal commit is an argument of the runner.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_REL = "cases/ocma2_routing_v2/V2_SEAL_MANIFEST.json"
BANK_REL = "cases/ocma2_routing/tasks_c5_confirmatory.json"
B6_RECEIPTS_REL = "evidence/ocma2_routing/b6_confirmatory/receipts.jsonl"
SEALED_FOLDERS = ("cases/ocma2_routing", "cases/ocma2_routing_v2")
EXTERNAL_FILES = (
    "cases/ocma1_eval/fixtures.py",
    "cases/ocma1_eval/runner.py",
    "cases/ocma1_eval/tasks_confirmatory.json",
    B6_RECEIPTS_REL,  # input of the power simulation only
    "formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json",
    "formations/ocma-adaptive-routing/EVAL_PROTOCOL.md",
    "formations/ocma-adaptive-routing/README.md",
    "pyproject.toml",
)

DESIGN = {
    "label": "same-bank re-run of OCMA-2 with the repaired harness; not confirmatory",
    "k_tasks": 108,
    "arms": ["A2", "D0", "D2*", "R_comp", "R_ast"],
    "seeds": [0, 1],
    "model": "claude-haiku-5-5",
    "primary_contrast": "R_comp vs D2*",
    "delta_p": 0.08,
    "delta_s1": 0.03,
    "min_e_ratio": 1.10,
    "analysis_seed": 20261223,
    "n_boot": 10000,
    "n_perm": 10000,
    "trial_ceiling_usd": 0.15,
    "campaign_cap_usd": 15.0,
    "smoke_cap_usd": 2.0,
    "workers": 10,
    "stop_after_unknown_cost_trials_in_a_row": 3,
    "blinded_trial_audit": False,
}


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
    """Every file of the two folders except the manifest and Python's own cache."""
    found = {
        p.relative_to(root).as_posix()
        for folder in SEALED_FOLDERS
        for p in (root / folder).rglob("*")
        if not p.is_dir() and "__pycache__" not in p.parts
    }
    return found - {MANIFEST_REL}


def tracked_files(root: Path = REPO_ROOT) -> set[str]:
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--", *SEALED_FOLDERS], capture_output=True, text=True, check=True
    ).stdout
    return {f for f in out.split("\0") if f} - {MANIFEST_REL}


def build_manifest(root: Path = REPO_ROOT) -> dict:
    disk, tracked = files_on_disk(root), tracked_files(root)
    if disk != tracked:
        raise RuntimeError(f"commit or remove first: {sorted(disk ^ tracked)}")
    manifest = {
        "schema_version": "ocma2_v2_seal_manifest_v1",
        "label": DESIGN["label"],
        "design": DESIGN,
        "tasks_sha256": json.loads((root / BANK_REL).read_text(encoding="utf-8"))["tasks_sha256"],
        "environment": environment(),
        "files": {rel: sha256(root / rel) for rel in sorted(disk | set(EXTERNAL_FILES))},
    }
    (root / MANIFEST_REL).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify(root: Path = REPO_ROOT) -> dict:
    """Compare the tree with the manifest. ``extra``: present or required, but not in the manifest."""
    sealed = json.loads((root / MANIFEST_REL).read_text(encoding="utf-8"))["files"]
    present = files_on_disk(root) | {f for f in {*EXTERNAL_FILES, *sealed} if (root / f).is_file()}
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
