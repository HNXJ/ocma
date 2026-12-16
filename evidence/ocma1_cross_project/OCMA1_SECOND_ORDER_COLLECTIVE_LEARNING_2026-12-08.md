# OCMA-1 Second-Order Adaptive Improvement: The Collective Learning Chapter (`2026-12-08`)

- **Scope & Epistemic Boundary:** Documents the `2026-12-08` portfolio-wide **Collective Learning Chapter** as a natural-work case of **second-order adaptive improvement** within `OCMA-1` [@ocma1preprint; @ocma2026repo]. Frozen double-blind `paper/ocma1/` (`main.tex`, `main.pdf`, `refs.bib`), `OCMA-0` [@nejat2026ocma0], `J24.1`, and held `OCMA-2` benchmarks (`Exp C`, `D96`, `MSEC-Eval-1`, `AG-ODR`) remain untouched.
- **Public Firewall:** `Omission` [@omission2026method] is cited strictly for verification methodology and harness friction; zero unpublished scientific effects or local host paths are included.

---

## 1. Two-Order Architecture in `OCMA-1` (`obs`)

`OCMA-1` demonstrates two coupled closed loops operating over authentic scientific and engineering work:
1. **First-order autonomous advancement (`PREE` + `GDSS` + `NO_FORMATION`):** Individual repositories advance persistent scientific/engineering objectives via objective elaboration, adaptive horizons (`ADAPTIVE_HORIZON.md`), and independent non-writer verification (documented across 7 natural cases in `OCMA1_NATURAL_CASE_PORTFOLIO_AND_METHODOLOGY_2026-12-08.md`).
2. **Second-order collective adaptive improvement:** Following portfolio deployment of the autonomy triad (anti-*yes-trapping*, anti-*goal-tripping*, anti-*early-stopping*), diverse consumer sessions independently critique the shared infrastructure from operational traces, preserve disagreements in `Jynx` [@jynx2026knowledge], and consolidate verified improvements into `Jarness` [@jarness2026harness], `Jynx`, and `OCMA` [@ocma2026repo].

---

## 2. Six Independent Contributions & Provenance (`obs`)

All six submissions are preserved in the private collective knowledge store (`knowledge/collective_learning/2026-12-08/`):

| Contributor | Preserved File | Origin Branch & Commit | Model / Environment | Key Evidenced Findings |
|---|---|---|---|---|
| **OCMA** [@ocma2026repo] | `ocma.md` | `ocma` dev trace | Antigravity / Gemini | Risk-proportional verification (`S_state`/`S_docs`/`S_code`), `artifacts_check.py` `Stamp:` external-SHA bug, `formations/` deduplication, `work_scroll` structured costs |
| **JNWB** [@jnwb2026repo] | `jnwb.md` | `jnwb` dev trace | Antigravity / Gemini | `~267 s × 2` full-suite runs on 0 library-line edits; `24%` (`6/25`) state-stamp coupling commits; `207`-test critic run missed `6` contract failures in `4` other files |
| **Jomission** [@jomission2026repo] | `jomission.md` | `jomission` dev trace | Antigravity / Gemini | `44%` (`11/25`) `sealed_in` commit churn; standing chain authorization ($\mathcal{A}_{\mathrm{chain}}$) with family-boundary stops; zombie `Auth N0` handout; `AG-ODR` vs `PREE+GDSS` |
| **Omission** [@omission2026method] | `omission.md` | private-empirical trace | Claude (separate model family) | Method-only: `~40 min` full gate for 1-row ruling; Claude-specific shell hook friction vs shared `active_bytes` bloat; digit-provenance tests + premise receipts |
| **JaxFNE** [@jaxfne2026repo] | `jaxfne.md` | `jaxfne` dev trace | Antigravity / Gemini | `~25 min` broad suite on doc commits; `ACCEPT` LLM review missed `14+8=24` arithmetic/bib errors while catching `5` P1 bugs; `posture` double-bind on maintenance repos |
| **jcritic / jchat** | `jchat.md` | `jchat` dev trace | Antigravity / Gemini | `31%` (`56/181`) `Jarness` and `39%` (`41/104`) `Jynx` state-only commits; `21,662 B` rule duplication; Jynx 5 Intellectual Modes; owner-anchored rubric & 3-number score |

### Preserved Disagreements & Environment Separation (`interp`)
- **Model-specific vs. general harness friction:** Separating Claude (`omission.md`) from Antigravity/Gemini submissions isolates shell-hook style friction (`1,331` style interventions in `adaptive_budget.py`) from universal bottlenecks (`active_bytes` bloat, whole-suite gating on doc commits, state-stamp churn, brittle verbatim-prose assertions).
- **`AG-ODR` vs. `PREE+GDSS` (`jomission.md` vs. `ocma.md`):** Preserved as an explicit empirical hypothesis; `AG-ODR` is recorded in `formations/ADAPTIVE_HORIZON.md` §7 as `PROSPECTIVE / NOT_RUN`.
- **Standby vs. continuation (`jaxfne.md`):** Resolved by encoding explicit repository `posture` (`active | maintenance_only | frozen`).

