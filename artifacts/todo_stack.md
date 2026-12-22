# todo stack

Top = next. Delete an item when it is done; git holds history.

## Waiting on project owner

- task-ocma-paper Advance G-2: `OCMA-P2` (`paper/ocma-p2/README.md`, dual strict gates + `OCMA-RF100`) awaiting owner declarations/affiliations before submission. `OCMA-P3` `Gate 4 v2.2b` passed single-shot calibration (`24/24`, `TPR=1.0000`, `FPR=0.0000`, `kappa=1.0000`, `0` invalid/errors, `$0.00` overage; `paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` §8); `Phase 0` is complete (`paper/ocma_p3/PHASE0_M03_QUALIFICATION_REPORT.md`); `Phase 1` (`n=6`, `72/72` trials, `144/144` valid blinded ratings, `$78.80/$240.00`) is complete, independently audited `ACCEPT`, and archived at `paper/ocma_p3/phase1_final/` (primary `M3 - M0 = -0.1111`, exact `p = 1.0000`, `M0` Pareto frontier; `v2.4` timeout sensitivity `-0.0556`, `p = 1.0000`; `v2.3` objection audit totals `144`/`186`). Remaining: owner declarations/authorship for `OCMA-P2` (and optional blinded two-rater `v2.3` objection-text ruling). Closes when: owner rules on `OCMA-P2` submission and declarations. Blocked by: project owner (`OCMA-P2` declarations).

## Externally blocked

- task-sealed-findings Fix P-9 Part (b) (Part (a) merged on `dev` from `_temp_p9_guard` after `OCMA-P3` `Phase 1` completed): repair the sealed `cases/ocma2_routing/` faults as a new version beside the sealed one before any `OCMA-2` rerun. Closes when: each fault has a test that fails on the present code and passes on the new, and the seal manifest still matches the sealed files. Blocked by: project owner (before any `OCMA-2` rerun).
- task-r4-resume Resume round 4 (`R4-1`, ruled 2026-11-10; paused at `ee020fa`, CLI runner blocked). Closes when: CLI runner is available and the 18 packets in `cases/jaxfne/council/r4/` are rated. Blocked by: stable external CLI runner.

## Agent-eligible

None.
