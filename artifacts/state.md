# state

Stamp: ocma@dev · 2026-12-16 (`OCMA-P2` preserved untouched at `17b1fc0f` [`paper/ocma_p2/main.pdf`, SHA-256 `aef207d9...`]; `OCMA-P3` prospective empirical replication specification preregistered at `paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md` with `JNWB v0.3.1` [`667b5d44`] and 10 live-verified DANDI datasets [`P3-01` calibration anchor; `P3-02`–`P3-10` prospective cohort; `Phase 0` subset `P3-09`, `P3-08`, `P3-02`])

Frozen (owner 2026-11-23): J24.1 IDs/scores/glossary, council outputs, signed criteria, historical results, OCMA-0. Posture (`2026-12-16`): unified `OCMA-P2` manuscript (`JaxFNE` + `JNWB` + `OCMA`); executable ontology maintenance & prospective application; `OCMA-2/3` holds (`Exp D`/`D96`, `MSEC-Eval-1`, `AG-ODR`, 3-arm reviewer comparison) preserved; `JNWB v0.2.20` released (`d6c98b01`, tag `4f3c0ec3`); `Jomission OPEN-81..85`/`seed 2026`/`Auth C`/`EPH-2` & empirical firewall intact.

CI: none (`gh api .../actions/workflows` total_count 0); push gate = local suite + independent review.

## Works (with evidence)

- **`ocma-tournament-preegdss` v1 & Seal (`9f810d6`, `2026-12-14`):** Added `formations/ocma-tournament-preegdss/README.md` + `test_formations.py` (`8 passed`), and merged `_temp_jnwb_p52_pree_gdss` (`JNWB_030` `p5.0–p5.2` addendum), `_temp_jnwb_p52_trajectory` (`JNWB_P52_TOURNAMENT_TRAJECTORY_2026-12-14.md`), and `_temp_ocma_draftf_v5_case` (relocated to `jynx` archive on `2026-12-15`) for owner-authorized `dev == main` seal.

- **JNWB 0.3.0 Model-Conditioned Efficiency & Reliability Transfer (`jnwb@dev@55286ff4`, `2026-12-13`):** Integrated `evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md` covering Exp. 1 (`18` tasks, `162` executions) and Exp. 2 (`12` tasks, `216` executions, `191 passed` in OCMA suite).

- **Three-Tier Ontology, Falsifiable Agency Laws & Held Protocol Readiness (`2026-12-10`):** Preserved negative `JaxFNE@0b5a5556` audit without expanding `tools/ontology_graph.py` or `Jarness`; added 3-tier `L-Rep`/`L-Exec`/`L-Dec` separation, upgraded `CL-1`..`CL-3` with assumptions/domains/counterexamples/estimands/discriminating experiments (`OCMA23_SCIENTIFIC_CONSOLIDATION_AND_THEORY_2026-12-09.md`), wrote held `ONT-SEP-1` + `Exp E-Oracle` (`A2_blind_repair`) + `D96` natural-queue readiness (`EXP_EORACLE_AND_D96_READINESS_2026-12-10.md`), and consolidated `paper/ocma23/`.

- **OCMA Programme Review, Consolidation & Prospective Audit (`2026-12-09`):** Audited `JaxFNE@0b5a5556` Cycle 3 (`0` pre-review catches, `48/86` `core_checks` FP, `82` unchecked `CL/AT` rows [`6` `CL-*` `at_head: false`], `5.28s` vs `0.07s`), `JNWB@d6c98b01`, and `Jomission@df7acd8f` (`PROSPECTIVE_ONTOLOGY_UTILITY_EMPIRICAL_AUDIT_2026-12-09.md`). Fixed `tools/ontology_graph.py` (`Qualifies FAIL` -> `INVALIDATED_BY_CONTRADICTION`/`STALE_VERSION`; `test_ontology_graph.py` `13 passed`), `probe_v6_falsify.py` (`_parse_pytest_exec_seconds`; `test_ocma3_v2_harness.py` `12 passed`), `test_clustered_cis.py` (explicit `pytest.skip`), and `EXP_D_PROSPECTIVE_PROTOCOL_2026-12-07.md`. Synthesized 3-law agency theory, 5-stage discovery loop, and held `OCMA-2/3` programme (`OCMA23_SCIENTIFIC_CONSOLIDATION_AND_THEORY_2026-12-09.md`). Reconciled `paper/ocma23/` (`CHECKLIST_OK total=100 closed=9`), `README.md`, `formations/`, `cases/`, `configs/ocma-jnwb.json`, and removed duplicate `artifacts/ref/adaptive_organization_research_2026-12-05.md` + `paper/ocma23/refs.bib`.

- **JaxFNE PREE+GDSS Cycle 3 (`jaxfne@dev@561d4ef5` / `fb20adc2`, `2026-12-09`):** Integrated Cycle 3 receipt (`JAXFNE_PREE_GDSS_CYCLE3_2026-12-09.md`): `broad --no-stamp` (`9,055 passed, 55 skipped`, `11/11` lanes in `24m45s`), live GPU (`5 passed`), `JNWB@8a802dd4` 7-series round-trip, `ontology_graph.py` (`209` props, `336` rels, `86` `STALE_VERSION`), and `cable_filter_sources` `-expm1` fix. `paper/` untouched (`0` diff vs `59fb5c77`).

- **OCMA-1 `G-2` DPR10 Closure (`6e99b3e`, `2026-12-13`):** Resolved DPR10 Minors #4/#6/#7 & DPR9/Fig 5C; `main.pdf` (`a44e27b7`, `12` pp.), `supplement.pdf` (`bdbfc3c2`, `6` pp.), `0` errors/overfulls; critic `e42572f9` `ACCEPT`. Prior 2026-12-08/09 milestones (`JaxFNE` Cycle 3, `OCMA-1` closure `fa7e5100`, `L2` audits) in git.

## Broken or in flight

- Case `jnwb` (OCMA-N24): scaffolding at `cases/jnwb/council/r1/` (`ee22c93`), council not started. Round 4 (`R4-1`) paused (`T-26`).
- Open: `P-1` (`task-ocma-unified-paper`), `P-5`, `P-4`. R4 backup preserved in private archive.

## Next action

- `P-1` / `task-ocma-unified-paper`: `OCMA-P2` preserved at `17b1fc0f` for owner assessment; `OCMA-P3` prospective protocol (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`) awaiting owner authorization before `Phase 0` execution. `G-3` stays open (`T-22` at `bc5881e`).
- Follow `Jomission` `H_CL1_T3` Stage 1 & `JNWB` `0.2.20` Wave 3; collect natural tasks/total costs for held `D96`.
