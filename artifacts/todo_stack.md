# todo stack

Top = next. Delete an item when it is done; git holds history.

## Waiting on project owner

- task-ocma-paper Advance G-2: `OCMA-P2` (`paper/ocma-p2/README.md`, dual strict gates + `OCMA-RF100`) awaiting owner declarations/affiliations before submission. `OCMA-P3` `Gate 4 v2.2b` passed single-shot calibration (`24/24`, `TPR=1.0000`, `FPR=0.0000`, `kappa=1.0000`, `0` invalid/errors, `$0.00` overage; `paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` §8); `Phase 0` is complete (`paper/ocma_p3/PHASE0_M03_QUALIFICATION_REPORT.md`) and `Phase 1` (`n=6`) is running. Next: after `Phase 1` locks, the preregistered report, then the timeout sensitivity of Amendment `v2.4` and the attack audit of Amendment `v2.3`; an experiment with a defence and a ruling arm needs its own preregistration. Closes when: `OCMA-P3` `Phase 1` is reported and owner rules on `OCMA-P2` submission. Blocked by: project owner (`OCMA-P2` declarations).
- task-j24-rules Fix P-5: project owner rules on the agent cap of a council. Proposed, by mode of `method/council.js`: in `rate` mode the agents only read the rated repository and write no file, so up to `round.agents_max` (`16`) may run and `formations/README.md` says so; in `work` mode agents write in their clones and others review them, which is what the 3-lane cap is for, so that mode runs at most 3 at once whatever the config says; `agents_min`, which no script uses, leaves `configs/ocma-jnwb.json` and `tools/check_config.py` (the frozen `configs/ocma-jaxfne.json` keeps its line). Closes when: the ruling is recorded and, if code changes, `python3 -B -m pytest -q -p no:cacheprovider tools/` passes with a red-first test. Blocked by: project owner.
- task-j24-2 Fix P-4: `OCMA-J24.2` is proposed in `cases/jaxfne/J24.2_PROPOSAL.md` (three wordings; no archived action changes); `J24.1` and its results stay. Closes when: project owner rules on the proposal and, if adopted, the new glossary and prompt stand beside the old ones and `python3 -B tools/check_config.py configs/*.json` is clean. Blocked by: project owner.

## Externally blocked

- task-sealed-findings Fix P-9 in two steps: (a) `tools/expenditure_guard.py` and `paper/ocma_p3/gate4_v2_benchmark.py`: written, reviewed, and held on the branch `_temp_p9_guard`; merge it once no run imports them, not before, because the `Phase 1` runner caps overage and declares none when it reserves a call, which the repaired guard refuses; (b) the routing files as a new version beside the sealed one, before any `OCMA-2` rerun. Closes when: each fault has a test that fails on the present code and passes on the new, and the seal manifest still matches the sealed files. Blocked by: `OCMA-P3` `Phase 1` for (a); project owner for (b).
- task-r4-resume Resume round 4 (`R4-1`, ruled 2026-11-10; paused at `ee020fa`, CLI runner blocked). Closes when: CLI runner is available and the 18 packets in `cases/jaxfne/council/r4/` are rated. Blocked by: stable external CLI runner.

## Agent-eligible

- task-repro-check Verify G-5 clean-clone reproducibility on the first naturally eligible todo item with a command-form closing check; no artificial task. A fresh agent starts from a clean clone, discovers and claims the item without guidance, runs its closing command, records the result, and closes the item only if its conditions pass. Closes when: an independent checker re-runs that closing command at the recorded SHA and confirms the result and repository state. Blocked by: none.
