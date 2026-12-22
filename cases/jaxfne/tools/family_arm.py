"""Round-1 alpha for two rater sets on the same rows: a reference set and one with a rater swapped.

Usage: python cases/jaxfne/tools/family_arm.py --ref rA.json rB.json rC.json --arm rA.json rB.json rG.json
       --lines lines.json [--draws 1000] [--seed 0] [--out FILE]
Citations resolve against $OCMA_REPO (validate.py). Uncited non-zero scores are set null (agreement.py load).
Each set gets alpha per group H1-H3 and its shuffled 95th percentile, with the rng seeded fresh per set, so the
reference set reproduces agreement.py's round-1 values. Also the mean |difference| per rater pair over units both
scored; n/a where one is undefined. Exit 0, 2 on missing or unreadable input, when no row is selected, or when $OCMA_REPO
does not name the rated repository.
"""
import argparse
import json
import random
import statistics
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from agreement import GROUPS, group_alpha, load, show  # noqa: E402
from validate import KEYS, no_root  # noqa: E402


def score_set(files, keep, draws, seed):
    rng = random.Random(seed)
    raters, dropped = zip(*(load(f, keep) for f in files))
    lines = sorted(set().union(*raters))
    res = {"raters": [Path(f).name for f in files], "papers": len(lines), "uncited_set_null": list(dropped)}
    for g, keys in GROUPS.items():
        obs = group_alpha(raters, lines, keys)
        null = []
        for _ in range(draws):
            perm = [rng.sample(range(len(lines)), len(lines)) for _ in raters]
            v = group_alpha(raters, lines, keys, perm)
            if v is not None:
                null.append(v)
        null.sort()
        p95 = null[int(0.95 * (len(null) - 1))] if null else None
        res[g] = {"alpha": obs, "shuffle_p95": p95, "above_p95": obs is not None and p95 is not None and obs > p95}
    pairs = {}
    for (i, a), (j, b) in combinations(enumerate(raters), 2):
        d = [abs(a[ln][k] - b[ln][k]) for ln in lines if ln in a and ln in b for k in KEYS
             if a[ln][k] is not None and b[ln][k] is not None]
        pairs[f"{res['raters'][i]}-{res['raters'][j]}"] = {"mean_abs_diff": statistics.fmean(d) if d else None,
                                                             "n": len(d)}
    res["pairs"] = pairs
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", nargs="+", required=True)
    ap.add_argument("--arm", nargs="+", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out")
    a = ap.parse_args()
    for f in [*a.ref, *a.arm, a.lines]:
        if not Path(f).exists():
            print(f"missing {f}")
            return 2
    try:
        keep = set(json.loads(Path(a.lines).read_text(encoding="utf-8")))
        report = {"seed": a.seed, "draws": a.draws,
                  "ref": score_set(a.ref, keep, a.draws, a.seed), "arm": score_set(a.arm, keep, a.draws, a.seed)}
    except (OSError, ValueError, TypeError) as e:
        print(f"unreadable: {e}")
        return 2
    if not report["ref"]["papers"] or not report["arm"]["papers"]:
        print("no row selected")
        return 2
    for g in GROUPS:
        r, m = report["ref"][g], report["arm"][g]
        report.setdefault("delta", {})[g] = None if r["alpha"] is None or m["alpha"] is None else m["alpha"] - r["alpha"]
        print(f"{g}: ref {show(r['alpha'])} (p95 {show(r['shuffle_p95'])})  arm {show(m['alpha'])} "
              f"(p95 {show(m['shuffle_p95'])})  delta {show(report['delta'][g], '+.3f')}")
    for name in ("ref", "arm"):
        for p, v in report[name]["pairs"].items():
            print(f"{name} {p}: mean |diff| {show(v['mean_abs_diff'])} (n {v['n']})")
        print(f"{name} uncited set null: {report[name]['uncited_set_null']}")
    if a.out:
        Path(a.out).write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(no_root() or main())
