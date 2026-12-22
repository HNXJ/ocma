"""OCMA stages F-G input: Krippendorff alpha per hypothesis group vs a shuffled baseline, and the consensus table.

Usage: python cases/jaxfne/tools/agreement.py cases/jaxfne/council/full [--draws 1000] [--seed 0] [--out DIR]
Writes {agreement,consensus}.json to --out (default ../council/, the files jaxfne's dashboard copies);
optional --lines FILE (JSON list of reference lines) restricts every rater file to those rows.
Reads r?.json (round 1) and r?.rev.json (feedback round). A score that fails validate.py's citation rule is set
to null before anything is computed (counted in the output). Alpha: interval metric over units (paper, factor),
raters as coders, missing = null. Baseline: each rater's paper labels permuted independently (factor kept),
`--draws` times; reported as the 95th percentile. Consensus: per factor the median of the valid feedback-round
scores; groups and action as in glossary.md (J24.1) via summarize.py.
An alpha is null, printed n/a, where no pair of scores differs or none can be compared.
Exit 0, 2 on missing or unreadable input or when $OCMA_REPO does not name the rated repository; 2 writes nothing.
"""
import argparse
import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from summarize import action, groups  # noqa: E402
from validate import KEYS, ROOT, bare_paper_ok, cite_ok, clean_scores, no_root, read_records, repo_head  # noqa: E402

GROUPS = {"H1": KEYS[0:8], "H2": KEYS[8:16], "H3": KEYS[16:24]}


def load(path, keep=None):
    """{line: {key: value or None}} with uncited non-zero scores set to None and scale enforced; also dropped count.
    keep: optional set of lines; other rows are skipped before validation."""
    out, dropped, bare_ok = {}, 0, bare_paper_ok(path)
    for p in read_records(path):
        if keep is not None and p["line"] not in keep:
            continue
        clean, d = clean_scores(p["scores"], p.get("evidence", {}), cite_fn=cite_ok, bare_ok=bare_ok)
        out[p["line"]] = clean
        dropped += d
    return out, dropped


def alpha(matrix):
    """Krippendorff alpha, interval metric. matrix: list of units, each a list of values (None = missing)."""
    units = [[v for v in u if v is not None] for u in matrix]
    units = [u for u in units if len(u) >= 2]
    n = sum(len(u) for u in units)
    if n < 2:
        return None
    # sum over ordered pairs i != j of (a_i - a_j)^2 = 2 (m * sum a^2 - (sum a)^2)
    def pairsq(xs):
        return 2 * (len(xs) * sum(x * x for x in xs) - sum(xs) ** 2)
    do = sum(pairsq(u) / (len(u) - 1) for u in units) / n
    vals = [v for u in units for v in u]
    if min(vals) == max(vals):  # nothing to disagree about; pairsq need not cancel to exactly 0 here
        return None
    return 1 - do / (pairsq(vals) / (n * (n - 1)))


def show(x, spec=".3f"):
    return "n/a" if x is None else format(x, spec)


def group_alpha(raters, lines, keys, perm=None):
    m = []
    for line_i, line in enumerate(lines):
        for k in keys:
            row = []
            for r_i, r in enumerate(raters):
                src = lines[perm[r_i][line_i]] if perm else line
                row.append(r.get(src, {}).get(k))
            m.append(row)
    return alpha(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(HERE.parent / "council"))
    ap.add_argument("--lines")
    a = ap.parse_args()
    d, out = Path(a.dir), Path(a.out)
    rounds = {"round1": sorted(d.glob("r?.json")), "feedback": sorted(d.glob("r?.rev.json"))}
    if not rounds["round1"] or not rounds["feedback"]:
        print("missing r?.json or r?.rev.json")
        return 2
    inv = {r["line"]: r for r in json.loads((HERE.parent / "data" / "inventory.json").read_text(encoding="utf-8"))}
    try:
        keep = set(json.loads(Path(a.lines).read_text(encoding="utf-8"))) if a.lines else None
        read = {name: [load(f, keep) for f in files] for name, files in rounds.items()}
    except (OSError, ValueError, TypeError) as e:
        print(f"unreadable: {e}")
        return 2
    for name, loads in read.items():
        lines = set().union(*(scores for scores, _ in loads))
        if not lines or not lines <= inv.keys():
            print(f"{name}: no row selected" if not lines else f"{name}: not in the inventory: {sorted(lines - inv.keys())}")
            return 2
    rng = random.Random(a.seed)
    print(f"repo: {ROOT} (HEAD {repo_head(ROOT)})")
    report = {"seed": a.seed, "draws": a.draws, "rounds": {}}
    loaded = {}
    for name, files in rounds.items():
        raters, dropped = zip(*read[name])
        loaded[name] = raters
        lines = sorted(set().union(*raters))
        res = {"raters": [f.name for f in files], "papers": len(lines), "uncited_set_null": sum(dropped)}
        for g, keys in GROUPS.items():
            obs = group_alpha(raters, lines, keys)
            null = []
            for _ in range(a.draws):
                perm = [rng.sample(range(len(lines)), len(lines)) for _ in raters]
                v = group_alpha(raters, lines, keys, perm)
                if v is not None:
                    null.append(v)
            null.sort()
            p95 = null[int(0.95 * (len(null) - 1))] if null else None
            res[g] = {"alpha": obs, "shuffle_p95": p95, "shuffle_mean": statistics.fmean(null) if null else None,
                      "above_p95": obs is not None and p95 is not None and obs > p95}
            print(f"{name:8s} {g}: alpha {show(obs)}  shuffle p95 {show(p95)}  mean {show(res[g]['shuffle_mean'])}")
        print(f"{name:8s} uncited scores set null: {sum(dropped)}")
        report["rounds"][name] = res
    out.mkdir(parents=True, exist_ok=True)
    (out / "agreement.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")

    raters = loaded["feedback"]
    cons = []
    for line in sorted(set().union(*raters)):
        med = {}
        for k in KEYS:
            vals = [r[line][k] for r in raters if line in r and r[line][k] is not None]
            med[k] = statistics.median(vals) if vals else None
        h = groups(med)
        cons.append({"line": line, "first_author": inv[line]["first_author"], "year": inv[line]["year"],
                     "section": inv[line]["section"], "on_dashboard": bool(inv[line]["dashboard"]),
                     **{g: (round(v, 3) if v is not None else None) for g, v in h.items()},
                     "action": action(h, bool(inv[line]["dashboard"])), "scores": med})
    (out / "consensus.json").write_text(json.dumps(cons, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {}
    for c in cons:
        counts[c["action"]] = counts.get(c["action"], 0) + 1
    print("consensus actions:", counts)
    return 0


if __name__ == "__main__":
    sys.exit(no_root() or main())
