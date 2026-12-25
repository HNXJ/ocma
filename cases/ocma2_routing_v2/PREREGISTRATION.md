# Preregistration: OCMA-2 v2, a single pass against the full procedure on new tasks

- **Status:** DRAFT, not sealed. The new tasks are written but not yet checked by the independent model, no arm has been run on them, and the figures below may still change. It becomes binding when this line is changed, the tasks are frozen and checked, and the package is sealed (`build_v2_seal.py` refuses before that).
- **Where the figures live:** `design.py`. The table below is printed by `python -m cases.ocma2_routing_v2.design`, and a test compares the two.
- **Relation to the earlier run:** the 2026-12-04 run (`evidence/ocma2_routing/`) used the sealed harness and 108 other tasks, and its confirmatory contrast was routing against the full procedure (`R_comp` against `D2*`). Its results stay as published. This run asks another question, with the repaired harness ([README.md](README.md)); routing has no arm in it, and the two runs are not pooled.

## Question

Is a single pass (`A2`) cheaper per passed trial than the full procedure on every task (`D2*`), without passing fewer tasks or letting more critical defects through?

- `A2`: one call of the model, told to run the visible tests.
- `D2*`: a chain of calls of the same model: a strategist, a builder, a reviewer that may edit, then an audit, and if the audit asks for it one repair and a second audit.

**How the question was chosen.** The project owner chose this contrast on 2026-12-24, after seeing the result of the earlier run, where the single pass looked at least as good for a fifth of the money:

| Arm | Passed trials | Critical defects escaped | Cost, USD |
|---|---|---|---|
| `A2` | 184/216 | 17/216 | 0.50 |
| `D2*` | 182/216 | 21/216 | 2.43 |

A contrast picked because it looked good cannot be confirmed by the data that suggested it. Those 108 tasks are therefore no evidence for it here, and the new tasks are the confirmatory evidence. The earlier receipts serve to plan the size and the money of this run only.

**What the answer can mean.** Every arm of the earlier run passed all its trials of the simple tasks, so those tasks could not show what a chain of calls adds. A third of the new tasks is simple too. `SUPPORTED` means that on tasks like these (short generic Python tasks, one small model) the chain showed no benefit beyond the margins. It cannot tell whether the chain adds nothing in general or whether these tasks cannot show what it adds. It does not exclude a benefit within the margins either.

## Design

| Quantity | Value |
|---|---|
| Label (`label`) | OCMA-2 v2: confirmatory run on new tasks |
| New tasks, equally many for each stratum and regime (`k_tasks`) | 252 |
| Strata (`strata`) | bugfix_redfirst, drift_repair, invariant_check |
| Regimes, by the files of the task (`regimes`) | simple: one source module and no document; coupled: two source modules, or one and a document; deep: three source modules |
| Planted defects of each task, one of each severity (`planted_defects`) | S1_critical, S2_major, S3_minor |
| Arms (`arms`) | A2, D2* |
| Repetitions of each task and arm (`seeds`) | 0, 1 |
| Model of every arm and audit (`model`) | claude-haiku-5-5 |
| Only confirmatory contrast (`primary_contrast`) | A2 vs D2* |
| One-sided level (`alpha_one_sided`) | 0.05 |
| Margin, pass-rate difference (`delta_p`) | 0.08 |
| Margin, excess of escaped critical defects (`delta_s1`) | 0.03 |
| Cost-per-pass ratio to exceed (`min_e_ratio`) | 1.1 |
| Bootstrap resamples (`n_boot`) | 10000 |
| Permutations (`n_perm`) | 10000 |
| Analysis seed (`analysis_seed`) | 20261223 |
| Seed of the task order (`order_seed`) | 20261224 |
| Fewest complete task blocks for a verdict (`min_blocks`) | 108 |
| Cap on all spending, USD (`total_cap_usd`) | 10.56 |
| Caps by stage, USD (`stage_caps_usd`) | run: 7.36; qualification: 3.00; trial: 0.20 |
| Ceiling of one trial, USD (`trial_ceiling_usd`) | 0.12 |
| Ceiling of one qualification batch, USD (`batch_ceiling_usd`) | 0.16 |
| Part of a ceiling withheld from the CLI budget, USD (`overshoot_allowance_usd`) | 0.02 |
| Unknown costs in a row that halt a stage (`stop_after_unknown_costs_in_a_row`) | 3 |
| Blocks in progress at once (`workers`) | 10 |
| Model that checks the tasks (`qualification_model`) | claude-sonnet-5-5 |
| Most tasks in a qualification batch (`qualification_batch`) | 12 |
| Most characters of tasks in a qualification batch (`qualification_batch_chars`) | 24000 |
| Qualification batches at once (`qualification_workers`) | 3 |
| Blinded audit of trials (`blinded_trial_audit`) | False |

