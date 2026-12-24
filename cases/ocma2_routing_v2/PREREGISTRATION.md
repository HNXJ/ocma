# Preregistration: OCMA-2 v2, adaptive routing on new tasks

- **Status:** DRAFT, not sealed. The new tasks are not written, nothing has been run, and the figures below may still change. It becomes binding when this line is changed, the tasks are frozen and checked, and the package is sealed (`build_v2_seal.py` refuses before that).
- **Where the figures live:** `design.py`. The table below is printed by `python -m cases.ocma2_routing_v2.design`, and a test compares the two.
- **Relation to the earlier run:** the 2026-12-04 run (`evidence/ocma2_routing/`) used the sealed harness and 108 other tasks. Its results stay as published. This run tests the same hypothesis on new tasks with the repaired harness ([README.md](README.md)); the two are not pooled.

## Question

Does routing each task by its predicted complexity (`R_comp`) give a pass for less money than the full procedure on every task (`D2*`), without passing fewer tasks or letting more critical defects through? `A2`, a single pass, is the low-cost reference. It enters no hypothesis.

## Design

| Quantity | Value |
|---|---|
| Label (`label`) | OCMA-2 v2: confirmatory run on new tasks |
| New tasks, equally many for each stratum and regime (`k_tasks`) | 216 |
| Strata (`strata`) | bugfix_redfirst, drift_repair, invariant_check |
| Regimes, by the files of the task (`regimes`) | simple: one source module and no document; coupled: two source modules, or one and a document; deep: three source modules |
| Planted defects of each task, one of each severity (`planted_defects`) | S1_critical, S2_major, S3_minor |
| Arms (`arms`) | A2, D2*, R_comp |
| Repetitions of each task and arm (`seeds`) | 0, 1 |
| Model of every arm and audit (`model`) | claude-haiku-5-5 |
| Only confirmatory contrast (`primary_contrast`) | R_comp vs D2* |
| One-sided level (`alpha_one_sided`) | 0.05 |
| Margin, pass-rate difference (`delta_p`) | 0.08 |
| Margin, excess of escaped critical defects (`delta_s1`) | 0.03 |
| Cost-per-pass ratio to exceed (`min_e_ratio`) | 1.1 |
| Bootstrap resamples (`n_boot`) | 10000 |
| Permutations (`n_perm`) | 10000 |
| Analysis seed (`analysis_seed`) | 20261223 |
| Seed of the task order (`order_seed`) | 20261224 |
| Fewest complete task blocks for a verdict (`min_blocks`) | 108 |
| Cap on all spending, USD (`total_cap_usd`) | 11.5 |
| Caps by stage, USD (`stage_caps_usd`) | run: 9.40; qualification: 1.90; trial: 0.20 |
| Ceiling of one trial, USD (`trial_ceiling_usd`) | 0.12 |
| Ceiling of one qualification batch, USD (`batch_ceiling_usd`) | 0.16 |
| Part of a ceiling withheld from the CLI budget, USD (`overshoot_allowance_usd`) | 0.02 |
| Unknown costs in a row that halt a stage (`stop_after_unknown_costs_in_a_row`) | 3 |
| Blocks in progress at once (`workers`) | 10 |
| Model that checks the tasks (`qualification_model`) | claude-sonnet-5-5 |
| Tasks in a qualification batch (`qualification_batch`) | 12 |
| Qualification batches at once (`qualification_workers`) | 3 |
| Blinded audit of trials (`blinded_trial_audit`) | False |

- **Mix of the tasks:** 24 for each of the nine pairs of stratum and regime, each with one planted defect of every severity. This is the grid of the earlier run with twice the tasks in each cell. The regime is read off the files of a task, as the table says, so it is not a free label; all 108 earlier tasks fit these definitions. It decides much of what `R_comp` saves, but the router makes its own prediction, which agreed with the regime for 82 of those 108 tasks. The tasks are therefore written without running the router on them, and the branches it takes are reported for each regime. `bank_check.py` refuses any other mix.
- **Tasks:** written for this run, each with a baseline that fails, a reference solution that passes, and a critical defect that the visible tests miss. They are frozen before any arm sees them. `bank_check.py` refuses a task that shares an id or prompt with, or nearly repeats, any task of an earlier bank or of this one. An old idea in new words and new code can pass, so before sealing a reader other than the writer goes through the closest pairs that it lists and has any repeated exercise replaced. An independent model checks every task (`qualify_v2.py`); a flagged task is changed and checked again before sealing, and no task is changed or dropped after sealing.
- **Unit of analysis:** the task. The repetitions of a task and arm are averaged first; the arms are paired by task.

