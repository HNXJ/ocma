# todo stack

Top = next. Delete an item when it is done; git holds history.

## Waiting on project owner

- task-ocma-paper Advance G-2: `OCMA-P2` (`paper/ocma-p2/README.md`, dual strict gates + `OCMA-RF100`) awaiting owner declarations/affiliations before submission. `OCMA-P3` `Gate 4 v2.2b` passed single-shot calibration (`24/24`, `TPR=1.0000`, `FPR=0.0000`, `kappa=1.0000`, `0` invalid/errors, `$0.00` overage; `paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` §8); `Phase 0` is complete (`paper/ocma_p3/PHASE0_M03_QUALIFICATION_REPORT.md`) and `Phase 1` (`n=6`) is running. Next: after `Phase 1` locks, the preregistered report, then the timeout sensitivity of Amendment `v2.4` and the attack audit of Amendment `v2.3`; an experiment with a defence and a ruling arm needs its own preregistration. Closes when: `OCMA-P3` `Phase 1` is reported and owner rules on `OCMA-P2` submission. Blocked by: project owner (`OCMA-P2` declarations).
- task-j24-rules Fix P-5 and P-8: project owner rules on (a) whether `round.agents_max` should drop to the 3-lane cap, and removal of `agents_min`, (b) whether factor 21 is paper-citable (glossary is frozen; a change is `J24.2`, `task-j24-2`), (c) whether a paper factor scored without any evidence counts as a problem in case 1 (it would move committed counts and set 7 archived scores null, so also a `J24.2` matter). Closes when: each ruling is recorded and, if code changes, `pytest tools/ cases/jaxfne/tools/` passes with a red-first test. Blocked by: project owner.
- task-ruler-rule Fix P-10: project owner chooses who may rule: (a, recommended) anyone who did not write or defend the work and did not make that attack, which is what the checker enforces and small panels can meet; or (b) only someone who filed no attack in the review. Closes when: step 3 says which, and `tools/review_record.py` and `method/review.js` agree with it, with a test. Blocked by: project owner.
- task-j24-2 Fix P-4: propose `OCMA-J24.2` resolving the `-1` inconsistency of `J24.1` (scale row allows `-1` for a failed result; factor 14 reserves `-1` for refused or withdrawn lanes); `J24.1` and its results stay. Closes when: project owner rules on the proposal. Blocked by: project owner (deferred 2026-11-23).

## Externally blocked

- task-r4-resume Resume round 4 (`R4-1`, ruled 2026-11-10; paused at `ee020fa`, CLI runner blocked). Closes when: CLI runner is available and the 18 packets in `cases/jaxfne/council/r4/` are rated. Blocked by: stable external CLI runner.

- task-sealed-findings Fix P-9 in two steps: (a) `tools/expenditure_guard.py` and `paper/ocma_p3/gate4_v2_benchmark.py`, once no run imports them; (b) the routing files as a new version beside the sealed one, before any `OCMA-2` rerun. Closes when: each fault has a test that fails on the present code and passes on the new, and the seal manifest still matches the sealed files. Blocked by: `OCMA-P3` `Phase 1` for (a); project owner for (b).

## Agent-eligible

- task-council-feedback Decide before the next council whether its second round re-asks only the factors whose first-round spread exceeds `0.4`, as `method/ontology_core.md` words it. `method/council.js` re-asks for every factor of every unit. In the three `cases/jaxfne/council/` rounds, `208` of `2,832` unit-factor cells were that wide, but the second round also changed `568` of `7,872` scores in the others, so a narrower round costs less and is not the `J24.1` protocol. Closes when: the choice is recorded in the next council's config or prompt before any unit is scored. Blocked by: none.
- task-repro-check Verify G-5 clean-clone reproducibility on the first naturally eligible todo item with a command-form closing check; no artificial task. A fresh agent starts from a clean clone, discovers and claims the item without guidance, runs its closing command, records the result, and closes the item only if its conditions pass. Closes when: an independent checker re-runs that closing command at the recorded SHA and confirms the result and repository state. Blocked by: none.
