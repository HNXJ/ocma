# todo stack

Top = next. Delete an item when it is done; git holds history.

## now

- task-ocma-unified-paper Advance G-2: `OCMA-P2` updated with dual strict gates + `OCMA-RF100` (`paper/ocma_p2/main.pdf`, `46/74` criteria, median `77/100`, owner declarations/assessment pending); `OCMA-P3` prospective empirical replication specification preregistered (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`, `JNWB v0.3.1` + 10 DANDI datasets, `Phase 0` subset `P3-09`, `P3-08`, `P3-02` ready). Closes when: owner completes independent assessment and authorizes `Phase 0` execution / `OCMA-P2` submission. Blocked by: project owner.
- T-39 Fix P-5: project owner rules on (a) a `round.max_concurrent` limit and removal of `agents_min`, (b) whether factor 21 is paper-citable (glossary is frozen; a change is J24.2, T-25). Closes when: each ruling is recorded and, if code changes, `pytest tools/ cases/jaxfne/tools/` passes with a red-first test. Blocked by: project owner.
- T-25 Fix P-4: propose OCMA-J24.2 resolving the -1 inconsistency of J24.1 (scale row allows -1 for a failed result; factor 14 reserves -1 for refused or withdrawn lanes); J24.1 and its results stay. Closes when: project owner rules on the proposal. Blocked by: none (deferred by project owner 2026-11-23).
- T-26 Resume round 4 (R4-1, ruled by project owner 2026-11-10; paused at `ee020fa`, CLI runner blocked). Closes when: CLI runner is available and the 18 packets in `cases/jaxfne/council/r4/` are rated. Blocked by: stable external CLI runner.
- T-31 Verify G-3 (criterion unchanged, owner 2026-11-22) on the first naturally eligible todo item with a command-form closing check; no artificial task. A fresh agent starts from a clean clone, discovers and claims the item without guidance, runs its closing command, records the result, and closes the item only if its conditions pass; tracked changes are allowed. Closes when: an independent checker re-runs that closing command at the recorded SHA and confirms the result and the repository state. Blocked by: none. Partial evidence: T-22 (2026-11-22, `bc5881e`) showed clean-clone reproducibility of the README gates only.
