# Case: OCMA-2 Adaptive Routing, harness v2 (`cases/ocma2_routing_v2`)

- **Status:** ready to be sealed; not run. The preregistration is final. The 252 new tasks (`tasks_v2_confirmatory.json`) pass the free checks, were read by someone other than their writers, and were checked by the independent model without a flag (`qualification_v2.json`, 2.29 USD). **No arm has been run with this version, and no archived verdict was recomputed.** The archived receipts serve only as input to the power simulation. The project owner approved the run and its hard total cap of 10.56 USD on 2026-12-24.
- **What the run would be:** a confirmatory test on new tasks, disjoint from every earlier bank, of whether a single pass (`A2`) is cheaper per pass than the full procedure on every task (`D2*`) without losing quality ([PREREGISTRATION.md](PREREGISTRATION.md)). Routing, the subject of the sealed version, has no arm in it; the repaired router stays in the package because it also runs these two arms.
- **Sealed version:** `cases/ocma2_routing/`, unchanged, as are its receipts, reports, and verdict labels. The published `OCMA-2` results come from it alone.
- **How it works:** `router.py`, `w8_canonical.py`, and `stats_audit.py` each execute a private copy of their sealed source and rebind the faulty names; `complexity.py` imports the sealed module and replaces one function. A change to the sealed sources would change v2, so the seal hashes both folders, and `cases/ocma1_eval/`, which the sealed version reads.
- **Tests:** `test_v2_package.py` (design, spending, bank check, qualification, seal, runner, analyzer, simulation) and `test_ocma2_routing_v2.py` (repairs). The latter's `sealed` cases are strict expected failures; `--runxfail` shows them failing.

## Differences from the sealed version

| Sealed behaviour | v2 |
|---|---|
| A locator starting with `diff`, `git diff`, `git status`, or `cmd:` resolves unchecked. | A command counts only if recorded: `pytest` and `git diff` (or their full command lines), whose output the host attaches to the audit (the auditor is told). `git status`, `git diff --stat`, and other variants are unresolved. One trailing `(note)` is ignored and not checked. Anything else must resolve as a path, and with no repository no path does. The literal `task_prompt` still resolves unchecked, but it may not be the only locator of `F1`, `F2`, `F4`, `F6`, or `F7` with a non-zero score: that payload is `MISSING_LOCATOR` (the auditor is told). |
| A zero-pass arm gets a cost ratio of 1. | If the point estimate or any resample has an arm with no pass or no cost, efficiency is `NOT_ESTIMABLE` (ratio `null`, `p = 1`) and supports no efficiency claim. The superseded `R_adapt` analysis raises if any cluster has none. |
| Relative imports add no edge. | They do. Absolute `from package import module` is handled as before (no edge to the module). |
| The auditor's `git diff` omits new files. | Diff against the commit the trial started from, plus untracked files, new names first, so changes an agent commits are shown; they also count for the escalation rule of the single-pass branch. Ignored files stay out. |
| A timed-out call costs 0, and so does one whose output has no usable JSON or no cost. | A call that timed out, or whose cost is missing, zero, negative or not finite, is charged the ceiling reserved for it (`--max-budget-usd`) and summed in `cost_unknown_usd`, whether or not it reports tokens. Inside a comparator that ceiling is all that remains of the trial budget, so later steps do not run. |
| (No sealed counterpart: the charge above can flatter the other arm.) | Each analysis row states `cost_unknown_mean`, the charged part of `cost_mean`; rows without it are refused. `SUPPORTED` must also hold with the comparator at its observed cost and the treatment arm at the ceiling, else the verdict is `DEPENDS_ON_UNKNOWN_COST`. `FALSIFIED_EFFICIENCY` must likewise hold with the treatment arm at its observed cost. |
| A failed non-inferiority test is `FALSIFIED_QUALITY`. | `FALSIFIED_QUALITY` needs the pass-difference upper bound below `-delta_p`, or the excess-defect lower bound above `delta_S1`, with Holm's correction for these two endpoints: one bound must clear at half the level; only then is the other judged at the full level (`falsified_endpoints`). Otherwise an unmet margin is `INCONCLUSIVE` (or `FALSIFIED_EFFICIENCY` if the efficiency bound says so). |

## Run package

| File | Purpose |
|---|---|
| `design.py` | The only place for task count, arms, repetitions, margins, caps, ceilings, order and stopping. |
| `PREREGISTRATION.md` | Question, estimands, tests, exclusions, stopping, incomplete runs, money, power. |
| `spending.py` | One locked ledger for all stages at a fixed path (`tools/expenditure_guard.py`), the cap of each stage, and the loop that spends. |
| `tasks_v2_confirmatory.json` | The 252 new tasks, frozen. |
| `bank_check.py` | Free checks of the new tasks: size, mix of strata, regimes and defects, repeats of any earlier task; `--oracles` runs their tests, without the router. |
| `qualify_v2.py`, `qualification_v2.json` | Independent model check of the tasks, paid from the same ledger, and its verdicts. Without `--spend` only the free checks run. |
| `build_v2_seal.py` | Writes and verifies `V2_SEAL_MANIFEST.json`. `--verify` fails on a changed, missing or extra file, and on anything importable beside the sealed code. It refuses to seal a draft or an unchecked bank. |
| `run_v2.py` | Runner, `--stage trial` or `run`. The run needs `--trial-dir`, a trial run under the same seal that went well. `--dry-run` checks the seal and prints what is pending, without a model call. |
| `analyze_v2.py` | Analyzer. Gives a verdict only for a complete run or one that its cap rule stopped. |
| `simulate_power.py`, `power_simulation.json` | Power, the error rate at the defect margin, and the effect of the cap rule, simulated through the v2 analysis. It takes hours; `--cache` lets a stopped simulation go on. |

