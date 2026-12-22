"""OCMA stage D: validate council outputs against the J24 glossary and the repository.

Usage: python cases/jaxfne/tools/validate.py <council.json> [...]
Citations resolve against $OCMA_REPO, which must name the rated repository.
Each file holds {"papers": [{"line": int, "scores": {key: float|null}, "evidence": {key: str}}]}, each line once.
Checks: all 24 keys, values on the 7-point scale (null included), every non-zero score has evidence naming at least one
`path:line` whose file exists and has that line (factors 17-21 may cite the paper instead, but must cite something; the
two archived files that predate this rule are exempt, and their bare scores are counted on stderr).
Prints one line per problem and a summary; exit 0 when clean, 1 when any problem, 2 on unreadable input or no $OCMA_REPO.
"""
import functools
import hashlib
import json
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
# sha256 of council/full/rA.json and rB.json, archived with 3 and 4 paper factors scored on no evidence. HN ruled
# (2026-12-22) that these stand and that every other council file must give some.
ARCHIVED = {"424c9a2a0bd78eb7261d545ac9da7ebbcdd2de0de8675aa2d8347ce3328c5d9d",
            "a70b5fcfb537773ffbc642b54388c9cbc375845d8fa352ee6220f7232f2f3409"}
SCALE = (-1, -0.6, 0, 0.2, 0.6, 1)
CITE = re.compile(r"([A-Za-z0-9_./\-]+):(\d{1,18})(?!\d)")


def no_root():
    """2, with the reason on stderr, unless $OCMA_REPO names a folder. Another tree would null every score it does not back."""
    repo = os.environ.get("OCMA_REPO")
    if repo and Path(repo).is_dir():
        return 0
    print(f"OCMA_REPO must name the rated repository, got {repo!r}", file=sys.stderr)
    return 2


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
    return v is None or (type(v) in (int, float) and v in SCALE)


def read_records(path):
    """The records of one council file. ValueError (or OSError) when their shape or a repeated id leaves nothing to judge."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    records = data.get("papers") if isinstance(data, dict) else None
    if not isinstance(records, list) or not records:
        raise ValueError("no non-empty 'papers' list (not a council output)")
    seen = set()
    for i, r in enumerate(records, 1):
        if not isinstance(r, dict) or type(r.get("line")) is not int or not isinstance(r.get("scores"), dict):
            raise ValueError(f"record {i} needs a valid 'line' and an object 'scores'")
        evidence = r.get("evidence", {})
        if not isinstance(evidence, dict) or not all(isinstance(e, (str, type(None))) for e in evidence.values()):
            raise ValueError(f"line {r['line']}: 'evidence' must map factors to text")
        if r["line"] in seen:
            raise ValueError(f"line {r['line']} is scored twice")
        seen.add(r["line"])
    return records


def bare_paper_ok(path):
    """Whether this council file may score factors 17-21 on no evidence: only the archived ones, whatever their line ends."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest() in ARCHIVED


def unsupported(k, v, text, cite_fn, bare_ok=False):
    """What a valid score lacks to stand on its evidence `text`, None if nothing."""
    if not v:  # null and 0 need no evidence
        return None
    if k not in PAPER_OK:
        return None if cite_fn(text) else "an existing path:line"
    return None if bare_ok or (text or "").strip() else "any evidence"


def clean_scores(scores, evidence, cite_fn=None, bare_ok=False):
    fn = cite_ok if cite_fn is None else cite_fn
    clean, dropped = {}, 0
    for k in KEYS:
        if k not in scores:
            raise ValueError(f"{k!r} is missing")
        v = scores[k]
        if not valid_score(v):
            raise ValueError(f"{k!r} out of scale: {v!r}")
        if unsupported(k, v, evidence.get(k), fn, bare_ok):
            v, dropped = None, dropped + 1
        clean[k] = v
    return clean, dropped


@functools.lru_cache(maxsize=None)
def _line_count(root, rel):
    """Lines of the file that `rel` names under `root`, 0 if none. A council cites the same files over and over."""
    p = _exact_file(root, rel)
    if p is None:
        return 0
    try:
        with p.open(encoding="utf-8", errors="ignore") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def cite_ok(text):
    return any(1 <= int(line) <= _line_count(ROOT, path) for path, line in CITE.findall(text or ""))


def main(paths):
    problems, papers, bare = [], 0, 0
    for f in paths:
        try:
            records, bare_ok = read_records(f), bare_paper_ok(f)
        except (OSError, ValueError) as e:
            print(f"unreadable {f}: {e}")
            return 2
        for p in records:
            papers += 1
            tag = f"{Path(f).name} L{p['line']}"
            s, ev = p["scores"], p.get("evidence", {})
            bare += bare_ok and sum(1 for k in PAPER_OK if s.get(k) and not (ev.get(k) or "").strip())
            for k in KEYS:
                if k not in s:
                    problems.append(f"{tag}: missing key {k!r}")
                    continue
                v = s[k]
                if v is None:
                    continue
                if not valid_score(v):
                    problems.append(f"{tag}: {k!r} out of scale: {v!r}")
                elif lack := unsupported(k, v, ev.get(k), cite_ok, bare_ok):
                    problems.append(f"{tag}: {k!r}={v} without {lack}")
            for k in s:
                if k not in KEYS:
                    problems.append(f"{tag}: unknown key {k!r}")
    for line in problems:
        print(line)
    if bare:
        print(f"{bare} score(s) on factors 17-21 give no evidence at all; archived, so not counted", file=sys.stderr)
    print(f"repo: {ROOT} (HEAD {repo_head(ROOT)})")
    print(f"validated {papers} paper records in {len(paths)} files: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(no_root() or main(sys.argv[1:]))