---

## 3. Measured Before/After Integration Metrics (`obs`)

| Repository | Target SHA (`main == dev`) | Measured Before | Measured After | Verification Evidence |
|---|---|---|---|---|
| **Jarness** [@jarness2026harness] | `ba8836909ae28f01bdfd1e13089bf50c172e1c2f` | `active_bytes = 21,662 / 24,000 B` (`90.3%`), `t_gate_s = unknown`, `Stamp:` external-SHA regex bug, L0 `rules.md` | `active_bytes = 17,805 / 24,000 B` (`74.2%`, `-3,857 B` / `-17.8%`), `release_check --tier {full,docs}` + `t_gate_s = 136.232 s`, `Stamp:` regex fixed (`71/71` selftest), L0 `rules.md` untouched | `release_check.py` `RELEASE OK` (`1056 passed`), `checks_git` `5/5`, `artifacts_check` `ACCEPT`, reviewer `19ec0190 ACCEPT` |
| **Jynx** [@jynx2026knowledge] | `be20ee9348dd430897d60603bfbb284cb83b9fe9` | `11` unmerged/extra branches, stale `Auth N0` handout, `PORTFOLIO_LEARNING_LOOP.md` restating rules | `0` extra branches (`11` retired cleanly with `CCT` [@cct2026charter] + all `6` submissions preserved), 5 Intellectual Modes codified, `valid_as_of_sha` + `retired_holds`, `INDEX.md` `1,734 B` | `pytest scripts/tests/` (`362 passed`), `secret_scan` `PASS`, `artifacts_check` `ACCEPT`, reviewer `8bffa3c7 ACCEPT` |
| **OCMA** [@ocma2026repo] | `dev` (Phase 3 seal) | `1` unmerged branch (`_temp_adaptive_portfolio_20261205`), duplicated `formations/` prose, untyped `work_scroll` costs | `0` extra branches, `formations/README.md` single canonical home + `AG-ODR` prospective arm, `work_scroll` `handoff` + finite non-negative `costs`, canonical `paper/references.bib` | `pytest tools/` (incl. `test_portability_guard.py`, `test_claim_remap.py`, `test_references.py`, `test_work_scroll.py`, `test_formations.py`), `artifacts_check` `ACCEPT` |

---

## 4. Epistemic Classification: Proposed vs. Implemented vs. Verified vs. Productivity (`obs`)

| Change | Proposed | Implemented | Verified Operational | Demonstrated Productivity |
|---|---|---|---|---|
| Always-loaded rule compaction & `posture` / $\mathcal{A}_{\mathrm{chain}}$ / `S_code`–`S_docs`–`S_state` | All 6 submissions | `jarness@main@ba88369` | `1056 passed`, `17,805 B`, reviewer `19ec0190 ACCEPT` | `NOT_YET_DEMONSTRATED` (consumer adoption `PLANNED`) |
| `artifacts_check.py` `Stamp:` fix & `release_check --tier` | `ocma.md`, `jnwb.md`, `omission.md` | `jarness@main@ba88369` | Selftest `71/71`, `test_release_check` `7/7` | `NOT_YET_DEMONSTRATED` |
| Jynx 5 Modes, handout `retired_holds`, 11-branch retirement | `jchat.md`, `jomission.md`, `ocma.md` | `jynx@main@be20ee9` | `362 passed`, `secret_scan` `PASS`, reviewer `8bffa3c7 ACCEPT` | `NOT_YET_DEMONSTRATED` |
| `OCMA` `formations/` deduplication, `work_scroll` costs/handoff, `paper/references.bib` | `ocma.md`, `jchat.md` | `ocma@dev` (Phase 3) | `pytest tools/` + independent reviewer | `NOT_YET_DEMONSTRATED` |
| Controlled `AG-ODR` vs `PREE+GDSS` & `MSEC-Eval-1` superiority | `jomission.md`, `ocma.md` | `ADAPTIVE_HORIZON.md` §7 (`PROSPECTIVE`) | `HELD / NOT_RUN` (`OCMA-2`) | `HELD / NOT_RUN` (`OCMA-2`) |

- **Non-claim & adoption ledger:** Downstream consumer productivity gains after deploying `jarness@main@ba88369` and `jynx@main@be20ee9` remain `PLANNED / NOT_YET_MEASURED` (deployment telemetry receipts are archived in a private archive). Comparative superiority claims remain strictly reserved for held `OCMA-2` benchmarks (`Exp C` negative result [@ocma2026repo], `D96`, `MSEC-Eval-1`, `AG-ODR`).
