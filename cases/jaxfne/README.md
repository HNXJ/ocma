# Case 1: jaxfne reference-paper replication audit (OCMA-J24.1)

Unit: one row of `docs/reference/references.md` in jaxfne. Question: what does the jaxfne repository already
reproduce of each reference paper, and which rows earn a replications-dashboard entry. Read at jaxfne
`bd37c52a` (dev, local commit; pushed with the dashboard entries).

Paths are relative to this folder; the tools read the subject tree at `$OCMA_REPO` (path to local jaxfne checkout).
Config: `configs/ocma-jaxfne.json`. jaxfne keeps only the outputs its dashboard reads
(`artifacts/etudes/meta/literature/ocma/RESULT.md`, `council/agreement.json`, `council/consensus.json`;
at `bd37c52a` the folder is `artifacts/etudes/meta/ocma/`).

| Item | Path |
|---|---|
| Plan, stages A-H | `PLAN.md` |
| Ontology (24 factors, 3 hypothesis groups), versions J24 -> J24.1 | `glossary.md` |
| Wording for the next council (J24.2, adopted 2026-12-22, not yet used) | `glossary_j24.2.md`, `prompt_j24.2.md`; reasons in `J24.2.md` |
| Rater prompt (J24.1, frozen; it names the glossary at its jaxfne path of the run) | `prompt.md` |
| Inventory (117 rows) and scope (88 in, 29 out) | `tools/inventory.py`, `tools/scope.py` -> `data/` |
| Validation, splitting, summaries, agreement | `tools/validate.py`, `split_council.py`, `summarize.py`, `agreement.py` (+ `test_agreement.py`) |
| Rater packets for a second model family, and collecting their results | `tools/family_packets.py`, `tools/family_collect.py` |
| Pilot: anchors and glossary defects | `PILOT.md`, ratings `council/pilot/` |
| Full council ratings; agreement and consensus | `council/full/`; outputs and `RESULT.md` in jaxfne |

Reproduce the citation validation against the frozen tree, never the live checkout (its paths and lines
move): `git -C <jaxfne> worktree add --detach <dir> bd37c52a`, then `OCMA_REPO=<dir> python -B
tools/validate.py council/full/r{A,B,C}.json` gives 17, 13 and 16 problems (46, round 1) and the `.rev.json`
files 8, 6 and 2 (16, after feedback); these are the uncited scores set null below (checked 2026-11-23, 2026-12-21).
Against jaxfne `f146932c` the same files give 56 and 25.

Difference from the Sci Rep 2026 design: the evidence is a code repository, searchable exhaustively, so the
scale separates 0 (searched, absent) from null (not applicable), and every non-zero score must cite an existing
`path:line`, which `tools/validate.py` checks mechanically.

## Results (numbers from `council/agreement.json` and `RESULT.md`)

- Round-1 (independent) Krippendorff alpha H1 0.844, H2 0.880, H3 0.815 against shuffled-baseline 95th
  percentiles 0.283, 0.106, 0.284; after feedback 0.939, 0.971, 0.941 (not independent).
- Uncited non-zero scores: 46 in round 1, 16 after feedback (of 6336 per round), set null.
- Pilot: feedback cut factors with spread > 0.4 from 13 to 2; the raters found an error in a keeper anchor
  (Brette 2005 parameters in code cite Tahvili 2026); four glossary defects fixed before the full run.
- Consensus: 16 rows already on the dashboard, 1 core-check from evidence (Jansen-Rit 1995), 1 core-check to
  build (Geweke 1982), 2 roadmap rows, 68 on the study list (88; `consensus.json` at `bd37c52a`). The prior that many mechanism papers were already reproduced did
  not hold (median H1 0.14 over the 68 rows with action study-list).
- Method finding: the rated tree contained the tooling; 17 rater mentions cite it (one score). Tooling must sit
  outside the rated tree.
- Round 2 (sensitivity, `council/r2/`): 25-row sample rerated with tooling and prior scores out of the tree;
  round-1 alpha change H1 -0.006, H2 -0.040, H3 -0.110, all still above the shuffled p95; consensus action
  unchanged on 23 of 25 rows. Second model family (T-6, `council/r2/RESULT.md`): GLM 5.3 Flash replacing one
  Haiku rater moved alpha H1 -0.064, H2 +0.003, H3 +0.051, all still above the shuffled p95.
