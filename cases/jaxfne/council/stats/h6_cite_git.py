"""Resolve validate.cite_ok citations against git objects at a commit, without a checkout.

install(ag, va, rev) replaces cite_ok in the agreement module (the name load() calls) and in validate. The
replacement mirrors validate.cite_ok: a CITE match path:line is valid when the path is a file at the commit and
1 <= line <= n, where n counts lines the way open(encoding="utf-8", errors="ignore") iterates them (text mode,
universal newlines). use(rev) switches the commit and clears the cache. Blobs are read lazily through one
persistent `git cat-file --batch` process. Read-only: no repo file is written.
"""
import io
import os
import posixpath
import subprocess
from pathlib import Path

DEFAULT_REPOS = ()


def resolve_repo(env=None):
    src = os.environ if env is None else env
    configured = src.get("OCMA_REPO")
    if configured:
        return configured
    for candidate in DEFAULT_REPOS:
        if Path(candidate).is_dir():
            return candidate
    return DEFAULT_REPOS[0] if DEFAULT_REPOS else "."


REPO = resolve_repo()

_proc = None
_proc_repo = None
_cache = {}
_state = {"commit": None, "paths": set()}


def _git(args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def _batch():
    global _proc, _proc_repo
    if _proc is not None and _proc_repo != REPO:
        if _proc.poll() is None:
            _proc.terminate()
            _proc.wait(timeout=5)
        for stream in (getattr(_proc, "stdin", None), getattr(_proc, "stdout", None)):
            if stream is not None:
                stream.close()
        _proc = None
        _proc_repo = None
    if _proc is None:
        _proc = subprocess.Popen(["git", "-C", REPO, "cat-file", "--batch"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        _proc_repo = REPO
    return _proc


def _blob(commit, path):
    p = _batch()
    p.stdin.write(f"{commit}:{path}\n".encode("utf-8"))
    p.stdin.flush()
    header = p.stdout.readline().decode("utf-8").split()
    if len(header) < 2 or header[1] == "missing" or header[-1] == "missing":
        raise RuntimeError(f"cat-file: no blob {commit}:{path}: {header}")
    size = int(header[2])
    data = p.stdout.read(size)
    p.stdout.read(1)  # newline after content
    return data


def _line_count(data):
    # same iteration as open(path, encoding="utf-8", errors="ignore") in validate.cite_ok
    return sum(1 for _ in io.TextIOWrapper(io.BytesIO(data), encoding="utf-8", errors="ignore", newline=None))


def use(rev):
    commit = _git(["rev-parse", "--verify", f"{rev}^{{commit}}"]).decode("utf-8").strip()
    paths = {p.decode("utf-8") for p in _git(["ls-tree", "-r", "-z", "--name-only", commit]).split(b"\0") if p}
    _state.update(commit=commit, paths=paths)
    _cache.clear()
    return commit, len(paths)


def _norm(path):
    q = posixpath.normpath(path)
    if q.startswith("/") or q == ".." or q.startswith("../"):
        return None
    return q


def _count(q):
    if q not in _cache:
        _cache[q] = _line_count(_blob(_state["commit"], q))
    return _cache[q]


def cite_ok_git(text):
    import validate as va
    for path, line in va.CITE.findall(text or ""):
        q = _norm(path)
        if q is None or q not in _state["paths"]:
            continue
        if 1 <= int(line) <= _count(q):
            return True
    return False


def install(ag, va, rev):
    assert va.__name__ == "validate"
    ag.cite_ok = cite_ok_git
    va.cite_ok = cite_ok_git
    return use(rev)
