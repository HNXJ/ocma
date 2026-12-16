# Round 2 (T-5): sensitivity of case-1 agreement to tooling in the rated tree

Declared 2026-11-09, before any round-2 rating was read.

Question: does removing the OCMA tooling and outputs from the rated tree change round-1 agreement?

| Item | Value |
|---|---|
| Units | 25 of 88 in-scope rows, stride sample (`tools/sample_round.py`, no seed): `lines.json` |
| Packets | 5 packets of 5 rows (`packets.json`); 3 raters each; one wave of 15 raters, then 15 feedback agents |
| Model | claude-haiku-5-5, effort medium (config `round`); prompt and glossary J24.1 unchanged |
| New tree | jaxfne 880bf114 worktree with `artifacts/etudes/meta/literature/ocma/` deleted and the "Reference audit (OCMA)" section of `docs/start/replications.md` cut (lines 49-144): no tooling, no prior scores |
| Old arm | case-1 full council restricted to the same 25 rows (`baseline_full_sample/`), cited against jaxfne bd37c52a, tooling in the tree |

Estimand: per group g in H1, H2, H3, delta_g = alpha_round1(new) - alpha_round1(old) on the same 25 rows, each
with its shuffled-baseline 95th percentile (1000 draws, seed 0). Old arm: H1 0.902, H2 0.927, H3 0.836.

Secondary: rater citations of OCMA paths (old arm count vs new, expected 0 new); uncited non-zero scores set null
(old arm 11 round 1, 7 feedback).

Reading rule: descriptive only (3 raters, one sample; no test). The arms differ in more than the tree: the jaxfne
tree moved bd37c52a -> 880bf114 (Jansen-Rit P2 record, folder moves) and the raters are fresh agents, so a delta
bounds the tooling effect plus rater and tree drift. The second model family named in T-5 is not in this round
(the round runner spawns Claude agents only); it stays open.

## T-6 arm: second model family (declared 2026-11-09, before any GLM rating was read)

Question: does a rater of another model family agree with Haiku raters as well as a third Haiku rater does?

| Item | Value |
|---|---|
| Rater | Cursor GLM 5.3 Flash High (`glm-5p3-flash`, owner 2026-11-09), rater G, read mode, through delegate-cli |
| Packets | the same 5 packets (`packets.json`), one run per packet; prompt and glossary J24.1 inlined unchanged |
| Tree | the round-2 tree (jaxfne 880bf114 worktree, OCMA outputs stripped) |
| Arms | Haiku-only {A, B, C} round 1 = `new/agreement.json`; mixed {A, B, G} round 1, A and B reused unchanged |

Estimand: per group g, delta_g = alpha_round1({A,B,G}) - alpha_round1({A,B,C}) on the 25 rows, each with its
shuffled 95th percentile (1000 draws, seed 0). Secondary: pairwise mean |score difference| G-A, G-B against C-A,
C-B; uncited non-zero scores set null for G.

Reading rule: descriptive (one non-Claude rater, one sample, no feedback round for G; no test). A delta bounds
model-family plus single-rater variance; G rates with no feedback, so only round-1 alphas are compared.
