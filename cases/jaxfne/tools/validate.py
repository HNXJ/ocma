"""OCMA stage D: validate council outputs against the J24 glossary and the repository.

Usage: python cases/jaxfne/tools/validate.py <council.json> [...]
Citations resolve against $OCMA_REPO (set $OCMA_REPO).
Each file holds {"papers": [{"line": int, "scores": {key: float|null}, "evidence": {key: str}}]}.
Checks: all 24 keys, values in [-1, 1] or null, every non-zero score has evidence naming at least one
`path:line` whose file exists and has that line (factors 17-21 may cite the paper instead).
Prints one line per problem and a summary; exit 0 when clean, 1 when any problem, 2 on unreadable input.
"""
import json
import math
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_REPOS = ()


def resolve_root(env=None):
    src = os.environ if env is None else env
    configured = src.get("OCMA_REPO")
    if configured:
        return Path(configured).resolve()
    for candidate in DEFAULT_REPOS:
        p = Path(candidate)
        if p.is_dir():
            return p.resolve()
    return Path(DEFAULT_REPOS[0]) if DEFAULT_REPOS else Path.cwd()


ROOT = resolve_root()
KEYS = [
    "Emitter class", "Synapse kinetics", "Plasticity rule", "Network topology", "Drive protocol",
    "Observable readout", "Parameters transcribed", "Core gap",
    "Value pinned", "Regime reproduced", "Panel remade", "Quantitative match", "Preregistered", "Scored",
    "Oracle comparison", "No target fitting",
    "Named target", "Estimand from core", "Criterion from paper", "Oracle available", "Cheap run",
    "Scorer exists", "Publishable", "Core-check fit",
]
PAPER_OK = {"Named target", "Estimand from core", "Criterion from paper", "Oracle available", "Cheap run"}
CITE = re.compile(r"([A-Za-z0-9_./\-]+\.[A-Za-z0-9]+):(\d+)")


def repo_head(root=None):
    target = ROOT if root is None else Path(root)
    try:
        res = subprocess.run(["git", "-C", str(target), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True)
        return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"
    except OSError:
        return "unknown"


def _exact_file(root, rel):
    q = posixpath.normpath(rel)
    if q.startswith("/") or q in (".", "..") or q.startswith("../"):
        return None
    base = Path(root).resolve()
    cur = base
    for part in q.split("/"):
        if part in ("", "."):
            continue
        if not cur.is_dir():
            return None
        try:
            names = {e.name for e in cur.iterdir()}
        except OSError:
            return None
        if part not in names:
            return None
        cur = cur / part
    try:
        cur.resolve().relative_to(base)
    except (OSError, ValueError):
        return None
    return cur if cur.is_file() else None


def valid_score(v):
    return (v is None or
            (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and -1 <= v <= 1))


def clean_scores(scores, evidence, cite_fn=None):
    fn = cite_ok if cite_fn is None else cite_fn
    clean, dropped = {}, 0
    for k in KEYS:
        v = scores.get(k)
        if not valid_score(v):
            raise ValueError(f"{k!r} out of scale: {v!r}")
        if v is not None and v != 0 and k not in PAPER_OK and not fn(evidence.get(k)):
            v, dropped = None, dropped + 1
        clean[k] = v
    return clean, dropped


def cite_ok(text):
    for path, line in CITE.findall(text or ""):
        p = _exact_file(ROOT, path)
        if p is not None:
            try:
                n = sum(1 for _ in p.open(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
            if 1 <= int(line) <= n:
                return True
    return False


def main(paths):
    problems, papers = [], 0
    for f in paths:
        try:
            data = json.loads(Path(f).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"unreadable {f}: {e}")
            return 2
        if not isinstance(data, dict) or not isinstance(data.get("papers"), list) or not data["papers"]:
            print(f"unreadable {f}: no non-empty 'papers' list (not a council output)")
            return 2
        for p in data["papers"]:
            papers += 1
            tag = f"{Path(f).name} L{p.get('line')}"
            s, ev = p.get("scores", {}), p.get("evidence", {})
            for k in KEYS:
                if k not in s:
                    problems.append(f"{tag}: missing key {k!r}")
                    continue
                v = s[k]
                if v is None:
                    continue
                if not valid_score(v):
                    problems.append(f"{tag}: {k!r} out of scale: {v!r}")
                elif v != 0 and k not in PAPER_OK and not cite_ok(ev.get(k)):
                    problems.append(f"{tag}: {k!r}={v} without an existing path:line")
            for k in s:
                if k not in KEYS:
                    problems.append(f"{tag}: unknown key {k!r}")
    for line in problems:
        print(line)
    print(f"repo: {ROOT} (HEAD {repo_head(ROOT)})")
    print(f"validated {papers} paper records in {len(paths)} files: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))
