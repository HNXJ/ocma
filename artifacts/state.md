# state

Stamp: ocma@dev@04c1927 · 2026-12-17 (`OCMA-P2` updated with dual strict-gate + `OCMA-RF100` [`77/100` median, `46/74` criteria, judge $\alpha=0.9336$] at `paper/ocma_p2/main.pdf` [`863ffa40...`]; `OCMA-P3` `Phase 0` Stages 1–3 + `6`-attempt `Gate 4` diagnostic hold [Amendments `v1.3`–`v1.4`, `149` actual billed `1x` Copilot credits, construct-mismatch diagnosed, `Phase 1` held] banked at `paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` and `paper/ocma_p3/phase0_deterministic_summary.json`)

Frozen (owner 2026-11-23): J24.1 IDs/scores/glossary, council outputs, signed criteria, historical results, OCMA-0. Posture (`2026-12-16`): unified `OCMA-P2` manuscript (`JaxFNE` + `JNWB` + `OCMA`); executable ontology maintenance & prospective application; `OCMA-2/3` holds (`Exp D`/`D96`, `MSEC-Eval-1`, `AG-ODR`, 3-arm reviewer comparison) preserved; `JNWB v0.2.20` released (`d6c98b01`, tag `4f3c0ec3`); `Jomission OPEN-81..85`/`seed 2026`/`Auth C`/`EPH-2` & empirical firewall intact.

CI: none (`gh api .../actions/workflows` total_count 0); push gate = local suite + independent review.

## Works (with evidence)

- **`OCMA-P3` `Phase 0` Stages 1–3 + `Gate 4` Diagnostic Record (`2026-12-17`):** Logged Amendments `v1.1`–`v1.4` (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`) and banked sanitized receipts (`paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md`, `paper/ocma_p3/phase0_deterministic_summary.json`): isolated `PyPI jnwb==0.3.1` + `8` SHA-256 NWB assets (`1.4139 GB`); `Gate 3` `4/4` `UNASSESSABLE:MISSING_UNITS`; `P3-01` anchor `4/4` `L1=L2=L3=PASS`; repaired `Gate 2` (`0` isolation violations across `36/36` prospective runs; metered lower-bound Claude spend `$11.9957` with `9` unmetered timeouts). `Gate 4` (`6` attempts + `v1.4` DeepSeek `$0` probe `HTTP 429`; `149` actual billed `1x` Copilot credits [`152` incl. `3` smoke probes; `v1.4` billed `77`, `+29` over `48`-credit cap from Attempt #5 retries/resumptions]): `R2` (`copilot/kimi-k3`) passed `24/24` and is frozen; all `4` Copilot `R1` candidates failed (`mai-code-2-flash` `8/12` FP, `gpt-5.6-luna` `9/12` FP, `grok-4.7` `3` non-JSON preambles, `gpt-5.3-codex` `4/12` FP), diagnosing a `3–6` line stub calibration-packet construct mismatch (`Gate 4 = FAIL/HELD`, `0/36` adjudicated, `Phase 1` held). Full `pytest -q -rsx`: `166 passed, 2 skipped`.

- **`ocma-tournament-preegdss` v1 & Seal (`9f810d6`, `2026-12-14`):** Added `formations/ocma-tournament-preegdss/README.md` + `test_formations.py` (`8 passed`), and merged `_temp_jnwb_p52_pree_gdss` (`JNWB_030` `p5.0–p5.2` addendum), `_temp_jnwb_p52_trajectory` (`JNWB_P52_TOURNAMENT_TRAJECTORY_2026-12-14.md`), and `_temp_ocma_draftf_v5_case` (relocated to `jynx` archive on `2026-12-15`) for owner-authorized `dev == main` seal.

- **JNWB 0.3.0 Model-Conditioned Efficiency & Reliability Transfer (`jnwb@dev@55286ff4`, `2026-12-13`):** Integrated `evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md` covering Exp. 1 (`18` tasks, `162` executions) and Exp. 2 (`12` tasks, `216` executions, `191 passed` in OCMA suite).

- **OCMA Programme Consolidation & Held Readiness (`2026-12-09`–`2026-12-10`):** Completed 3-tier `L-Rep`/`L-Exec`/`L-Dec` separation, cross-project audit (`JaxFNE@0b5a5556`, `JNWB@d6c98b01`, `Jomission@df7acd8f`), `tools/ontology_graph.py` & `probe_v6_falsify.py` fixes, and `EXP_EORACLE_AND_D96_READINESS_2026-12-10.md` (details in `git log`).
- **JaxFNE Cycle 3 & OCMA-1 DPR10 (`2026-12-09`–`2026-12-13`):** Integrated `JaxFNE` Cycle 3 receipt (`9,055 passed`, `jaxfne@dev@561d4ef5`); closed `OCMA-1 G-2` DPR10 (`6e99b3e`, critic `ACCEPT`). Prior 2026-12-08/09 milestones in git.

## Broken or in flight

- `OCMA-P3` `Phase 0` `Gate 4` failed across `6` attempts (construct-validity mismatch in 4-line positive calibration stubs; `R2 = copilot/kimi-k3` frozen `24/24`; `0/36` Stage 3 runs adjudicated; `Phase 1` held pending owner authorization of Amendment `v2.0`).
- Case `jnwb` (OCMA-N24): scaffolding at `cases/jnwb/council/r1/` (`ee22c93`), council not started. Round 4 (`R4-1`) paused (`T-26`).
- Open: `P-1` (`task-ocma-unified-paper`), `P-5`, `P-4`. R4 backup preserved in private archive.

## Next action

- `P-1` / `task-ocma-unified-paper`: Await owner authorization of `OCMA-P3` Amendment `v2.0` (full-file `24`-packet `Gate 4` benchmark) before resuming paid adjudication (`Phase 1` held); `OCMA-P2` (`paper/ocma_p2/main.pdf`, dual strict gates + `OCMA-RF100`) ready for owner declarations/assessment. `G-3` stays open (`T-22` at `bc5881e`).
- Follow `Jomission` `H_CL1_T3` Stage 1 & `JNWB` `0.2.20` Wave 3; collect natural tasks/total costs for held `D96`.
