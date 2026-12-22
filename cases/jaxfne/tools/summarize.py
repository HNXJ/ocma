"""Summarize council files: per paper, the H1/H2/H3 means per rater and the spread of each factor.

Usage: python cases/jaxfne/tools/summarize.py <council.json> [...]
H1, H2, H3 and the action follow glossary.md (Derived scores, J24.1); `exists` reads data/inventory.json.
Prints one row per (paper, file) with H1 H2 H3 and the dashboard action, then per paper the factors whose
range across files exceeds 0.4, then how many uncited scores were set null. Exit 0, or 2 on unreadable input or when
$OCMA_REPO does not name the rated repository.
"""
import json
import sys
from pathlib import Path

from validate import KEYS, ROOT, bare_paper_ok, clean_scores, no_root, read_records, repo_head


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def groups(s):
    gap = s.get(KEYS[7])
    h1 = mean([s.get(k) for k in KEYS[0:7]] + ([gap] if gap is not None and gap < 0 else []))
    return {"H1": h1, "H2": mean([s.get(k) for k in KEYS[8:16]]), "H3": mean([s.get(k) for k in KEYS[16:24]])}


def ge(x, t):
    """x >= t for a mean of scale values: rounding takes away the last-bit error that would put an exact 0.6 below 0.6."""
    return x is not None and round(x, 9) >= t


def action(h, on_dashboard):
    if on_dashboard:
        return "exists"
    if ge(h["H2"], 0.6) and ge(h["H3"], 0.5):
        return "core-check"
    if ge(h["H1"], 0.6) and ge(h["H3"], 0.5):
        return "core-check (build)"
    if ge(h["H1"], 0.6):
        return "roadmap"
    return "study-list"


def fmt(x):
    return "  n/a" if x is None else f"{x:+.2f}"


def main(paths):
    inv = Path(__file__).resolve().parents[1] / "data" / "inventory.json"
    dash = {r["line"]: bool(r["dashboard"]) for r in json.loads(inv.read_text(encoding="utf-8"))}
    print(f"repo: {ROOT} (HEAD {repo_head(ROOT)})")
    by_paper, nulled = {}, 0
    for f in paths:
        try:
            records, bare_ok = read_records(f), bare_paper_ok(f)
            for p in records:
                clean, dropped = clean_scores(p["scores"], p.get("evidence", {}), bare_ok=bare_ok)
                by_paper.setdefault(p["line"], []).append((Path(f).name, clean))
                nulled += dropped
        except (OSError, ValueError) as e:
            print(f"unreadable {f}: {e}")
            return 2
    for line in sorted(by_paper):
        print(f"L{line}")
        for name, s in by_paper[line]:
            h = groups(s)
            print(f"  {name:12s} H1 {fmt(h['H1'])}  H2 {fmt(h['H2'])}  H3 {fmt(h['H3'])}  "
                  f"{action(h, dash.get(line, False))}")
        wide = []
        for k in KEYS:
            vals = [s.get(k) for _, s in by_paper[line] if s.get(k) is not None]
            if vals and max(vals) - min(vals) > 0.4:
                wide.append(f"{k} [{min(vals):+.1f},{max(vals):+.1f}]")
        print("  spread>0.4: " + ("; ".join(wide) if wide else "none"))
    print(f"uncited scores set null: {nulled}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(no_root() or main(sys.argv[1:]))
