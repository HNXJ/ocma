# Case: OCMA-2 Adaptive Routing, harness v2 (`cases/ocma2_routing_v2`)

- **Status:** repairs only. **Nothing has been run with this version: no model call, no benchmark, no re-analysis of archived receipts. It is unsealed and must be sealed anew before any run.**
- **Sealed version:** `cases/ocma2_routing/`, unchanged, as are its receipts, reports, and verdict labels. The published `OCMA-2` results come from it alone.
- **How it works:** each module executes a private copy of the sealed source and rebinds the faulty names; `complexity.py` carries one rewritten function. A change to the sealed sources would change v2, so a new seal must hash both folders.
- **Tests:** `test_ocma2_routing_v2.py`. Its `sealed` cases are strict expected failures; `--runxfail` shows them failing.

## Differences from the sealed version

| Sealed behaviour | v2 |
|---|---|
| A locator starting with `diff`, `git diff`, `git status`, or `cmd:` resolves unchecked. | A command counts only if recorded: `pytest` and `git diff` (or their full command lines), whose output the host attaches to the audit (the auditor is told). `git status`, `git diff --stat`, and other variants are unresolved. One trailing `(note)` is ignored and not checked. Anything else must resolve as a path; with no repository it does not. |
| A zero-pass arm gets a cost ratio of 1. | If the point estimate or any resample has an arm with no pass or no cost, efficiency is `NOT_ESTIMABLE` (ratio `null`, `p = 1`) and supports no efficiency claim. The superseded `R_adapt` analysis raises if any cluster has none. |
| Relative imports add no edge. | They do. Absolute `from package import module` is handled as before (no edge to the module). |
| The auditor's `git diff` omits new files. | Diff against `HEAD` plus untracked files, new names first. Ignored files and changes an agent commits stay out. |
| A timed-out call costs 0. | It is charged the ceiling reserved for it (`--max-budget-usd`) and summed in `cost_unknown_usd`. Inside a comparator that ceiling is all that remains of the trial budget, so later steps do not run. |
| A failed non-inferiority test is `FALSIFIED_QUALITY`. | `FALSIFIED_QUALITY` needs the pass-difference upper bound below `-delta_p`, or the excess-defect lower bound above `delta_S1`. Otherwise an unmet margin is `INCONCLUSIVE` (or `FALSIFIED_EFFICIENCY` if the efficiency bound says so). |

## Before a run

- There is no v2 runner, analyzer, or seal. The sealed runner and analyzer import the sealed modules. A v2 runner must record receipt diffs with `router._git_diff`.
- To decide at sealing: each falsifying bound is one-sided at the level of the non-inferiority bound, with no correction for there being two endpoints.
