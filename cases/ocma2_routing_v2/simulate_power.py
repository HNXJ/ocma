"""Power of the primary contrast and effect of the cap rule, by simulation from archived receipts. No model calls.

Each simulated run draws ``k_tasks`` tasks with replacement from the 108 archived ones, with the archived trials of the
arms of the design, so costs and defects keep their observed shape and both repetitions of a task stay together. Blocks
then start in order until the cap rule of the runner (``design.next_block_fits``) stops, and the analysis sees the
blocks that ran.

- ``b6_rates``: the arms as observed, where the single pass had the better rates by a little.
  ``no_quality_difference``: in a random half of the drawn tasks the two arms of the contrast swap passes and defects
  and keep their own costs, which makes their quality equal. ``b6_rates_reversed``: they swap them in every task, so
  the single pass is worse by the amount by which it looked better.
- ``cost_factor``: every cost multiplied by it, which leaves the cost ratio alone and can stop the run earlier.

``error_rate`` is the share of runs that end ``SUPPORTED`` when the single pass truly lets exactly ``delta_s1`` more
critical defects through: equal quality, plus missed critical defects of the single pass in tasks where neither arm
missed one, either in both repetitions of a task or in one repetition of twice as many tasks. It is given for the whole
grid and for the fewest blocks that allow a verdict.

``cap_rule`` compares the estimates of stopped runs with those of the same draws run to the end. ``trial_run`` asks how
often the cap of the trial stage pays for one and for two trial runs. The archived runs had a much larger ceiling for a
trial than this design; no archived trial of these arms cost as much as the new one.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
from cases.ocma2_routing_v2.analyze_v2 import cluster_rows
from cases.ocma2_routing_v2.build_v2_seal import B6_RECEIPTS_REL, REPO_ROOT, sha256
from cases.ocma2_routing_v2.design import DESIGN, canonical_sha256, next_block_fits, primary_arms
from cases.ocma2_routing_v2.run_v2 import TRIAL_TASK_IDS
from cases.ocma2_routing_v2.stats_audit import analyze_option1_cluster_contrasts

OUT_REL = "cases/ocma2_routing_v2/power_simulation.json"
QUALITY = ("l1_l2_pass", "escaped_defect_ids", "escaped_by_sev", "total_by_sev")
# Share of the drawn tasks in which the two arms swap their quality.
SWAPPED = {"b6_rates": 0.0, "no_quality_difference": 0.5, "b6_rates_reversed": 1.0}
# At the defect margin: in how many repetitions of a task the single pass misses the critical defect.
AT_DEFECT_MARGIN = {"excess_in_both_repetitions": 2, "excess_in_one_repetition": 1}
SCENARIOS = tuple((truth, factor) for truth in SWAPPED for factor in (1.0, 1.25))
ESTIMATES = ("log_e_ratio", "pass_diff", "s1_diff")
N_BOOT = 2000
N_PERM = 2000

_CACHE: list[dict] = []


def load_cells() -> dict[str, dict[str, list[dict]]]:
    cells: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for ln in (REPO_ROOT / B6_RECEIPTS_REL).read_text(encoding="utf-8").splitlines():
        r = json.loads(ln)
        if r["arm"] in DESIGN["arms"]:
            cells[r["task_id"]][r["arm"]].append({k: r[k] for k in (*QUALITY, "cost_usd", "cost_ledger")})
    return {t: dict(c) for t, c in sorted(cells.items())}


def _cells() -> dict:
    if not _CACHE:
        _CACHE.append(load_cells())
    return _CACHE[0]


def _no_critical_miss(cell: dict[str, list[dict]]) -> bool:
    return not any(r["escaped_by_sev"]["S1_critical"] for trials in cell.values() for r in trials)


def excess_probability(cells: dict, truth: str) -> float:
    """Chance that a drawn task without a missed critical defect gets one, so that the excess is ``delta_s1``."""
    free = sum(map(_no_critical_miss, cells.values())) / len(cells)
    return DESIGN["delta_s1"] * len(DESIGN["seeds"]) / AT_DEFECT_MARGIN[truth] / free


def draw(cells: dict, scenario: tuple[str, float], rng: random.Random) -> list[list[dict]]:
    """The blocks of one run, all ``k_tasks`` of them, in their order."""
    truth, factor = scenario
    a, b = primary_arms()
    excess = excess_probability(cells, truth) if truth in AT_DEFECT_MARGIN else 0.0
    blocks = []
    for i, task in enumerate(rng.choices(list(cells), k=DESIGN["k_tasks"])):
        swap = {a: b, b: a} if rng.random() < SWAPPED.get(truth, 0.5) else {}
        blocks.append([
            {**own, **{k: cells[task][swap.get(arm, arm)][s][k] for k in QUALITY}, "cost_usd": own["cost_usd"] * factor,
             "task_id": f"{i:03d}", "arm": arm, "seed": s}
            for arm in DESIGN["arms"] for s, own in enumerate(cells[task][arm])
        ])
        if excess and _no_critical_miss(cells[task]) and rng.random() < excess:
            for r in [r for r in blocks[-1] if r["arm"] == a][:AT_DEFECT_MARGIN[truth]]:
                r.update(l1_l2_pass=False, escaped_defect_ids=[*r["escaped_defect_ids"], "added"],
                         escaped_by_sev={**r["escaped_by_sev"], "S1_critical": 1})
    return blocks


def blocks_that_run(blocks: list[list[dict]]) -> int:
    """How many blocks start before the cap rule stops the run. It looks only at what earlier blocks cost."""
    spent = 0.0
    for n, block in enumerate(blocks):
        if not next_block_fits(DESIGN["stage_caps_usd"]["run"] - spent):
            return n
        spent += sum(r["cost_usd"] for r in block)
    return len(blocks)


def _rows(blocks: list[list[dict]]) -> dict[str, list[dict]]:
    return cluster_rows([r for block in blocks for r in block], DESIGN["arms"])


def estimates(rows: dict[str, list[dict]]) -> dict[str, float]:
    a, b = (rows[arm] for arm in primary_arms())

    def total(rs: list[dict], key: str) -> float:
        return sum(r[key] for r in rs)

    return {
        "log_e_ratio": math.log(total(b, "cost_mean") / total(b, "pass_mean") * total(a, "pass_mean") / total(a, "cost_mean")),
        "pass_diff": (total(a, "pass_mean") - total(b, "pass_mean")) / len(a),
        "s1_diff": total(a, "s1_esc_mean") / total(a, "s1_total") - total(b, "s1_esc_mean") / total(b, "s1_total"),
    }


def one_run(scenario: tuple[str, float], rep: int, k: int | None = None) -> dict:
    """One simulated run and its verdict; with ``k``, of a run that had only its first ``k`` blocks."""
    blocks = draw(_cells(), scenario, random.Random(f"{DESIGN['analysis_seed']}/{scenario}/{rep}"))[:k]
    n = blocks_that_run(blocks)
    res = analyze_option1_cluster_contrasts(
        _rows(blocks[:n]), contrasts=(("primary", *primary_arms()),), pass_noninf_margin=DESIGN["delta_p"],
        s1_safety_margin=DESIGN["delta_s1"], n_boot=N_BOOT, n_perm=N_PERM, seed=rep,
    )[0]
    return {"blocks": n, **{k: res[k] for k in ("verdict", "e_ratio_lower_one_sided", "pass_diff_lower_one_sided",
                                                "s1_diff_upper_one_sided")}}


def all_runs(pool, scenario: tuple[str, float], n_sim: int, k: int | None = None, cache: Path | None = None) -> list[dict]:
    """``one_run`` for each repetition. Those already in ``cache`` for this design are read, new ones added to it."""
    key = [*scenario, k, canonical_sha256([DESIGN, N_BOOT, N_PERM])]
    done = {}
    if cache and cache.is_file():
        for ln in cache.read_text(encoding="utf-8").splitlines():
            line = json.loads(ln)
            if line["key"] == key:
                done[line["rep"]] = line["run"]
    left = [rep for rep in range(n_sim) if rep not in done]
    for rep, run in zip(left, pool.map(partial(one_run, scenario, k=k), left, chunksize=5)):
        done[rep] = run
        if cache:
            with cache.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"key": key, "rep": rep, "run": run}) + "\n")
    return [done[rep] for rep in range(n_sim)]


def summarize(scenario: tuple[str, float], runs: list[dict]) -> dict:
    n = len(runs)
    supported = sum(r["verdict"] == "SUPPORTED" and r["blocks"] >= DESIGN["min_blocks"] for r in runs)

    def share(test) -> float:
        return round(sum(map(test, runs)) / n, 4)

    return {
        "truth": scenario[0], "cost_factor": scenario[1], "n_sim": n,
        "power_supported": round(supported / n, 4),
        "power_ci95_cp": clopper_pearson_ci(supported, n),
        "verdicts": dict(sorted(Counter(r["verdict"] for r in runs).items())),
        "share_efficiency_bound_met": share(lambda r: r["e_ratio_lower_one_sided"] > DESIGN["min_e_ratio"]),
        "share_pass_bound_met": share(lambda r: r["pass_diff_lower_one_sided"] >= -DESIGN["delta_p"]),
        "share_s1_bound_met": share(lambda r: r["s1_diff_upper_one_sided"] <= DESIGN["delta_s1"]),
    }


def error_rate(truth: str, k: int, runs: list[dict]) -> dict:
    n, supported = len(runs), sum(r["verdict"] == "SUPPORTED" for r in runs)
    return {"truth": truth, "blocks": k, "n_sim": n, "share_supported": round(supported / n, 4),
            "ci95_cp": clopper_pearson_ci(supported, n)}


def cap_rule(scenario: tuple[str, float], n_sim: int) -> dict:
    """Blocks that run, and the mean change of each estimate that stopping causes, beside the estimate's own spread."""
    counts, changes, full = [], defaultdict(list), defaultdict(list)
    for rep in range(n_sim):
        blocks = draw(_cells(), scenario, random.Random(f"cap/{DESIGN['analysis_seed']}/{scenario}/{rep}"))
        n = blocks_that_run(blocks)
        whole, stopped = estimates(_rows(blocks)), estimates(_rows(blocks[:n]))
        counts.append(n)
        for k in ESTIMATES:
            full[k].append(whole[k])
            changes[k].append(stopped[k] - whole[k])
    counts.sort()
    return {
        "truth": scenario[0], "cost_factor": scenario[1], "n_sim": n_sim,
        "blocks_mean": round(statistics.mean(counts), 1),
        "blocks_p05_p95": [counts[int(0.05 * n_sim)], counts[int(0.95 * n_sim)]],
        "share_complete": round(sum(c == DESIGN["k_tasks"] for c in counts) / n_sim, 4),
        "share_below_min_blocks": round(sum(c < DESIGN["min_blocks"] for c in counts) / n_sim, 4),
        **{k: {"mean_change": round(statistics.mean(changes[k]), 6),
               "mc_se": round(statistics.stdev(changes[k]) / math.sqrt(n_sim), 6),
               "sd_of_estimate": round(statistics.stdev(full[k]), 6)} for k in ESTIMATES},
    }


