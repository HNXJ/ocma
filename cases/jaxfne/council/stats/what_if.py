"""What two proposed rules would have changed in the archived councils. Exploratory; the archive is only read.

Usage: OCMA_REPO=<jaxfne at bd37c52a> python -B cases/jaxfne/council/stats/what_if.py [--out FILE]
`feedback_scope`: the second round re-asks only contested cells, and every other cell keeps its first-round score.
A cell (paper, factor) is contested when the first-round scores differ by more than 0.4 or when some raters give a
number and others null, judged on the scores as given, before the citation rule. A first-round score without a citation
that stays is therefore still set to null, even where the second round cited something.
`failed_comparison`: a -1 in factor 12 (a scored result that failed the paper's claim) becomes -0.6, as in
J24.2_PROPOSAL.md.
Alphas and actions are computed as in tools/agreement.py. Exit 0, 2 without $OCMA_REPO or on unreadable input.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

CASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CASE / "tools"))
from agreement import GROUPS, group_alpha, load  # noqa: E402
from summarize import action, groups  # noqa: E402
from validate import KEYS, no_root, read_records  # noqa: E402

COUNCILS = ("pilot", "full", "r2")
SPREAD = 0.4
FACTOR_12 = KEYS[11]


def contested(scores):
    """`scores`: one factor of one paper, one entry per rater, None where the rater said null."""
    nums = [s for s in scores if s is not None]
    return 0 < len(nums) < len(scores) or (bool(nums) and max(nums) - min(nums) > SPREAD + 1e-9)


def results(raters, lines, on_dashboard):
    """Alpha per hypothesis group and the action per paper."""
    actions = {}
    for line in lines:
        given = {k: [r[line][k] for r in raters if line in r and r[line][k] is not None] for k in KEYS}
        actions[line] = action(groups({k: statistics.median(v) if v else None for k, v in given.items()}), on_dashboard[line])
    alphas = {g: group_alpha(raters, lines, keys) for g, keys in GROUPS.items()}
    return {g: None if a is None else round(a, 3) for g, a in alphas.items()}, actions


def moved(before, after):
    return {str(line): [a, after[line]] for line, a in before.items() if a != after[line]}


def feedback_scope(raw, first, second, lines, on_dashboard):
    count = {"contested_cells": 0, "other_cells": 0, "contested_scores_changed": 0, "other_scores_changed": 0}
    kept = [{line: dict(scores) for line, scores in r.items()} for r in second]
    for line in lines:
        for k in KEYS:
            name = "contested" if contested([r[line].get(k) for r in raw["first"]]) else "other"
            count[f"{name}_cells"] += 1
            for i, (a, b) in enumerate(zip(raw["first"], raw["second"])):
                count[f"{name}_scores_changed"] += a[line].get(k) != b[line].get(k)
                if name == "other":
                    kept[i][line][k] = first[i][line][k]
    alpha, actions = results(second, lines, on_dashboard)
    alpha_kept, actions_kept = results(kept, lines, on_dashboard)
    return {**count, "alpha_as_run": alpha, "alpha_contested_only": alpha_kept, "actions_changed": moved(actions, actions_kept)}


def failed_comparison(second, lines, on_dashboard):
    reworded = [{line: {k: -0.6 if k == FACTOR_12 and v == -1 else v for k, v in s.items()} for line, s in r.items()}
                for r in second]
    hit = [line for r in second for line, s in r.items() if s[FACTOR_12] == -1]
    alpha, actions = results(second, lines, on_dashboard)
    alpha_new, actions_new = results(reworded, lines, on_dashboard)
    return {"scores": len(hit), "papers": len(set(hit)), "alpha_H2": [alpha["H2"], alpha_new["H2"]],
            "actions_changed": moved(actions, actions_new)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    out = ap.parse_args().out
    report = {}
    try:
        inventory = json.loads((CASE / "data" / "inventory.json").read_text(encoding="utf-8"))
        on_dashboard = {r["line"]: bool(r["dashboard"]) for r in inventory}
        for name in COUNCILS:
            files = {"first": sorted((CASE / "council" / name).glob("r?.json")),
                     "second": sorted((CASE / "council" / name).glob("r?.rev.json"))}
            raw = {k: [{p["line"]: p["scores"] for p in read_records(f)} for f in fs] for k, fs in files.items()}
            clean = {k: [load(f)[0] for f in fs] for k, fs in files.items()}
            lines = sorted(raw["first"][0])
            report[name] = {
                "papers": len(lines),
                "feedback_scope": feedback_scope(raw, clean["first"], clean["second"], lines, on_dashboard),
                "failed_comparison": failed_comparison(clean["second"], lines, on_dashboard)}
    except (OSError, ValueError) as e:
        print(f"unreadable: {e}")
        return 2
    text = json.dumps(report, indent=1) + "\n"
    if out:
        Path(out).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(no_root() or main())