- **Mix of the tasks:** 28 for each of the nine pairs of stratum and regime, each with one planted defect of every severity. The grid is that of the earlier run, with more tasks in each cell. The regime is read off the files of a task, as the table says, so it is not a free label; all 108 earlier tasks fit these definitions. The mix matters for the result: if the arms again do not differ on the simple tasks, a difference on the other two thirds is diluted by a third, so the margins of 0.08 and 0.03 over all tasks are 0.12 and 0.045 on those. The mix is therefore fixed here, `bank_check.py` refuses any other, and all estimates are also reported for each regime. The tasks were written without running any arm on them.
- **Tasks:** written for this run, each with a baseline that passes the visible tests and fails the frozen ones, a reference solution that passes both, and a planted version with a critical defect that the visible tests miss. While the tasks were written, the frozen tests of some of them were checked with a function of the sealed version that also runs its branch selection; the choices were discarded, and routing has no arm here. The check in this package leaves the branch selection out. They are frozen before any arm sees them. `bank_check.py` refuses a task that shares an id or prompt with, or nearly repeats, any task of an earlier bank or of this one. An old idea in new words and new code can pass, so before sealing a reader other than the writer goes through the closest pairs that it lists and has any repeated exercise replaced. An independent model checks every task (`qualify_v2.py`); a flagged task is changed and checked again before sealing, and no task is changed or dropped after sealing.
- **Unit of analysis:** the task. The repetitions of a task and arm are averaged first; the arms are paired by task. The two repetitions of a task are not independent: in the earlier run the difference between the arms in escaped critical defects correlated at about 0.40 between them (intraclass correlation, resting on the 8 of 108 tasks with any such difference). A second repetition therefore adds much less than a second task, which is why the design spends its money on tasks. Analysis and simulation both keep the repetitions of a task together.

## Estimands

Over tasks like those of the new bank, for `A2` against `D2*`:

1. **Cost per pass:** (cost / passes of `D2*`) / (cost / passes of `A2`), each a ratio of sums over tasks. Above 1 favours the single pass.
2. **Pass rate:** mean difference, `A2` minus `D2*`. A trial passes if the task's frozen tests all pass.
3. **Critical defects:** difference in the share of planted critical defects that escape, `A2` minus `D2*`.

## Tests and verdicts

One-sided 95% bounds are BCa bootstrap bounds over tasks, with the sealed permutation tests beside them (for critical defects also the sealed normal-score guard).

| Verdict | Condition |
|---|---|
| `SUPPORTED` | The lower bound of the cost ratio is above 1.10, the lower bound of the pass difference is at or above -0.08, the upper bound of the defect difference is at or below 0.03, and all three tests reject at 0.05. It must hold again with the unknown costs of `D2*` left out. |
| `DEPENDS_ON_UNKNOWN_COST` | `SUPPORTED`, but not with the unknown costs of `D2*` left out; or `FALSIFIED_EFFICIENCY`, but not with those of `A2` left out. |
| `FALSIFIED_QUALITY` | The upper bound of the pass difference is below -0.08, or the lower bound of the defect difference is above 0.03, with Holm's correction for these two. |
| `FALSIFIED_EFFICIENCY` | The upper bound of the cost ratio is at or below 1, also with the unknown costs of `A2` left out. |
| `INCONCLUSIVE` | None of these. |
| `NO_CONFIRMATORY_VERDICT` | The run ended in a way that supports no verdict (below). |

All three conditions must hold for `SUPPORTED`, so it needs no correction for multiple tests. There is one confirmatory contrast. Everything else (arm summaries, strata, regimes) is descriptive.

**Assay sensitivity.** A result of no difference is informative only if a difference could have shown, and this design has no arm that is known to be worse. The sealed analysis prints an `assay_sensitivity_warning` when `A2` comes within the margins of `D2*`, or is better on either measure. It was written for another contrast, with `A2` as the low-cost reference. Here `A2` is the arm under test, so the warning is always raised with `SUPPORTED` and adds nothing to it. What stands in its place is the limit stated under the question, and the pass and defect rates of both arms in each regime, reported with the verdict: where both arms pass nearly everything, the tasks could not have shown a benefit of the chain.