## Estimands

Over tasks like those of the new bank, for `R_comp` against `D2*`:

1. **Cost per pass:** (cost / passes of `D2*`) / (cost / passes of `R_comp`), each a ratio of sums over tasks. Above 1 favours routing.
2. **Pass rate:** mean difference, `R_comp` minus `D2*`. A trial passes if the task's frozen tests all pass.
3. **Critical defects:** difference in the share of planted critical defects that escape, `R_comp` minus `D2*`.

## Tests and verdicts

One-sided 95% bounds are BCa bootstrap bounds over tasks, with the sealed permutation tests beside them (for critical defects also the sealed normal-score guard).

| Verdict | Condition |
|---|---|
| `SUPPORTED` | The lower bound of the cost ratio is above 1.10, the lower bound of the pass difference is at or above -0.08, the upper bound of the defect difference is at or below 0.03, and all three tests reject at 0.05. It must hold again with the unknown costs of `D2*` left out. |
| `DEPENDS_ON_UNKNOWN_COST` | `SUPPORTED`, but not with the unknown costs of `D2*` left out; or `FALSIFIED_EFFICIENCY`, but not with those of `R_comp` left out. |
| `FALSIFIED_QUALITY` | The upper bound of the pass difference is below -0.08, or the lower bound of the defect difference is above 0.03, with Holm's correction for these two. |
| `FALSIFIED_EFFICIENCY` | The upper bound of the cost ratio is at or below 1, also with the unknown costs of `R_comp` left out. |
| `INCONCLUSIVE` | None of these. |
| `NO_CONFIRMATORY_VERDICT` | The run ended in a way that supports no verdict (below). |

All three conditions must hold for `SUPPORTED`, so it needs no correction for multiple tests. There is one confirmatory contrast. Everything else (arm summaries, strata, regimes, `A2`) is descriptive. If `A2` matches `D2*` within the margins, the result carries the sealed assay-sensitivity warning.

**Margins.** 0.08, 0.03 and 1.10 are those registered for the earlier run (`formations/ocma-adaptive-routing/EVAL_PROTOCOL.md`, section on Option B). They were not reconsidered after its result or after the power simulation, which shows that the defect margin limits the power.

## Exclusions

None by outcome. A trial in which a call times out or returns nothing usable is judged by the frozen tests on what it left behind. A trial in which the harness itself raises an error counts as not passed, with every planted defect escaped. A trial whose cost is wholly or partly unknown is charged its ceiling, and the unknown part is reported. A trial interrupted by the death of the runner left no result; it is charged its ceiling in the ledger and run again. If another model than the requested one answered any call, or a paid answer names no model, the run is over (rule 5 below).

## Order, stopping and incomplete runs

The expected cost of the whole grid is close to the cap (below), so an incomplete run is likely, and its treatment is fixed here.

1. **Blocks.** A block is one task with all its arms and repetitions. The order of the blocks is one uniform random permutation, drawn from the order seed and the hash of the frozen bank.
2. **Cap rule.** Blocks start in that order. The next block starts only if all its trials fit under the cap at their ceiling, beside everything in progress; otherwise the runner waits for the blocks in progress. When none is in progress and the next block does not fit, the run ends. A block that has started is finished.
3. **Analysis set.** All blocks up to the first incomplete one. After a complete grid or a stop by the cap rule that is every trial paid for in the run. The verdict is then given on the blocks that ran, if there are at least 108. That is the number of tasks for which the error rate of the defect test was checked for the earlier run.
4. **Any other ending gives no verdict.** The runner halts if a call costs more than its ceiling, three costs in a row are unknown, or the environment changes. A halt can leave blocks unfinished because of what happened in them. The run may be resumed under the same seal once the cause is removed, and then ends by rule 2. If it is not resumed, the estimates are descriptive.
5. **A wrong or unnamed model ends the run for good.** The runner halts, and it refuses to resume, because what such a trial measured is unknown, and dropping or repeating it would be a selection. The analyzer refuses the receipts: there is no verdict and no estimate.
6. **No looking.** The runner prints counts and money only, never outcomes. Once a run has been analyzed, the runner does not extend it.

