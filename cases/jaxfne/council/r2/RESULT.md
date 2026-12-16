# Round 2 (T-5) result

Declared in `PLAN.md` (committed 9bdde7f before the run). Run 2026-11-09, workflow wf_3bc7c73d-ef0: 30 Haiku 5.5
agents (15 raters, 15 feedback), 0 errors, 0 collect gaps. Files: `r?.json`, `r?.rev.json`; agreement and
consensus in `new/`, old arm in `baseline_full_sample/`. Citations validated against the round tree
(jaxfne 880bf114, OCMA outputs stripped).

| Group | Old alpha (r1) | New alpha (r1) | delta | New shuffle p95 | New after feedback |
|---|---|---|---|---|---|
| H1 | 0.902 | 0.896 | -0.006 | 0.359 | 0.972 |
| H2 | 0.927 | 0.887 | -0.040 | 0.216 | 0.963 |
| H3 | 0.836 | 0.726 | -0.110 | 0.311 | 0.961 |

- Every group stays above its shuffled 95th percentile in both rounds.
- Uncited non-zero scores set null: 7 round 1, 4 feedback (old arm 11, 7), of 1800 per round.
- OCMA-path citations on these 25 rows: 0 in the old arm, 0 in the new. The 17 tooling mentions of the full run
  fell on other rows, so this sample cannot isolate a citation effect.
- Consensus action unchanged on 23 of 25 rows. Herreras 2016 roadmap -> study-list (H1 0.6 -> 0.2);
  Geweke 1982 core-check (build) -> core-check, as expected from tree drift: the Granger-Geweke check was
  built after the case-1 read.

Reading (descriptive, per the plan): removing tooling and prior scores did not lower H1 or H2 agreement beyond
0.04; H3 (dashboard readiness, the most judgement-laden group) fell 0.11. The delta bounds the tooling effect plus
rater and tree drift; it does not separate them. The second-model-family arm follows.

## T-6 arm: second model family (declared in `PLAN.md`, f9f0a18)

Rater G = Cursor GLM 5.3 Flash High, 5 read-mode packets (`tools/family_packets.py`), tree unchanged after
each run, 0 collect gaps; G's scores in `glm/rG.json`, comparison in `glm/family_arm.json`
(`tools/family_arm.py`; run with {A,B,C} as both arms it reproduces `new/agreement.json` round 1 exactly).

| Group | {A,B,C} Haiku alpha | {A,B,G} mixed alpha | delta | mixed shuffle p95 |
|---|---|---|---|---|
| H1 | 0.896 | 0.832 | -0.064 | 0.360 |
| H2 | 0.887 | 0.890 | +0.003 | 0.218 |
| H3 | 0.726 | 0.777 | +0.051 | 0.327 |

- Mean |score difference|: G-A 0.079, G-B 0.097 against C-A 0.078, C-B 0.092 (n 426 to 433 scored pairs).
- Uncited non-zero scores set null: G 1, C 1.

Reading (descriptive, per the plan): swapping the third Haiku rater for GLM keeps every group above its shuffled
p95 and moves alpha by at most 0.064 in either direction; G sits as close to A and B as C does. One rater, one
sample, no feedback round for G: this bounds family plus single-rater variance, and does not separate them.
