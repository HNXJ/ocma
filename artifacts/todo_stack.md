# todo stack

Top = next. Delete an item when it is done; git holds history.

## Waiting on project owner

- task-ocma-paper Advance G-2: `OCMA-P2` (`paper/ocma-p2/README.md`, dual strict gates + `OCMA-RF100`) awaiting owner declarations/affiliations before submission. `OCMA-P3` `Gate 4 v2.2b` passed single-shot calibration (`24/24`, `TPR=1.0000`, `FPR=0.0000`, `kappa=1.0000`, `0` invalid/errors, `$0.00` overage; `paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` §8); `Phase 0` is complete (`paper/ocma_p3/PHASE0_M03_QUALIFICATION_REPORT.md`) and `Phase 1` (`n=6`) is running. Next: after `Phase 1` locks, the preregistered report, then the attack audit of Amendment `v2.3`; an experiment with a defence and a ruling arm needs its own preregistration. Closes when: `OCMA-P3` `Phase 1` is reported and owner rules on `OCMA-P2` submission. Blocked by: project owner (`OCMA-P2` declarations).
- task-j24-rules Fix P-5: project owner rules on (a) a `round.max_concurrent` limit and removal of `agents_min`, (b) whether factor 21 is paper-citable (glossary is frozen; a change is `J24.2`, `task-j24-2`). Closes when: each ruling is recorded and, if code changes, `pytest tools/ cases/jaxfne/tools/` passes with a red-first test. Blocked by: project owner.
- task-j24-2 Fix P-4: propose `OCMA-J24.2` resolving the `-1` inconsistency of `J24.1` (scale row allows `-1` for a failed result; factor 14 reserves `-1` for refused or withdrawn lanes); `J24.1` and its results stay. Closes when: project owner rules on the proposal. Blocked by: project owner (deferred 2026-11-23).

## Externally blocked

- task-r4-resume Resume round 4 (`R4-1`, ruled 2026-11-10; paused at `ee020fa`, CLI runner blocked). Closes when: CLI runner is available and the 18 packets in `cases/jaxfne/council/r4/` are rated. Blocked by: stable external CLI runner.

## Agent-eligible

- task-repro-check Verify G-5 clean-clone reproducibility on the first naturally eligible todo item with a command-form closing check; no artificial task. A fresh agent starts from a clean clone, discovers and claims the item without guidance, runs its closing command, records the result, and closes the item only if its conditions pass. Closes when: an independent checker re-runs that closing command at the recorded SHA and confirms the result and repository state. Blocked by: none.
