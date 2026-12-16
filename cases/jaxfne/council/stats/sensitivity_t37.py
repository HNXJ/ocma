"""T-37 A2-A4: sensitivity of the J24.1 council to citation nulling, consensus thresholds, and -1 cells.
usage: OCMA_REPO=<jaxfne@bd37c52a> python -B council/stats/sensitivity_t37.py . (from cases/jaxfne)
Control: the published condition must give round-1 alpha 0.844/0.880/0.815 and actions 16/1/1/2/68.
Reads council/full/r?.json and r?.rev.json; reuses tools/agreement.py, summarize.py, validate.py unchanged."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

case = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(case / "tools"))
import agreement as ag  # noqa: E402
from summarize import groups, mean  # noqa: E402
from validate import KEYS  # noqa: E402

full = case / "council" / "full"
inv = {r["line"]: r for r in json.loads((case / "data" / "inventory.json").read_text(encoding="utf-8"))}
r1 = sorted(full.glob("r?.json"))
fb = sorted(full.glob("r?.rev.json"))


def load_raw(path):
    return {p["line"]: {k: p["scores"].get(k) for k in KEYS} for p in json.loads(Path(path).read_text(encoding="utf-8"))["papers"]}


def act(h, dash, t_h2=0.6, t_h3=0.5, t_h1=0.6):
    ge = lambda x, t: x is not None and x >= t  # noqa: E731
    if dash:
        return "exists"
    if ge(h["H2"], t_h2) and ge(h["H3"], t_h3):
        return "core-check"
    if ge(h["H1"], t_h1) and ge(h["H3"], t_h3):
        return "core-check (build)"
    if ge(h["H1"], t_h1):
        return "roadmap"
    return "study-list"


def consensus(raters):
    out = {}
    for line in sorted(set().union(*raters)):
        med = {}
        for k in KEYS:
            vals = [r[line][k] for r in raters if line in r and r[line][k] is not None]
            med[k] = statistics.median(vals) if vals else None
        out[line] = groups(med)
    return out


def alphas(raters):
    lines = sorted(set().union(*raters))
    return {g: round(ag.group_alpha(raters, lines, keys), 4) for g, keys in ag.GROUPS.items()}


cond = {}
for name, loader in (("nulled (published)", lambda f: ag.load(f)[0]), ("kept (uncited retained)", load_raw)):
    R1 = [loader(f) for f in r1]
    FB = [loader(f) for f in fb]
    cons = consensus(FB)
    acts = {l: act(h, bool(inv[l]["dashboard"])) for l, h in cons.items()}
    gm = {g: round(mean([h[g] for h in cons.values()]), 4) for g in ("H1", "H2", "H3")}
    cond[name] = (cons, acts)
    print(f"== {name}: rows {len(cons)}")
    print("  round-1 alpha", alphas(R1), " feedback alpha", alphas(FB))
    print("  consensus group means over rows", gm)
    print("  actions", dict(sorted(Counter(acts.values()).items())))
a0, a1 = cond["nulled (published)"][1], cond["kept (uncited retained)"][1]
ch = [(l, a0[l], a1[l]) for l in a0 if a0[l] != a1[l]]
print("A2 rows whose action changes when uncited scores are kept:", len(ch), ch)
c0, c1 = cond["nulled (published)"][0], cond["kept (uncited retained)"][0]
for g in ("H1", "H2", "H3"):
    d = [c1[l][g] - c0[l][g] for l in c0 if c0[l][g] is not None and c1[l][g] is not None]
    nz = [x for x in d if abs(x) > 1e-12]
    print(f"  {g}: rows with changed consensus score {len(nz)}; max |diff| {max(map(abs, d)) if d else 0:.3f}")

print("A3 threshold sensitivity (published nulling; all thresholds shifted by delta)")
cons0 = cond["nulled (published)"][0]
for dl in (-0.1, -0.05, 0.05, 0.1):
    a = {l: act(h, bool(inv[l]["dashboard"]), 0.6 + dl, 0.5 + dl, 0.6 + dl) for l, h in cons0.items()}
    n = sum(a[l] != a0[l] for l in a)
    print(f"  delta {dl:+.2f}: changed {n}/{len(a)}  actions {dict(sorted(Counter(a.values()).items()))}")

print("A4 cells scored -1 (raw files), by factor")
for label, files in (("round 1", r1), ("feedback", fb)):
    cnt, tot = Counter(), 0
    for f in files:
        for s in load_raw(f).values():
            for i, k in enumerate(KEYS, 1):
                if s[k] == -1:
                    cnt[f"{i}:{k}"] += 1
                    tot += 1
    print(f"  {label}: total {tot}; {dict(cnt)}")
med_neg = Counter()
FBn = [ag.load(f)[0] for f in fb]
for line in sorted(set().union(*FBn)):
    for i, k in enumerate(KEYS, 1):
        vals = [r[line][k] for r in FBn if line in r and r[line][k] is not None]
        if vals and statistics.median(vals) == -1:
            med_neg[f"{i}:{k}"] += 1
print("  consensus medians at -1, by factor:", dict(med_neg))
