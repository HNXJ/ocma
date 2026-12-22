# state

Stamp: ocma@dev@22ab163 · 2026-12-22 (full suite at `3d8381a`: `498 passed, 3 skipped` in `528.22s`, with `deno` on `PATH`. After HN's rulings, `5d16cf0` changed `cases/jaxfne/tools/`: `tools`, `cases/jaxfne` and `cases/jnwb` gave `441 passed, 3 skipped`, and `cases/jaxfne` against the jaxfne history `102 passed`; the full suite was not run again. Both configs clean; the change reviewed by a non-writer, `ACCEPT`). `main` was at `d8caefe` when this was stamped; tag and GitHub Release `v0.1.0` are at `bc0830a`; each on HN's per-SHA word (2026-12-21). Zenodo: record `25506162`, version DOI `10.5281/zenodo.25506162`, concept DOI `10.5281/zenodo.25506161` (creator "Nejat, Hamed").
Frozen (`2026-11-23`): `J24.1` IDs/scores/glossary, council outputs, signed criteria, historical results, `OCMA-P1`. Posture (`2026-12-21`): public `HNXJ/ocma` `v0.1.0` released (tag, GitHub Release, Zenodo DOI); `OCMA-P3` `Phase 1` running independently.

CI: none; push gate = local suite + independent review.

## Works (with evidence)

- **Attack and defence, `ocma-research` v3.1 (`2026-12-21`, owner direction HN; prospective, no arm has tested defence or ruling):** rules in `method/ontology_core.md`, loop and tracks in `formations/ocma-research*/`, one review run by `method/review.js`, its record checked by `tools/review_record.py`. The change was itself reviewed this way (`evidence/ocma_review/self_review_2026-12-21.json`: `50` attacks, `46` upheld, `4` dismissed, all repaired and re-checked).
- **OCMA's own tools, one `mathcode` round (`2026-12-21`; `evidence/ocma_review/mathcode_review_2026-12-21.json`, specification beside it):** three blind reviewers filed `88` attacks: `82` upheld, all repaired and re-checked, and `6` dismissed. HN's two rulings of `2026-12-22` settled the last five (`A5`, `A36`; `A27`, `A56`, `A71`): every council file except the two archived ones must give evidence for a paper factor, and a ruler is barred only by their part in that attack or by having written the work. The record is closed and all three reviewers say `ACCEPT` (`93`, `95`, `86`; blind `69`, `76`, `70`). The held-out outputs did not move: archived intervals, agreement and consensus, the four graphs, the committed review, and the six council counts. Four separately written references agree with the code on `20,000` or more random inputs each. The tools refuse more than they did; `changed_behaviour` in the record lists what.
- **Formations (`2026-12-21`, owner ruling HN):** three categories, `ocma-research-*`, `ocma-tournament-*`, and `ocma-aux-*` (`formations/README.md`). `ocma-xpree-xgdss`, `ocma-adaptive-routing`, and `ocma-evidence-escalation` keep their paths because `B5_SEAL_MANIFEST.json` hashes and archived evidence cite them. The sealed `ocma-adaptive-routing/README.md` therefore still says it awaits its owner seal; `B6` is complete (`evidence/ocma2_routing/b6_confirmatory_report_2026-12-04.md`).
- **`OCMA-P3` rater calibration:** `Gate 4 v2.2b` passed in one run (`24/24` locked, `8/8` smoke, `2026-12-20`; `paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` §8) after eight failed attempts, all preserved there (§4, §6, §7).
- **`OCMA-3` transfer result, restated (`2026-12-21`):** the published `41/48` rescue rate pools `41/42` trials on planted defects with `0/6` on model-written ones (`patch_source` in `evidence/ocma3_escalation/exp_ab_mechanism_receipts.jsonl`; `paper/main.md` C5). The archived report is unchanged.

## Broken or in flight

- `OCMA-P3` `Phase 0` complete (quarantined, descriptive; `paper/ocma_p3/PHASE0_M03_QUALIFICATION_REPORT.md`); `Phase 1` (`<= $240.00`, `n=6`) running since `2026-12-21`, its runner importing `tools/expenditure_guard.py` and `paper/ocma_p3/gate4_v2_benchmark.py` from the live checkout: change neither until it ends.
- Case `jnwb` (`OCMA-N24`): scaffolding at `cases/jnwb/council/r1/` (`ee22c93`), council not started. Round 4 (`R4-1`) paused (`task-r4-resume`).
- Open, waiting on HN: `P-1` (`task-ocma-paper`), `P-5` (`task-j24-rules`), `P-4` (`task-j24-2`). Waiting on `Phase 1`: `P-9` (`task-sealed-findings`).

## Next action

- Let `OCMA-P3` `Phase 1` finish and lock; report the preregistered `M3 − M0` contrast, then the writer-timeout sensitivity (Amendment `v2.4`) and the attack audit (Amendment `v2.3`), both exploratory.