**Why this does not bias the result.**

- Whether a block runs is decided before it starts, from the cost of earlier blocks alone, summed over the arms. Neither its own cost or outcome nor any pass, defect or contrast enters the decision. The number of blocks is therefore a stopping time. With the tasks taken as independent draws in random order, Wald's identity then holds: the expected sum of cost, passes or defects over the blocks that ran is the expected number of blocks times the mean of one block, for each arm alike.
- Dropping the block in which the money runs out would be different: expensive blocks are more likely to be that one, so the kept ones would look cheap. That is why money for a whole block is set aside first.
- What remains is the usual small-sample effect of a stopping time on a ratio: runs with cheap early blocks go on slightly longer. It is of order one over the number of blocks. In simulation from archived receipts it is at most 0.002 in the log cost ratio, below 5% of the standard deviation of that estimate and in the direction against routing; for passes and defects it is within the simulation error (`power_simulation.json`, `cap_rule`).

## Money

- One ledger at a fixed place in the account's home folder serves all three stages, whatever the output folder. A second process is refused, and a deleted ledger is refused, not restarted.
- Before each call its ceiling is reserved. A cost that is missing, zero, negative or not finite is charged at the ceiling, also when tokens were reported. The CLI gets the ceiling less an allowance, because it can pass its own limit by part of a turn. A call above its ceiling is charged in full and halts the stage.
- The caps are hard up to such an overshoot: the spending can pass the cap by the sum of what the calls in flight cost above their ceilings, less what is still free. Up to ten trials can be in flight, and no bound on an overshoot is known, because the size of a real one has not been measured. The first call above its ceiling stops every new call.
- **Expected cost of the whole run:** 9.42 USD, from the mean archived cost of a block (0.0436 USD) and 216 blocks. This lies above the run cap of 9.40 USD, so the run will most likely stop before the last task: after about 200 blocks (5th to 95th percentile 188 to 211) at archived costs, after about 160 (150 to 169) if every cost is 25% higher. About 1% of the simulated runs finish the grid. At most the money set aside for one block, 0.72 USD, stays unspent.
- **Expected cost of the check of the tasks:** about 1.6 USD for one pass over all tasks (0.087 USD for a batch of 12 in the earlier check), which leaves about 0.3 USD for repeats.

## Trial run

Before the run, three calibration tasks go through every arm once. They are not in the bank and enter no analysis. The run may start if no trial passed its ceiling, no cost was unknown, the right model answered, and every trial wrote a receipt. The runner checks this on the receipts and refuses the run otherwise. The trial run cannot change the design.

- **If a change is needed,** the package is changed, reviewed and sealed again, and the trial run is repeated under the new seal, in a new folder. Every trial run made is reported.
- **If its cap stops it** before the ninth trial, the condition is not met and the run does not start. At archived costs all nine start with a probability above 99%, at costs 25% higher with 94%, at costs 50% higher with 72%. In that case costs are far above those expected here, and the owner decides whether to go on.
- **Money for a repeat:** one trial run costs about 0.06 USD. What it leaves of the cap does not cover a second one, because each trial needs its whole ceiling free. A repeat therefore needs a larger cap for this stage, taken from another stage in the new seal. The total cap and the money already charged stay.

## Power

`simulate_power.py` draws tasks from the archived receipts, applies the cap rule, and runs this analysis (`power_simulation.json`).

| True state | Power | 95% interval | Defect bound met | Other two bounds met |
|---|---|---|---|---|
| Equal quality, archived costs | 83% | 76% to 88% | 83% | 100% |
| Archived pass and defect rates | 47% | 39% to 56% | 47% | 100% |

Each row rests on 150 simulated runs with 2000 resamples. The archived receipts come from other tasks and from the harness before its repairs, so real costs and rates can differ. The defect margin alone limits the power; it stays as registered. If the archived defect rates are true, the run is about as likely to end `INCONCLUSIVE` as `SUPPORTED`.

## Deviations

Anything done differently from the sealed text is listed with its reason beside the result.
