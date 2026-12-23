# Case: OCMA-2 Adaptive Routing, harness v2 (`cases/ocma2_routing_v2`)

- **Status:** repairs only. **Nothing has been run with this version: no model call, no benchmark, no re-analysis of archived receipts. It is unsealed and must be sealed anew before any run.**
- **Sealed version:** `cases/ocma2_routing/`, unchanged, as are its receipts, reports, and verdict labels. The published `OCMA-2` results come from it alone.
- **How it works:** `router.py`, `w8_canonical.py`, and `stats_audit.py` each execute a private copy of their sealed source and rebind the faulty names; `complexity.py` imports the sealed module and replaces one function. A change to the sealed sources would change v2, so a new seal must hash both folders.
- **Tests:** `test_ocma2_routing_v2.py`. Its `sealed` cases are strict expected failures; `--runxfail` shows them failing.

## Differences from the sealed version

| Sealed behaviour | v2 |
|---|---|
| A locator starting with `diff`, `git diff`, `git status`, or `cmd:` resolves unchecked. | A command counts only if recorded: `pytest` and `git diff` (or their full command lines), whose output the host attaches to the audit (the auditor is told). `git status`, `git diff --stat`, and other variants are unresolved. One trailing `(note)` is ignored and not checked. Anything else must resolve as a path, and with no repository no path does. One exception remains: the literal `task_prompt` resolves unchecked, as in the sealed version. |
| A zero-pass arm gets a cost ratio of 1. | If the point estimate or any resample has an arm with no pass or no cost, efficiency is `NOT_ESTIMABLE` (ratio `null`, `p = 1`) and supports no efficiency claim. The superseded `R_adapt` analysis raises if any cluster has none. |
| Relative imports add no edge. | They do. Absolute `from package import module` is handled as before (no edge to the module). |
| The auditor's `git diff` omits new files. | Diff against `HEAD` plus untracked files, new names first. Ignored files and changes an agent commits stay out. |
| A timed-out call costs 0. | It is charged the ceiling reserved for it (`--max-budget-usd`) and summed in `cost_unknown_usd`. Inside a comparator that ceiling is all that remains of the trial budget, so later steps do not run. |
| (No sealed counterpart: the charge above can flatter the other arm.) | Each analysis row states `cost_unknown_mean`, the charged part of `cost_mean`; rows without it are refused. `SUPPORTED` must also hold with the comparator at its observed cost and the treatment arm at the ceiling, else the verdict is `DEPENDS_ON_UNKNOWN_COST`. |
| A failed non-inferiority test is `FALSIFIED_QUALITY`. | `FALSIFIED_QUALITY` needs the pass-difference upper bound below `-delta_p`, or the excess-defect lower bound above `delta_S1`. Otherwise an unmet margin is `INCONCLUSIVE` (or `FALSIFIED_EFFICIENCY` if the efficiency bound says so). |

## Before a run

- There is no v2 runner, analyzer, or seal. The sealed runner and analyzer import the sealed modules. A v2 runner must record receipt diffs with `router._git_diff`, and a v2 analyzer must set each row's `cost_unknown_mean` to the mean of its trials' `cost_ledger.cost_unknown_usd` (0 where absent).

## Decisions of the project owner (2026-12-23)

The first is what the code does; the other two are not implemented yet and must be before sealing.

- Unknown cost: the adverse-case rule above stays.
- `task_prompt` may not be the only locator for a factor about test results or code changes; elsewhere it still counts. Today a payload citing only `task_prompt` for all eight factors is `VALID`, with no repository.
- The two falsifying bounds of `analyze_option1_cluster_contrasts` get a Holm correction for two endpoints. Today each is one-sided at the level of the non-inferiority bound, uncorrected. The superseded `R_adapt` path instead uses the lower ends of its two-sided Holm intervals.

## Known limits

- The adverse case concerns cost only, and only `SUPPORTED`. A timeout also takes the rest of the trial budget, so that arm's pass rate can fall; and `FALSIFIED_EFFICIENCY` can rest on the treatment arm's unknown cost.
- `SUPPORTED` is checked at the two extremes of the comparator's unknown cost only. Costs in between, different in each cluster, could widen the interval; this was not searched for.
- In the superseded `R_adapt` path, one comparator cluster with no observed cost turns every `SUPPORTED` contrast into `DEPENDS_ON_UNKNOWN_COST`, also those whose own comparator has no unknown cost.
- A `claude` process that exits without parsable JSON is still charged 0, in worker and audit steps.
- `cmd:pytest (never ran)` resolves (the note is not checked), and the host commands count even when the test output or diff attached to the audit is empty.
- `.git/HEAD:1` resolves as evidence, as in the sealed version.
- Some `cmd:` locators in the archived `B6` receipts, mostly `git status` and `git diff --stat`, would not resolve under v2. The sealed auditor was not told the v2 list, so this does not predict a v2 run, where an unresolved locator invalidates the payload and triggers a paid repair. No verdict was recomputed.
