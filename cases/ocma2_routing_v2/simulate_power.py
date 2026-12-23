"""Power of the primary contrast, by simulation through the v2 analyzer. No model calls.

Trials are drawn from the archived B6 receipts of R_comp and D2*, so costs and defects keep their observed shape.

- ``new_tasks``: tasks are drawn with replacement, each with both arms and both repetitions (a new bank of
  similar tasks).
- ``same_tasks``: the 108 tasks stay, and each arm's two repetitions are drawn with replacement from its two
  archived ones (a re-run on this bank, if those two trials gave its true rates).

``b6_rates`` keeps the arms as observed. ``no_quality_difference`` makes the arms equal in passes and defects while
each keeps its own costs: ``new_tasks`` swaps the outcomes of the two arms in a random half of the drawn tasks,
``same_tasks`` draws both arms' outcomes from the four archived trials of the task.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
from cases.ocma2_routing_v2.analyze_v2 import cluster_rows
from cases.ocma2_routing_v2.build_v2_seal import B6_RECEIPTS_REL, DESIGN, REPO_ROOT, sha256
from cases.ocma2_routing_v2.stats_audit import OPTION_B_PRIMARY_CONTRASTS, analyze_option1_cluster_contrasts

OUT_REL = "cases/ocma2_routing_v2/power_simulation.json"
ARMS = ("R_comp", "D2*")
QUALITY = ("l1_l2_pass", "escaped_defect_ids", "escaped_by_sev", "total_by_sev")
SCENARIOS = tuple(
    (sampling, k, truth)
    for sampling, k in (("same_tasks", 108), ("new_tasks", 108), ("new_tasks", 216))
    for truth in ("no_quality_difference", "b6_rates")
)
N_BOOT = 2000
N_PERM = 2000


def load_cells() -> dict[str, dict[str, list[dict]]]:
    cells: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for ln in (REPO_ROOT / B6_RECEIPTS_REL).read_text(encoding="utf-8").splitlines():
        r = json.loads(ln)
        if r["arm"] in ARMS:
            cells[r["task_id"]][r["arm"]].append({k: r[k] for k in (*QUALITY, "cost_usd", "cost_ledger")})
    return {t: dict(c) for t, c in sorted(cells.items())}


def _with_quality(cost_from: dict, quality_from: dict) -> dict:
    return {**cost_from, **{k: quality_from[k] for k in QUALITY}}


def draw(cells: dict, scenario: tuple[str, int, str], rng: random.Random) -> list[dict]:
    """Receipts of one simulated run."""
    sampling, k, truth = scenario
    equal = truth == "no_quality_difference"
    tasks = list(cells) if sampling == "same_tasks" else rng.choices(list(cells), k=k)
    out = []
    for i, task in enumerate(tasks):
        cell = cells[task]
        swap = equal and rng.random() < 0.5
        for arm, other in (ARMS, ARMS[::-1]):
            for s, own in enumerate(cell[arm]):
                if sampling == "new_tasks":
                    trial = _with_quality(own, cell[other if swap else arm][s])
                elif equal:
                    trial = _with_quality(rng.choice(cell[arm]), rng.choice(cell[arm] + cell[other]))
                else:
                    trial = rng.choice(cell[arm])
                out.append({**trial, "task_id": f"{i:03d}", "arm": arm, "seed": s})
    return out


def one_run(scenario: tuple[str, int, str], rep: int) -> dict:
    rng = random.Random(f"{DESIGN['analysis_seed']}/{scenario}/{rep}")
    rows = cluster_rows(draw(_cells(), scenario, rng), list(ARMS))
    res = analyze_option1_cluster_contrasts(
        rows, contrasts=OPTION_B_PRIMARY_CONTRASTS, pass_noninf_margin=DESIGN["delta_p"],
        s1_safety_margin=DESIGN["delta_s1"], n_boot=N_BOOT, n_perm=N_PERM, seed=rep,
    )[0]
    return {k: res[k] for k in ("verdict", "e_ratio", "pass_diff", "s1_diff", "e_ratio_lower_one_sided",
                                "pass_diff_lower_one_sided", "s1_diff_upper_one_sided")}


_CACHE: list[dict] = []


def _cells() -> dict:
    if not _CACHE:
        _CACHE.append(load_cells())
    return _CACHE[0]


def summarize(scenario: tuple[str, int, str], runs: list[dict]) -> dict:
    n = len(runs)
    supported = sum(r["verdict"] == "SUPPORTED" for r in runs)

    def share(test) -> float:
        return round(sum(map(test, runs)) / n, 4)

    return {
        "sampling": scenario[0], "k_tasks": scenario[1], "truth": scenario[2], "n_sim": n,
        "power_supported": round(supported / n, 4),
        "power_ci95_cp": clopper_pearson_ci(supported, n),
        "verdicts": dict(sorted(Counter(r["verdict"] for r in runs).items())),
        "share_efficiency_bound_met": share(lambda r: r["e_ratio_lower_one_sided"] > DESIGN["min_e_ratio"]),
        "share_pass_bound_met": share(lambda r: r["pass_diff_lower_one_sided"] >= -DESIGN["delta_p"]),
        "share_s1_bound_met": share(lambda r: r["s1_diff_upper_one_sided"] <= DESIGN["delta_s1"]),
        **{f"{k}_mean_sd": [round(statistics.mean(r[k] for r in runs), 4), round(statistics.stdev(r[k] for r in runs), 4)]
           for k in ("e_ratio", "pass_diff", "s1_diff")},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n-sim", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / OUT_REL)
    args = ap.parse_args(argv)
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for scenario in SCENARIOS:
            runs = list(pool.map(partial(one_run, scenario), range(args.n_sim), chunksize=5))
            results.append(summarize(scenario, runs))
            print(json.dumps(results[-1]), flush=True)
    out = {
        "what": "simulated verdicts of the primary contrast R_comp vs D2* under the v2 analysis",
        "input": {B6_RECEIPTS_REL: sha256(REPO_ROOT / B6_RECEIPTS_REL)},
        "n_boot": N_BOOT, "n_perm": N_PERM, "seed": DESIGN["analysis_seed"],
        "scenarios": results,
    }
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
