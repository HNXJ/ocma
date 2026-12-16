# Round 4: does a second model family change case-1 agreement on the full scope?

Status (2026-11-10): RULED, PAUSED (no rater ran; Cursor CLI blocked, see `artifacts/state.md`). Design R4-1, Haiku effort high (for any new Haiku run; R4-1 has none), approved by
owner in session ("Yes, R4-1 high"). No rater has been dispatched and no round-4 rating has been read.

Question: on the 88 in-scope rows of case 1, does replacing one Haiku rater with a Cursor GLM 5.3 Flash rater
change round-1 agreement (Krippendorff alpha, groups H1, H2, H3)?

| Item | Value |
|---|---|
| Units | 88 in-scope rows: the lines of `cases/jaxfne/council/full/rA.json` (all rows, no sampling) |
| Packets | 18 packets: unique lines of `council/full/rA.json`, sorted, chunks of 5 (last chunk 3); written to `cases/jaxfne/council/r4/packets.json`. The full run's own partition is not on disk, so it is not reused; G's rating is per row, so the partition does not enter the estimand |
| Arms | Haiku-only {A, B, C} = `council/full/rA.json`, `rB.json`, `rC.json`, unchanged; mixed {A, B, G}: A and B reused unchanged, G new |
| Rater G | Cursor GLM 5.3 Flash High (`glm-5p3-flash`), read mode, through delegate-cli; prompt and glossary J24.1 inlined unchanged |
| Haiku effort | full run: `claude-haiku-5-5`, effort `medium` (`configs/ocma-jaxfne.json` `round`). The session brief asks for high or xhigh only, which conflicts with reusing medium A–C. Unruled; see R4-4 |
| Tree | jaxfne bd37c52a, the tree the full run cites; citations resolve against `OCMA_REPO` |

Estimand: per group g in {H1, H2, H3}, delta_g = alpha_round1({A, B, G}) - alpha_round1({A, B, C}) on the 88 rows.
Uncited non-zero scores are set to null before any computation (`validate.py` rule). Each arm is compared with its
own shuffled 95th percentile (1000 draws, seed 0, `tools/agreement.py`).

Options for owner to rule (ranked):

| ID | Option | Cost (inferred) | Trade-off |
|---|---|---|---|
| R4-1 | Round 1 only, as above | 18 G runs (88 rows, 5 per packet) | Cheapest; the feedback round is not tested |
| R4-2 | Add a feedback round: A, B and G each re-run it seeing the other two, so the swap arm is {A', B', G'} against {A, B, C} feedback | 54 feedback runs (18 packets x 3) | Tests the round the replication claim uses; A and B must be re-run because their existing feedback saw C |
| R4-3 | Keep the 25-row sample of round 2 | 5 G runs (5 packets, one run each) | Directly comparable to the T-6 arm, but 25 rows and no new scope |

| R4-4 | Haiku effort for any new Haiku run: `high` (brief) or keep `medium` (config, the full run's setting) | Applies to R4-2 only (R4-1 and R4-3 reuse A and B). `high` (recommended, brief); `medium` for comparability with the full run | `configs/ocma-jaxfne.json` |

The plan recommends R4-1 and asks owner to choose. Reusing A and B's existing feedback in the swap arm is not an
option: their feedback saw C, so it would not measure G.

Reading rule: descriptive. One non-Claude rater, one tree, one sample, no test. The delta bounds the model-family
effect plus single-rater variance; it does not separate that from Haiku-to-Haiku variance, which needs a second
Haiku swap (not in this round).

Reproducibility: the round-4 `agreement.json` is produced by `cases/jaxfne/tools/agreement.py cases/jaxfne/council/r4
--lines <88 lines> --out cases/jaxfne/council/r4` from the committed receipts only. The tools and the tree are part of
the damaged state (see the byod incident note), so this step waits for owner to lift the hold.