Order of work:

Steps 1 to 4 are done.

1. Write the tasks to `tasks_v2_confirmatory.json`, without running any arm on them. While they were written, the tests of some of them were checked with a function of the sealed version that also runs its branch selection. The choices were discarded: the check used only whether a task passed. Routing has no arm in this run.
2. `bank_check --oracles` until it finds no problem. It uses the same sealed function with a stub in place of the branch selection, so the router no longer sees a task. A task takes about a minute, so the whole bank needs over an hour with 4 processes; `qualify_v2` repeats this before its paid calls.
3. Someone other than the writer reads both tasks of every pair under `closest` in its output, and has a task replaced if it is an old exercise in new words; then step 2 again. No program checks that this was done. The check does miss such tasks: when a reviewer disguised 108 earlier tasks with a new prompt and new names and numbers, it missed 12, and 33 when returns and assertions were rewritten too.
4. `qualify_v2 --spend`; change flagged tasks and go back to step 2. A paid answer without a verdict on every task of its batch halts it.
5. Move the money the check left over to the run cap in `design.py` and run the simulation again. Make the preregistration final; commit; `build_v2_seal`; commit; independent review.
6. `run_v2 --stage trial`, then `run_v2 --stage run --trial-dir ...`, then `analyze_v2`.

After any change to a sealed file, commit it, rebuild the manifest, and have it reviewed again. To change a figure of the design, edit `design.py`, replace the table in the preregistration, and run the simulation again. The total cap cannot change once the ledger exists.

## Decisions of the project owner

2026-12-24, on the run: the contrast is `A2` against `D2*` instead of `R_comp` against `D2*`, with only these two arms, 252 new tasks, two repetitions, the same model, margins, level and analysis, and a hard total cap of 10.56 USD. It was chosen after the result of the earlier run was known, which the preregistration states.

2026-12-23, on the repairs; all three are implemented:

- Unknown cost: the adverse-case rule above stays.
- `task_prompt` may not be the only locator for a factor about test results or code changes; elsewhere it still counts. The decision does not name the factors. The five chosen here are read from their definitions in `method/work_ontology.md`; `F1` (acceptance met) is the least clear one.
- The two falsifying bounds of `analyze_option1_cluster_contrasts` get a Holm correction for two endpoints. The superseded `R_adapt` path is unchanged: it uses the lower ends of its two-sided Holm intervals.

## Known limits

- The run has no arm that is known to be worse, so a verdict of `SUPPORTED` cannot tell whether the full procedure adds nothing or whether these tasks cannot show what it adds. The sealed `assay_sensitivity_warning` is always raised with that verdict and says nothing more.
- A reply of the CLI names every model that took part in a call, with its tokens (`modelUsage`), and does not say which one answered. In the check of the tasks, a helper model beside the requested one is recorded and accepted if the requested model wrote more output than all others together; otherwise, or if a count that is needed is missing, the stage halts and keeps no verdict of that batch. In the trial run and the run any other model halts, helper or not, because there the model is what the arms have in common. No archived receipt keeps the names. In the `OCMA-1` confirmatory run, the costs of the 270 trials with a single model fit one list of token prices for each model within 0.03%, so a helper with other prices took no noticeable part in them; for the model that checks the tasks no token counts are recorded.
- If the runner dies while it writes a receipt, the truncated last line is moved to `receipts_truncated.txt` when the stage is resumed, and that trial is charged its ceiling and run again. Any other unreadable line stops the runner and the analyzer.
- The adverse case concerns cost only. A timeout also takes the rest of the trial budget, so that arm's pass rate can fall.
- `SUPPORTED` is checked at the two extremes of the comparator's unknown cost only. Costs in between, different in each cluster, could widen the interval; this was not searched for.
- In the superseded `R_adapt` path, one comparator cluster with no observed cost turns every `SUPPORTED` contrast into `DEPENDS_ON_UNKNOWN_COST`, also those whose own comparator has no unknown cost.
- A call without a cost is charged its ceiling even if it truly cost nothing, such as a refused login.
- Agents can run shell commands on the machine that holds this repository, so they could in principle read the tasks' frozen tests, the receipts or the ledger. Nothing here prevents or detects that. The names of their working folders say nothing about task, arm or repetition, and two trials of one task never run at the same time.
- The ledger guards against accidents, not against someone who deletes both it and its lock file. After the tasks are checked, the seal records which ledger was used, and a new one is refused.
- The seal does not check Python's `__pycache__` folders or the installed packages; the versions of Python, pytest and the CLI are compared.
- The bank check finds copied, renamed and lightly reworded tasks. A task with an old idea in new words and new code passes, hence step 3 of the order of work.
- The harness runs the tests that an agent leaves behind without a time limit, as the sealed version does. A test that never ends would hold one worker.
- `cmd:pytest (never ran)` resolves (the note is not checked), but a host command whose attached output is empty does not count.
- Some `cmd:` locators in the archived `B6` receipts, mostly `git status` and `git diff --stat`, would not resolve under v2. The sealed auditor was not told the v2 list, so this does not predict a v2 run, where an unresolved locator invalidates the payload and triggers a paid repair. No verdict was recomputed.