**Margins.** 0.08, 0.03 and 1.10 are those registered for the earlier run (`formations/ocma-adaptive-routing/EVAL_PROTOCOL.md`, section on Option B), where they applied to routing. They were kept for this contrast and not reconsidered after the earlier result or after the power simulation. The cost condition is expected to hold easily: the earlier ratio was 4.9. The verdict will hang on quality, mostly on the defect margin.

## Exclusions

None by outcome. A trial in which a call times out or returns nothing usable is judged by the frozen tests on what it left behind. A trial in which the harness itself raises an error counts as not passed, with every planted defect escaped. A trial whose cost is wholly or partly unknown is charged its ceiling, and the unknown part is reported. A trial interrupted by the death of the runner left no receipt, or a truncated last one, which is moved aside; it is charged its ceiling in the ledger and run again. If any call of the run names another model than the requested one, even as a helper beside it, or a paid answer names no model, the run is over (rule 5 below).

## Order, stopping and incomplete runs

At the archived costs the whole grid fits under the cap (below). If costs are higher the run stops early, and the treatment of an incomplete run is fixed here.

1. **Blocks.** A block is one task with all its arms and repetitions. The order of the blocks is one uniform random permutation, drawn from the order seed and the hash of the frozen bank.
2. **Cap rule.** Blocks start in that order. The next block starts only if all its trials fit under the cap at their ceiling, beside everything in progress; otherwise the runner waits for the blocks in progress. When none is in progress and the next block does not fit, the run ends. A block that has started is finished.
3. **Analysis set.** All blocks up to the first incomplete one. After a complete grid or a stop by the cap rule that is every trial paid for in the run. The verdict is then given on the blocks that ran, if there are at least 108. That is the number of tasks for which the error rate of the defect test was checked for the earlier run; the rates for this contrast at 108 and at 252 blocks are given below.
4. **Any other ending gives no verdict.** The runner halts if a call costs more than its ceiling, three costs in a row are unknown, or the environment changes. A halt can leave blocks unfinished because of what happened in them. The run may be resumed under the same seal once the cause is removed, and then ends by rule 2. If it is not resumed, the estimates are descriptive.
5. **A wrong or unnamed model ends the run for good.** The runner halts, and it refuses to resume, because what such a trial measured is unknown, and dropping or repeating it would be a selection. The trial run is there to show such a model first. The analyzer refuses the receipts: there is no verdict and no estimate.
6. **No looking.** The runner prints counts and money only, never outcomes. Once a run has been analyzed, the runner does not extend it.

**Why this does not bias the result.**

- Whether a block runs is decided before it starts, from the cost of earlier blocks alone, summed over the arms. Neither its own cost or outcome nor any pass, defect or contrast enters the decision. The number of blocks is therefore a stopping time. With the tasks taken as independent draws in random order, Wald's identity then holds: the expected sum of cost, passes or defects over the blocks that ran is the expected number of blocks times the mean of one block, for each arm alike.
- Dropping the block in which the money runs out would be different: expensive blocks are more likely to be that one, so the kept ones would look cheap. That is why money for a whole block is set aside first.
- What remains is the usual small-sample effect of a stopping time on a ratio: runs with cheap early blocks go on slightly longer. It is of order one over the number of blocks. In simulation from archived receipts the cap rule changes nothing at archived costs, because every run is complete; at costs 25% higher it changes the log cost ratio by less than 0.0003, below 2% of the standard deviation of that estimate, and that change and those of passes and defects are within the simulation error (`power_simulation.json`, `cap_rule`).

## Money

