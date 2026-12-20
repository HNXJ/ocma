# state

Stamp: ocma@dev@df006a1 · 2026-12-20 (`v0.1.0` Zenodo release metadata candidate prepared on `dev` at `7d80a25`: title `"OCMA: Ontology-Constrained Multi-Agent Research Workflows"`, `CITATION.cff`/`.zenodo.json`/`README.md`/`NOTICE` aligned; awaiting exact-SHA owner authorization for `main` promotion + GitHub Release `v0.1.0`; `OCMA-P3` `Phase 0` running independently)

Frozen (owner 2026-11-23): J24.1 IDs/scores/glossary, council outputs, signed criteria, historical results, OCMA-0. Posture (`2026-12-16`): unified `OCMA-P2` manuscript (`JaxFNE` + `JNWB` + `OCMA`); executable ontology maintenance & prospective application; `OCMA-2/3` holds (`Exp D`/`D96`, `MSEC-Eval-1`, `AG-ODR`, 3-arm reviewer comparison) preserved; `JNWB v0.2.20` released (`d6c98b01`, tag `4f3c0ec3`); `Jomission OPEN-81..85`/`seed 2026`/`Auth C`/`EPH-2` & empirical firewall intact.

CI: none (`gh api .../actions/workflows` total_count 0); push gate = local suite + independent review.

## Works (with evidence)

- **Prospective Multidimensional Evaluation Amendment (`ocma@dev@df006a1`, `2026-12-20`):** Established `method/review_rubric.md` as the single canonical home for orthogonal $\mathcal{Q}=(V,E,C)$ + Communication (uncalibrated, no new numerical thresholds; preserves `20-20-20-20-20` rubric, historical scores, and frozen `OCMA-P3` endpoints), updated `formations/ocma-research/README.md` (Steps 6, 8, 10: claim-narrowing inflation tracking & corrective/evidential/scientific advancement), and passed `check_config.py`, `tools/` pytest (`100 passed in 28.31s`), and independent non-writer `OCMA & Jarness Consistency Auditor` (`VERDICT: ACCEPT`).

- **`OCMA-P3` `Gate 4 v2.2b` Single-Shot `PASS` (`ocma@dev@043c350`, `2026-12-20`):** Executed frozen single-shot protocol (`seed=20261220`, `ADJUDICATION_PROMPT_V2_2` `e954e4ad...`, `smoke=6aeeb026...`, `locked=837aebd1...`, `timeout_s=420`, `retries=0`, `R1=agy/gemini-helium-high`, `R2=agy/gemini-4-neon-high`). Stage A `8/8` valid; Stage B `24/24` valid with `TPR=1.0000` (`12/12`, 95% CI `[0.7354, 1.0000]`, `2/2` all 6 defect classes), `FPR=0.0000` (`0/12`, 95% CI `[0.0000, 0.2646]`), `kappa=1.0000`, `both_right=24`, `both_wrong=0`, `0` invalid/transport errors, `56/56` `agy` requests settled, `$0.00` overage (`PHASE0_INTERIM_CHECKPOINT.md` §8). `Phase 0` unblocked.

- **`OCMA-P3` P0 Expenditure Guard & P1 Amendment `v2.0` Zero-Cost Prep (`2026-12-17`):** Implemented fail-closed 3-channel `tools/expenditure_guard.py` (`requests` / `AIU credits = nano_aiu/1e9` / `USD overage`; `11` adversarial tests in `tools/test_expenditure_guard.py`) empirically calibrated against Dec 1–17 Copilot billing (`188.98` included AIU credits `≈$1.89`, `$0.00` overage; `77 vs 48` overrun preserved as request-count defect), built zero-cost validated full-file `Gate 4 v2.0` benchmark (`paper/ocma_p3/gate4_v2_benchmark.py`, `tools/test_gate4_v2_benchmark.py`: `4` disjoint smoke + `24` locked paired-counterfactual full-file packets, SHA-256 pinned in `EXPERIMENTAL_SPECIFICATION.md` Amendment `v2.0`), and added the canonical 9-anchor **Epistemic Mindset Space (EMS)** spec (`method/epistemic_mindset_space.md`). Zero paid calls executed; `P3` paid `v2.0` calibration and `P4` `Phase 1` remain HELD.

- **`ocma-tournament-preegdss` v1 & Seal (`9f810d6`, `2026-12-14`):** Added `formations/ocma-tournament-preegdss/README.md` + `test_formations.py` (`8 passed`), and merged `_temp_jnwb_p52_pree_gdss` (`JNWB_030` `p5.0–p5.2` addendum), `_temp_jnwb_p52_trajectory` (`JNWB_P52_TOURNAMENT_TRAJECTORY_2026-12-14.md`), and `_temp_ocma_draftf_v5_case` (relocated to `jynx` archive on `2026-12-15`) for owner-authorized `dev == main` seal.

- **JNWB 0.3.0 Model-Conditioned Efficiency & Reliability Transfer (`jnwb@dev@55286ff4`, `2026-12-13`):** Integrated `evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md` covering Exp. 1 (`18` tasks, `162` executions) and Exp. 2 (`12` tasks, `216` executions, `191 passed` in OCMA suite).

- **OCMA Programme Consolidation & Held Readiness (`2026-12-09`–`2026-12-10`):** Completed 3-tier `L-Rep`/`L-Exec`/`L-Dec` separation, cross-project audit (`JaxFNE@0b5a5556`, `JNWB@d6c98b01`, `Jomission@df7acd8f`), `tools/ontology_graph.py` & `probe_v6_falsify.py` fixes, and `EXP_EORACLE_AND_D96_READINESS_2026-12-10.md` (details in `git log`).
- **JaxFNE Cycle 3 & OCMA-1 DPR10 (`2026-12-09`–`2026-12-13`):** Integrated `JaxFNE` Cycle 3 receipt (`9,055 passed`, `jaxfne@dev@561d4ef5`); closed `OCMA-1 G-2` DPR10 (`6e99b3e`, critic `ACCEPT`). Prior 2026-12-08/09 milestones in git.

## Broken or in flight

- `OCMA-P3` `Phase 0` (`M0–M3`, `<= $55.00` Claude USD) in flight following `Gate 4 v2.2b` `PASS` (`24/24`); `Phase 1` (`<= $240.00`, `n=6`) remains gated on `Phase 0` Go/No-Go + independent `ACCEPT`. Legacy `v1` `6` failed attempts and retired `v2.0`/`v2.2` (`seed=20261217`) preserved verbatim.
- Case `jnwb` (OCMA-N24): scaffolding at `cases/jnwb/council/r1/` (`ee22c93`), council not started. Round 4 (`R4-1`) paused (`T-26`).
- Open: `P-1` (`task-ocma-paper`), `P-5`, `P-4`. R4 backup preserved in private archive.

## Next action

- `P-1` / `task-ocma-paper`: Execute `OCMA-P3` `Phase 0` (`M0–M3`, `<= $55.00`) and independent `Gate 6` audit before proceeding to `Phase 1` (`n=6`, `<= $240.00`); `OCMA-P2` (`paper/ocma-p2/README.md` placeholder, dual strict gates + `OCMA-RF100`) ready for owner declarations/assessment. `G-3` stays open (`T-22` at `bc5881e`).
- Follow `Jomission` `H_CL1_T3` Stage 1 & `JNWB` `0.2.20` Wave 3; collect natural tasks/total costs for held `D96`.