def trial_run(factor: float, n_sim: int) -> dict:
    """How often every trial of a first trial run starts, and of a second one paid from what the first left."""
    cells, rng = _cells(), random.Random(f"trial/{DESIGN['analysis_seed']}/{factor}")
    cap, ceiling = DESIGN["stage_caps_usd"]["trial"], DESIGN["trial_ceiling_usd"]
    complete, first_cost = [0, 0], []
    for _ in range(n_sim):
        spent, fits = 0.0, True
        for n in range(2):
            for task in rng.choices(list(cells), k=len(TRIAL_TASK_IDS)):
                for arm in DESIGN["arms"]:
                    fits = fits and ceiling <= cap - spent + 1e-9
                    spent += rng.choice(cells[task][arm])["cost_usd"] * factor if fits else 0.0
            complete[n] += fits
            if n == 0:
                first_cost.append(spent)
    return {"cost_factor": factor, "n_sim": n_sim, "cost_of_first_mean": round(statistics.mean(first_cost), 4),
            "share_first_complete": round(complete[0] / n_sim, 4), "share_second_complete": round(complete[1] / n_sim, 4)}


def repeat_correlation(cells: dict) -> dict:
    """Intraclass correlation (one-way) of the difference between the arms in the two repetitions of a task."""
    a, b = primary_arms()
    out = {"tasks": len(cells)}
    for name, value in (("s1_diff", lambda r: r["escaped_by_sev"]["S1_critical"]), ("pass_diff", lambda r: r["l1_l2_pass"])):
        pairs = [[value(x) - value(y) for x, y in zip(c[a], c[b], strict=True)] for c in cells.values()]
        grand = statistics.mean(d for p in pairs for d in p)
        between = 2 * sum((statistics.mean(p) - grand) ** 2 for p in pairs) / (len(pairs) - 1)
        within = sum((p[0] - p[1]) ** 2 / 2 for p in pairs) / len(pairs)
        out[name] = {"icc": round((between - within) / (between + within), 4), "tasks_with_a_difference": sum(map(any, pairs))}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n-sim", type=int, default=1000, help="analyses for each truth, at archived costs")
    ap.add_argument("--n-sim-cap", type=int, default=1000, help="runs for each scenario of the cap rule")
    ap.add_argument("--n-sim-error", type=int, default=1000, help="analyses for each state at the defect margin")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--cache", type=Path, help="file of finished runs, to go on after a stop (hours of computing in all); "
                    "start a new one after any change of the analysis")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / OUT_REL)
    args = ap.parse_args(argv)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        caps = list(pool.map(partial(cap_rule, n_sim=args.n_sim_cap), SCENARIOS))
        print(json.dumps(caps), flush=True)
        power = []
        for scenario in (s for s in SCENARIOS if s[1] == 1.0):
            power.append(summarize(scenario, all_runs(pool, scenario, args.n_sim, cache=args.cache)))
            print(json.dumps(power[-1]), flush=True)
        errors = []
        for truth in AT_DEFECT_MARGIN:
            for k in (DESIGN["min_blocks"], DESIGN["k_tasks"]):
                errors.append(error_rate(truth, k, all_runs(pool, (truth, 1.0), args.n_sim_error, k, args.cache)))
                print(json.dumps(errors[-1]), flush=True)
    out = {
        "what": f"simulated verdicts of {DESIGN['primary_contrast']} under the v2 analysis and cap rule",
        "input": {B6_RECEIPTS_REL: sha256(REPO_ROOT / B6_RECEIPTS_REL)},
        "design": {k: DESIGN[k] for k in ("k_tasks", "arms", "stage_caps_usd", "trial_ceiling_usd", "min_blocks",
                                          "delta_p", "delta_s1", "min_e_ratio")},
        "n_boot": N_BOOT, "n_perm": N_PERM, "seed": DESIGN["analysis_seed"],
        "repeat_correlation": repeat_correlation(_cells()),
        "trial_run": [trial_run(factor, 20 * args.n_sim_cap) for factor in (1.0, 1.25, 1.5)],
        "cap_rule": caps,
        "power": power,
        "error_rate": errors,
    }
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
