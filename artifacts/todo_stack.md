# todo stack

Top = next. Delete an item when it is done; git holds history.

## Waiting on project owner

- task-ocma-paper Advance G-2: `OCMA-P2` updated with dual strict gates + `OCMA-RF100` (`paper/ocma-p2/README.md` placeholder, `46/74` criteria, median `77/100`, private draft pending owner declarations/assessment); `OCMA-P3` `Phase 0` Stages 1–3 (`36/36` prospective runs, `$11.9957` lower-bound Claude USD) + `6`-attempt `Gate 4` diagnostic hold (`149` actual billed `1x` Copilot credits) + **P0** fail-closed 3-channel expenditure controller (`tools/expenditure_guard.py`, `11` adversarial tests) + **P1** zero-cost validated **Amendment `v2.0`** full-file `Gate 4` benchmark (`paper/ocma_p3/gate4_v2_benchmark.py`, `4` smoke + `24` locked full-file paired packets, `0` paid calls) banked on `dev`. Paid `Gate 4 v2.0` (`P3`, `56` max fail-closed credits) and `Phase 1` (`P4`) remain **HELD**. Closes when: project owner authorizes paid `v2.0` execution, `Gate 4 v2.0` + `36/36` blinded adjudication + `Gate 6` audit pass, and project owner rules on `OCMA-P2` / `Phase 1`. Blocked by: project owner (paid `v2.0` authorization & `OCMA-P2` declarations).
- T-39 Fix P-5: project owner rules on (a) a `round.max_concurrent` limit and removal of `agents_min`, (b) whether factor 21 is paper-citable (glossary is frozen; a change is J24.2, T-25). Closes when: each ruling is recorded and, if code changes, `pytest tools/ cases/jaxfne/tools/` passes with a red-first test. Blocked by: project owner.
- T-25 Fix P-4: propose OCMA-J24.2 resolving the -1 inconsistency of J24.1 (scale row allows -1 for a failed result; factor 14 reserves -1 for refused or withdrawn lanes); J24.1 and its results stay. Closes when: project owner rules on the proposal. Blocked by: project owner (deferred by project owner 2026-11-23).

## Externally blocked

- T-26 Resume round 4 (R4-1, ruled by project owner 2026-11-10; paused at `ee020fa`, CLI runner blocked). Closes when: CLI runner is available and the 18 packets in `cases/jaxfne/council/r4/` are rated. Blocked by: stable external CLI runner.

## Agent-eligible

- T-31 Verify G-3 (criterion unchanged, owner 2026-11-22) on the first naturally eligible todo item with a command-form closing check; no artificial task. A fresh agent starts from a clean clone, discovers and claims the item without guidance, runs its closing command, records the result, and closes the item only if its conditions pass; tracked changes are allowed. Closes when: an independent checker re-runs that closing command at the recorded SHA and confirms the result and the repository state. Blocked by: none. Partial evidence: T-22 (2026-11-22, `bc5881e`) showed clean-clone reproducibility of the README gates only.
