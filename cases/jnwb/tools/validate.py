"""OCMA-N24 validator: check council outputs for jnwb dashboard units against the glossary and the repository.

Usage: python cases/jnwb/tools/validate.py <council.json> [...]
Citations resolve against $OCMA_REPO, which must name a jnwb checkout. Only jnwb/__init__.py is looked for, so
an installed copy passes too; the commit is printed, not checked.
Each file holds {"units": [{"unit": str|int, "scores": {key: float|null}, "evidence": {key: str}}]}, each unit once.
Checks: all 24 keys, values on the 7-point scale (null included), every non-null non-zero score outside the paper_ok set has evidence
naming at least one `path:line` whose file exists and has that line (paper_ok factors may cite the inventory row, but
must cite something).
Prints one line per problem and a summary; exit 0 when clean, 1 when any problem, 2 on unreadable input or no
jnwb checkout in $OCMA_REPO.
"""
import functools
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
    return Path.cwd()


ROOT = resolve_root()
KEYS = [
    "Dataset identified", "Public operation", "Signal class", "Units and axes", "Claim class", "Controls declared",
    "Explicit randomness", "Invariant breach",
    "Receipt committed", "Rerunnable", "Independent recomputation", "Quantitative match", "Preregistered", "Scored",
    "Replicated", "No target fitting",
    "Named target", "Schema-valid", "Build accepts", "Figures complete", "Publishable", "Cheap run",
    "Frozen functions", "Limitations stated",
]
PAPER_OK = {"Named target", "Publishable", "Cheap run", "Dataset identified"}
SCALE = (-1, -0.6, 0, 0.2, 0.6, 1)
CITE = re.compile(r"([A-Za-z0-9_./\-]+):(\d{1,18})(?!\d)")


def no_root():
    """2, with the reason on stderr, unless $OCMA_REPO names a jnwb checkout. Another tree would back citations it never saw."""
    repo = os.environ.get("OCMA_REPO")
    if repo and (Path(repo) / "jnwb" / "__init__.py").is_file():
        return 0
    print(f"OCMA_REPO must name a jnwb checkout, got {repo!r}", file=sys.stderr)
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
    records = data.get("units") if isinstance(data, dict) else None
    if not isinstance(records, list) or not records:
        raise ValueError("no non-empty 'units' list (not a council output)")
    seen = set()
    for i, r in enumerate(records, 1):
        if not isinstance(r, dict) or type(r.get("unit")) not in (int, str) or not isinstance(r.get("scores"), dict):
            raise ValueError(f"record {i} needs a valid 'unit' and an object 'scores'")
        evidence = r.get("evidence", {})
        if not isinstance(evidence, dict) or not all(isinstance(e, (str, type(None))) for e in evidence.values()):
            raise ValueError(f"unit {r['unit']}: 'evidence' must map factors to text")
        if r["unit"] in seen:
            raise ValueError(f"unit {r['unit']} is scored twice")
        seen.add(r["unit"])
    return records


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
    problems, units = [], 0
    for f in paths:
        try:
            records = read_records(f)
        except (OSError, ValueError) as e:
            print(f"unreadable {f}: {e}")
            return 2
        for u in records:
            units += 1
            tag = f"{Path(f).name} unit {u['unit']}"
            s, ev = u["scores"], u.get("evidence", {})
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
                elif v != 0 and not (ev.get(k) or "").strip():
                    problems.append(f"{tag}: {k!r}={v} without any evidence")
            for k in s:
                if k not in KEYS:
                    problems.append(f"{tag}: unknown key {k!r}")
    for line in problems:
        print(line)
    print(f"repo: {ROOT} (HEAD {repo_head(ROOT)})")
    print(f"validated {units} unit records in {len(paths)} files: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(no_root() or main(sys.argv[1:]))
