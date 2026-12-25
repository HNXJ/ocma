"""The design of the OCMA-2 v2 run: the only place where its task count, arms, caps and stopping rules are set.

The runner, analyzer, bank check, qualifier, seal and simulation all read ``DESIGN``. ``PREREGISTRATION.md`` holds the
table that ``python -m cases.ocma2_routing_v2.design`` prints; a test compares the two.
"""
from __future__ import annotations

import hashlib
import json
import random

DESIGN = {
    "label": "OCMA-2 v2: confirmatory run on new tasks",
    "k_tasks": 252,
    "strata": ["bugfix_redfirst", "drift_repair", "invariant_check"],
    "regimes": {
        "simple": "one source module and no document",
        "coupled": "two source modules, or one and a document",
        "deep": "three source modules",
    },
    "planted_defects": ["S1_critical", "S2_major", "S3_minor"],
    "arms": ["A2", "D2*"],
    "seeds": [0, 1],
    "model": "claude-haiku-5-5",
    "primary_contrast": "A2 vs D2*",
    "alpha_one_sided": 0.05,
    "delta_p": 0.08,
    "delta_s1": 0.03,
    "min_e_ratio": 1.10,
    "n_boot": 10000,
    "n_perm": 10000,
    "analysis_seed": 20261223,
    "order_seed": 20261224,
    "min_blocks": 108,
    "total_cap_usd": 10.56,
    "stage_caps_usd": {"run": 7.36, "qualification": 3.00, "trial": 0.20},
    "trial_ceiling_usd": 0.12,
    "batch_ceiling_usd": 0.16,
    "overshoot_allowance_usd": 0.02,
    "stop_after_unknown_costs_in_a_row": 3,
    "workers": 10,
    "qualification_model": "claude-sonnet-5-5",
    "qualification_batch": 12,
    "qualification_batch_chars": 24000,
    "qualification_workers": 3,
    "blinded_trial_audit": False,
}

MEANING = {
    "label": "Label",
    "k_tasks": "New tasks, equally many for each stratum and regime",
    "strata": "Strata",
    "regimes": "Regimes, by the files of the task",
    "planted_defects": "Planted defects of each task, one of each severity",
    "arms": "Arms",
    "seeds": "Repetitions of each task and arm",
    "model": "Model of every arm and audit",
    "primary_contrast": "Only confirmatory contrast",
    "alpha_one_sided": "One-sided level",
    "delta_p": "Margin, pass-rate difference",
    "delta_s1": "Margin, excess of escaped critical defects",
    "min_e_ratio": "Cost-per-pass ratio to exceed",
    "n_boot": "Bootstrap resamples",
    "n_perm": "Permutations",
    "analysis_seed": "Analysis seed",
    "order_seed": "Seed of the task order",
    "min_blocks": "Fewest complete task blocks for a verdict",
    "total_cap_usd": "Cap on all spending, USD",
    "stage_caps_usd": "Caps by stage, USD",
    "trial_ceiling_usd": "Ceiling of one trial, USD",
    "batch_ceiling_usd": "Ceiling of one qualification batch, USD",
    "overshoot_allowance_usd": "Part of a ceiling withheld from the CLI budget, USD",
    "stop_after_unknown_costs_in_a_row": "Unknown costs in a row that halt a stage",
    "workers": "Blocks in progress at once",
    "qualification_model": "Model that checks the tasks",
    "qualification_batch": "Most tasks in a qualification batch",
    "qualification_batch_chars": "Most characters of tasks in a qualification batch",
    "qualification_workers": "Qualification batches at once",
    "blinded_trial_audit": "Blinded audit of trials",
}


def primary_arms() -> tuple[str, str]:
    a, b = DESIGN["primary_contrast"].split(" vs ")
    return a, b


def tasks_per_cell() -> int:
    """Tasks of each stratum and regime."""
    return DESIGN["k_tasks"] // (len(DESIGN["strata"]) * len(DESIGN["regimes"]))


def check_design() -> None:
    """Raise on a design that contradicts itself; every entry point calls it."""
    d, caps = DESIGN, DESIGN["stage_caps_usd"]
    n_cells = len(d["strata"]) * len(d["regimes"])
    ceilings = {"run": d["trial_ceiling_usd"], "trial": d["trial_ceiling_usd"], "qualification": d["batch_ceiling_usd"]}
    faults = [
        text for bad, text in (
            (set(caps) != set(ceilings), "stages"),
            (sum(caps.values()) > d["total_cap_usd"] + 1e-9, "the stage caps add up to more than the total cap"),
            (any(not 0 < d["overshoot_allowance_usd"] < c for c in ceilings.values()), "overshoot allowance"),
            (any(ceilings[s] > caps.get(s, 0) for s in ceilings), "a ceiling is above its stage cap"),
            (not set(primary_arms()) <= set(d["arms"]) or len(set(d["arms"])) != len(d["arms"]), "arms"),
            (not n_cells or len(set(d["strata"])) != len(d["strata"]) or d["k_tasks"] % n_cells, "tasks for each cell"),
            ("S1_critical" not in d["planted_defects"], "no critical defect"),
            (not 0 < d["min_blocks"] <= d["k_tasks"], "min_blocks"),
            (len(set(d["seeds"])) != len(d["seeds"]) or not d["seeds"], "seeds"),
        ) if bad
    ]
    if faults:
        raise ValueError(f"inconsistent design: {faults}")


def canonical_sha256(obj: object) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def block_order(task_ids: list[str], tasks_sha256: str) -> list[str]:
    """The order in which task blocks start: a uniform random permutation, fixed once the bank is frozen."""
    order = sorted(task_ids)
    random.Random(f"{DESIGN['order_seed']}/{tasks_sha256}").shuffle(order)
    return order


def block_trials(task_id: str, tasks_sha256: str) -> list[tuple[str, int]]:
    """The (arm, repetition) trials of one task block in their random order."""
    trials = [(arm, seed) for arm in DESIGN["arms"] for seed in DESIGN["seeds"]]
    random.Random(f"{DESIGN['order_seed']}/{tasks_sha256}/{task_id}").shuffle(trials)
    return trials


def block_reserve_usd() -> float:
    """What must be free before a task block may start: all its trials at their ceiling."""
    return len(DESIGN["arms"]) * len(DESIGN["seeds"]) * DESIGN["trial_ceiling_usd"]


def next_block_fits(free_usd: float) -> bool:
    """The stopping rule: with nothing in progress and this much left, may the next block of the run start?"""
    return block_reserve_usd() <= free_usd + 1e-9


def table() -> str:
    def show(value: object) -> str:
        if isinstance(value, dict):
            return "; ".join(f"{k}: {v if isinstance(v, str) else format(v, '.2f')}" for k, v in value.items())
        return ", ".join(map(str, value)) if isinstance(value, list) else str(value)

    rows = [f"| {MEANING[k]} (`{k}`) | {show(v)} |" for k, v in DESIGN.items()]
    return "\n".join(["| Quantity | Value |", "|---|---|", *rows])


if __name__ == "__main__":
    check_design()
    print(table())
