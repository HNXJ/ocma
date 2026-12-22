"""Check an OCMA subject config (configs/ocma-<subject>.json).

Usage: python tools/check_config.py <config.json> [...]
Exit codes: 0 every config is clean, 1 a config has a problem (one line each), 2 usage error.
Paths in the config are relative to the ocma repository root (the parent of tools/).
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("id", "subject", "subject_repo", "subject_branch", "keeper", "executor", "case",
            "ontology", "prompt", "validator", "round", "agreement", "modes",
            "tooling_outside_rated_tree", "round_record")
ROUND_MIN, ROUND_MAX = 8, 16
MODES = ("rate", "work")
MODEL = re.compile(r"claude-(?:haiku|sonnet|opus|fable)-[0-9]+(?:-[0-9]+)*")  # the families method/council.js can run


def _is_count(n: object, top: object) -> bool:
    return type(n) is int and type(top) is int and 1 <= n <= top


def _resolves(rel: object, exists=Path.is_file) -> bool:
    """`rel` names something inside the repository, not the repository itself or a path that leaves it."""
    if not isinstance(rel, str) or not rel.strip() or "\0" in rel:
        return False
    path = (ROOT / rel).resolve()
    return path != ROOT and path.is_relative_to(ROOT) and exists(path)


def problems(path: Path) -> list[str]:
    try:
        c = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"unreadable: {e}"]
    if not isinstance(c, dict):
        return ["config must be a JSON object"]
    out = [f"missing key {k}" for k in REQUIRED if k not in c]
    if out:
        return out
    bad = [k for k in ("round", "ontology", "agreement", "modes") if not isinstance(c[k], dict)]
    if "runner" in c and not isinstance(c["runner"], dict):
        bad.append("runner")
    if bad:
        return [f"{k} must be an object" for k in bad]
    if c["id"] != f"ocma-{c['subject']}" or path.stem != c["id"]:
        out.append(f"id {c['id']!r} must be ocma-<subject> and match the file name {path.stem!r}")
    r = c["round"]
    lo, hi = r.get("agents_min"), r.get("agents_max")
    if not (type(lo) is int and type(hi) is int and ROUND_MIN <= lo <= hi <= ROUND_MAX):
        out.append(f"round agents {lo}..{hi} outside {ROUND_MIN}..{ROUND_MAX} or min > max")
    if not MODEL.fullmatch(str(r.get("model"))):
        out.append(f"round model {r.get('model')!r} is not a pinned model id")
    for block, k in (("round", "effort"), ("ontology", "version")):
        if not isinstance(c[block].get(k), str) or not c[block][k].strip():
            out.append(f"{block}.{k} must be a non-empty string")
    for k in ("core", "glossary"):
        if not _resolves(c["ontology"].get(k)):
            out.append(f"ontology.{k} {c['ontology'].get(k)!r} does not resolve")
    if not _resolves(c["case"], Path.is_dir):
        out.append(f"case {c['case']!r} does not resolve")
    for k in ("prompt", "validator"):
        if c[k] is None:
            continue
        if not isinstance(c[k], str) or not c[k].split():
            out.append(f"{k} must be a non-empty string or null")
        elif not _resolves(c[k].split()[0], Path.exists):
            out.append(f"{k} {c[k]!r} does not resolve")
    if c["ontology"].get("frozen") and (c["prompt"] is None or c["validator"] is None):
        out.append("a frozen ontology needs a prompt and a validator")
    missing = [m for m in MODES if m not in c["modes"]]
    if missing:
        out.append(f"modes missing {missing}")
    out += [f"modes.{m} must be an object" for m in MODES if not isinstance(c["modes"].get(m, {}), dict)]
    if isinstance(c["modes"].get("work"), dict) and not _is_count(peers := c["modes"]["work"].get("peer_scorers"), hi):
        out.append(f"modes.work.peer_scorers {peers!r} outside 1..round.agents_max")
    for k, least in (("shuffles", 1000), ("feedback_spread", 0)):
        v = c["agreement"].get(k)
        if type(v) not in (int, float) or not least <= v < math.inf:
            out.append(f"agreement.{k} below {least} or not a number")
    if "feedback_scope" in c["agreement"] and c["agreement"]["feedback_scope"] != "contested":
        out.append(f"agreement.feedback_scope {c['agreement']['feedback_scope']!r} must be 'contested' or absent")
    if c["tooling_outside_rated_tree"] is not True:
        out.append("tooling must sit outside the rated tree (case 1 method finding)")
    if "runner" in c:
        out += runner_problems(c["runner"], hi)
    return out


def runner_problems(r: dict, agents_max) -> list[str]:
    """Optional `runner` block read by method/council.js: factor keys, groups, packet sizes, rated tree."""
    out = []
    keys = r.get("keys") or []
    if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
        out.append("runner.keys must be a list of strings")
        keys = []
    elif not keys or len(set(keys)) != len(keys):
        out.append("runner.keys empty or duplicated")
    groups = r.get("groups", {})
    if not isinstance(groups, dict) or not all(
            isinstance(g, list) and len(g) == 2 and all(isinstance(i, int) and not isinstance(i, bool) for i in g) and g[0] <= g[1]
            for g in groups.values()):
        out.append("runner.groups must map each group to a [lo, hi] list")
    else:
        spans = sorted(groups.values())
        starts, ends = [lo for lo, _ in spans] + [len(keys) + 1], [0] + [hi for _, hi in spans]
        if any(lo != hi + 1 for lo, hi in zip(starts, ends)):
            out.append(f"runner.groups do not cover factors 1..{len(keys)} exactly once")
    paper_ok = r.get("paper_ok", [])
    if not isinstance(paper_ok, list) or not all(isinstance(x, str) for x in paper_ok):
        out.append("runner.paper_ok must be a list of strings")
    elif not set(paper_ok) <= set(keys):
        out.append("runner.paper_ok names a factor outside runner.keys")
    if not _is_count(n := r.get("raters_per_unit"), agents_max):
        out.append(f"runner.raters_per_unit {n!r} outside 1..round.agents_max")
    upp = r.get("units_per_packet")
    if not (isinstance(upp, int) and not isinstance(upp, bool) and upp >= 1):
        out.append("runner.units_per_packet must be a positive integer")
    for k in ("rated_tree", "excluded"):
        if not isinstance(r.get(k), list) or not all(isinstance(x, str) for x in r[k]):
            out.append(f"runner.{k} must be a list of paths")
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip().splitlines()[2])
        return 2
    bad = 0
    for a in argv:
        ps = problems(Path(a))
        bad += bool(ps)
        print(f"{a}: {'clean' if not ps else 'PROBLEMS'}")
        for p in ps:
            print(f"  - {p}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