- One ledger at a fixed place in the account's home folder serves all three stages, whatever the output folder. A second process is refused, and a deleted ledger is refused, not restarted.
- Before each call its ceiling is reserved. A cost that is missing, zero, negative or not finite is charged at the ceiling, also when tokens were reported. The CLI gets the ceiling less an allowance, because it can pass its own limit by part of a turn. A call above its ceiling is charged in full and halts the stage.
- The caps are hard up to such an overshoot: the spending can pass the cap by the sum of what the calls in flight cost above their ceilings, less what is still free. Up to ten trials can be in flight, and no bound on an overshoot is known, because the size of a real one has not been measured. The first call above its ceiling stops every new call.
- **Expected cost of the whole run:** 6.84 USD, from the mean archived cost of a block (0.0272 USD) and 252 blocks. The run cap of 8.15 USD is 19% above it. At archived costs all 1000 simulated runs of each kind finish the grid. If every cost is 25% higher none does, and the run stops after about 226 blocks (5th to 95th percentile 218 to 235), far above the 108 that a verdict needs. After a stop by the cap rule at most the money set aside for one block, 0.48 USD, stays unspent.
- **Expected cost of the check of the tasks:** about 2.2 USD for one pass over all tasks. The earlier check cost 0.087 USD for a batch of 12 tasks with 24,000 characters on average; the new tasks are about a fifth longer, so batches are cut by characters as well as by number. The rest of the cap pays for checking changed tasks again.
- **Money the check leaves over:** before the package is sealed, what the check did not spend is moved to the cap of the run, the total stays 10.56 USD, and the simulation is run again with that cap. This happens before any arm has seen a task and depends on the cost of the check only. The figures on the cap rule, the run cap, the power and the error rate, here and in the other sections, are still those of a run cap of 8.15 USD and are replaced then.

## Trial run

Before the run, three calibration tasks go through both arms once: six trials. They are not in the bank and enter no analysis. The run may start if no trial passed its ceiling, no cost was unknown, the right model answered and no other was named, and every trial wrote a receipt. The runner checks this on the receipts and refuses the run otherwise. The trial run cannot change the design.

- **If a change is needed,** the package is changed, reviewed and sealed again, and the trial run is repeated under the new seal, in a new folder. Every trial run made is reported.
- **If its cap stops it** before the sixth trial, the condition is not met and the run does not start. At costs up to 50% above the archived ones all six start with a probability above 99% (`power_simulation.json`, `trial_run`). If it happens, costs are far above those expected here, and the owner decides whether to go on.
- **Money for a repeat:** one trial run costs about 0.04 USD. A second one can be paid from what the first leaves of the cap with a probability of 83% at archived costs, but only 29% at costs 25% higher, because each trial needs its whole ceiling free. Any further one needs a larger cap for this stage, taken from another stage in the new seal. The total cap and the money already charged stay.

## Power

`simulate_power.py` draws tasks from the archived receipts, applies the cap rule, and runs this analysis (`power_simulation.json`).

| True state | Power | 95% interval | Defect bound met | Other two bounds met |
|---|---|---|---|---|
| Archived rates: the single pass a little better | 99% | 99% to 100% | 99% | 100% |
| Equal quality | 84% | 82% to 86% | 85% | 100% |
| Archived rates exchanged: the single pass worse by as much as it looked better | 30% | 27% to 33% | 31% | 100% |

Power is the share of runs that end `SUPPORTED`. Each row rests on 1000 simulated runs with 2000 resamples, at archived costs. In all three states the single pass is truly within the margins, so `SUPPORTED` would be right in each; the last row is a loss of power, not an error rate. There the pass rate differs by 0.009 and the escaped critical defects by 0.019, against margins of 0.08 and 0.03.

The defect margin alone limits the power; it stays as registered. If the single pass is truly worse by even that little, the run will most likely end `INCONCLUSIVE`. That the first row is the true state is not to be expected: the contrast was chosen because the single pass looked better, and a choice of that kind overstates it on average. The archived receipts come from other tasks and from the harness before its repairs, so real costs and rates can differ.

## Error rate at the defect margin

If the single pass truly lets exactly 0.03 more critical defects through, `SUPPORTED` is wrong and should come up in at most 5% of runs. The same simulation gives this share for two ways in which the additional defects can arise, on top of equal quality (1000 runs a row):

| Additional missed defects of the single pass | Task blocks | Runs that end `SUPPORTED` | 95% interval |
|---|---|---|---|
| in both repetitions of a task | 108 | 7.3% | 5.8% to 9.1% |
| in both repetitions of a task | 252 | 6.2% | 4.8% to 7.9% |
| in one repetition, of twice as many tasks | 108 | 5.2% | 3.9% to 6.8% |
| in one repetition, of twice as many tasks | 252 | 5.1% | 3.8% to 6.7% |

The simulated rate is 5.1% to 7.3%, so the test can be somewhat more lenient at the margin than its nominal 5%. Level, margins and tests stay as registered, and this rate is stated beside a verdict of `SUPPORTED`.

## Deviations

Anything done differently from the sealed text is listed with its reason beside the result.
