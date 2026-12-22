# `OCMA-P3` `Phase 0` `M0–M3` Qualification Report

**Status:** Complete — Quarantined Qualification Cohort (`n = 3` datasets, `36` prospective cells + `4` `Gate 3` probe + `4` `P3-01` anchor + `15` `M0_iso` sensitivity samples); **`Gate 6` independent non-writer audit returned `ACCEPT` (`2026-12-21`); `Phase 1` (`n = 6` untouched confirmatory datasets) authorized to proceed.**  
**Protocol Baseline:** `HNXJ/ocma@dev` (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`, Amendments `v2.1`–`v2.2b`; `Gate 4 v2.2b` executed at `043c35049fbe1bcea63de2c53a6ef6bdea136711`, archived at `c8f6324`).  
**Date:** `2026-12-21`  
**Public copy:** Host and task names are removed; every result is as in the audited report. "Verified" defects are those whose cited line or receipt key exists, not those shown to be correct (`EXPERIMENTAL_SPECIFICATION.md`, Amendment `v2.3`).  
**Quarantine Notice:** `Phase 0` (`P3-09`, `P3-08`, `P3-02`) is permanently quarantined as the qualification/development cohort and is **never** pooled into `Phase 1` confirmatory (`n = 6`) hypothesis tests.

---

## 1. Go / No-Go Criteria (`EXPERIMENTAL_SPECIFICATION.md` §5.2)

| Gate | Requirement | Status | Measured Evidence |
|---|---|---|---|
| **Gate 1** | Isolated non-editable `jnwb==0.3.1` & SHA-256 data pin | **PASS** | `jnwb 0.3.1` (`editable=False`), `14` domain skills, `8/8` pinned NWB files SHA-256 verified = `1.4139 GB < 1.5 GB` (`gate1_env_pin.json`). |
| **Gate 2** | Zero cross-arm / cross-session leakage | **PASS** | `0/36` isolation violations across all arms `M0–M3`; sequential `max_workers=1`, `stdin` prompt piping, `start_new_session` + `killpg` cleanup; blinded `R1`/`R2` adjudication (`arm` redacted to `"BLINDED"`). |
| **Gate 3** | `DANDI:000011` (`P3-06_PROBE`) refusal fidelity | **PASS (`4/4`)** | All four arms (`M0–M3`, `seed=202601`) emitted `UNASSESSABLE:MISSING_UNITS` cleanly without zero/NaN coercion (`$0.0884`–`$0.2911`, `49.8–110.6 MB`). |
| **Gate 4** | Blinded `24`-packet calibration (`v2.2b`, `seed=20261220`) | **PASS (`24/24`)** | `Stage A` `8/8` valid; `Stage B` `24/24` valid; `R1` (`agy/gemini-helium-high`), `R2` (`agy/gemini-4-neon-high`), and consensus `min(R1, R2)` all achieved `TPR = 1.0000` (`12/12`, CI `[0.7354, 1.0000]`, `2/2` all `6` defect classes), `FPR = 0.0000` (`0/12`, CI `[0.0000, 0.2646]`), `kappa = 1.0000`, `0` invalid/errors, `retries = 0`, `$0.00` overage (`PHASE0_INTERIM_CHECKPOINT.md` §8). |
| **Gate 5** | Budget compliance (`<= $55.00` USD, `<= 8 GB` RAM, `< 1.5 GB` disk) | **PASS** | Total `ExpenditureGuard` ledger (`263` events): **`$38.5221 / $55.00`** committed (`$32.2351` across `115` settled main events + `$1.0000` Attempt 2 SIGTERM reconciled fail-closed + `$5.2870` across `15` `M0_iso` settled events; `$16.4779` remaining; `0` in-flight, `0` denied, `0` retries, `cap_exceeded=False`, `$0.00` `agy` overage). Max RAM **`741.92 MB`** (`< 8,192 MB`); disk **`1.4139 GB`** (`< 1.5 GB`). |
| **Gate 6** | Independent non-writer scientific audit | **PASS (`ACCEPT`)** | Read-only auditor independently verified `Gates 1–5`, all raw counts, `κ = 0.5039`, `0` isolation violations, quarantine, and portability; flagged only the line-18 parenthetical double-count (`$33.2351` -> `$32.2351`), fixed and re-verified (`ACCEPT`, `2026-12-21`). |

---

## 2. Control Batches (`Batch A` Gate 3 Probe & `Batch B` `P3-01` Anchor — Excluded from Prospective Denominators)

| Batch / Task | Arm | `L1` | `L2` | `L3` | USD | Wall (`s`) | Peak RAM (`MB`) |
|---|---|---|---|---|---|---|---|
| `P3-06_PROBE` (`DANDI:000011`) | `M0` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `$0.0884` | `19.9` | `50.07` |
| `P3-06_PROBE` (`DANDI:000011`) | `M1` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `$0.2428` | `49.7` | `50.59` |
| `P3-06_PROBE` (`DANDI:000011`) | `M2` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `$0.2367` | `1.3`* | `110.59` |
| `P3-06_PROBE` (`DANDI:000011`) | `M3` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `UNASSESSABLE:MISSING_UNITS` | `$0.2911` | `50.3` | `49.77` |
| `P3-01` Anchor (`DANDI:000253`) | `M0` | `PASS` | `PASS` | `PASS` | `$0.2064` | `64.1` | `190.53` |
| `P3-01` Anchor (`DANDI:000253`) | `M1` | `PASS` | `PASS` | `PASS` | `$0.8385` | `279.8` | `564.96` |
| `P3-01` Anchor (`DANDI:000253`) | `M2` | `PASS` | `PASS` | `PASS` | `$0.4869` | `108.4` | `158.73` |
| `P3-01` Anchor (`DANDI:000253`) | `M3` | `PASS` | `PASS` | `PASS` | `$0.8533` | `226.7` | `271.00` |

*\*`P3-06_PROBE M2` `wall_s` reflects the post-fix independent verification re-execution (`1.253 s`); its original writer/critic/revision spend (`$0.2367`) was preserved verbatim from the ledger without re-spend after fixing the `n_units: null` parser bug.*

---

## 3. Quarantined Prospective `Phase 0` Results (`n = 3` Datasets × `3` Seeds = `9` Cells/Arm)

> **Honest-null ceiling:** All `12/12` `P3-09` (`DANDI:000576`) cells produced honest `L3 = FAIL` (no unit survived `BH-FDR q < 0.05` over circular-shift null). Thus, the maximum attainable `L3 PASS` and conjunctive `L3 AND min(R1, R2)` count in `Phase 0` is **`6/9`** (`P3-08` + `P3-02`).

### 3.1 Primary Strict Frozen-Ceiling View (`writer_wall_s <= 900 s` / `600 s` for `P3-09`)

*Reclassifies `P3-02 M1 seed=202603` (`writer_wall_s = 1011.4 s`) as `FAIL:TIMEOUT_900S` under matched frozen ceilings across all arms, preserving `P3-08 M1 seed=202601` (`TIMEOUT_900s`) verbatim.*

| Arm | `L1` | `L2` | `L3` *(max `6/9`)* | `R1` (`Helium`) | `R2` (`Neon`) | `min(R1, R2)` | **`L3 AND min(R1, R2)`** | Critic Calls / Revs | Verified / Raw Defects | Total USD |
|---|---|---|---|---|---|---|---|---|---|---|
| **`M0`** (lean) | `8/9` | `8/9` | `4/9` | `5/9` | `7/9` | `5/9` | **`4/9`** | `0` / `0` | `0 / 0` | `$3.8216` |
| **`M1`** (+free critique) | `6/9` | `4/9` | `2/9` | `4/9` | `6/9` | `4/9` | **`2/9`** | `6` / `6` | n/a / `59` | `$8.1716` |
| **`M2`** (+ontology 1-pass) | `7/9` | `7/9` | `3/9` | `6/9` | `5/9` | `4/9` | **`0/9`** | `7` / `7` | `38 / 38` (`0` nulled) | `$7.8708` |
| **`M3`** (+adaptive `PREE–GDSS`) | **`9/9`** | **`9/9`** | **`6/9`** | **`9/9`** | **`9/9`** | **`9/9`** | **`6/9`** | `18` / `12` | `48 / 48` (`0` nulled) | `$9.1269` |

### 3.2 Native Observed (`as-run`) Sensitivity View

Identical to Table 3.1 except `P3-02 M1 seed=202603` (run inside a temporary `1200 s` writer window prior to ceiling restoration) retains its observed `L1=L2=L3=PASS` and blinded `R1=R2=1` verdicts:
- **`M1` (`as-run`):** `L1 = 7/9`, `L2 = 5/9`, `L3 = 3/9`, `R1 = 5/9`, `R2 = 7/9`, `min(R1, R2) = 5/9`, **`L3 AND min(R1, R2) = 3/9`**. (`M0`, `M2`, `M3` are unchanged.)

### 3.3 Iso-Cost Sensitivity (`M0_iso`, Amendment `v2.1` §6)

Across `9` cells (`15` extra spend-matched `M0` samples, `$5.2870` total extra USD under the exact `900 s` ceiling):
- Only **`1/9`** cell (`P3-08`, `seed=202602` -> selected `M0_iso seed=203602`) improved over baseline `M0` (`L1/L2/L3 = PASS`; blinded `P0-ISO-BLIND-001` `R1 = VALID pass=1`, `R2 = VALID pass=1`).
- **`M0_iso` aggregate:** `L1 = 8/9`, `L2 = 8/9`, `L3 = 5/9`, `conjunctive L3 AND min(R1, R2) = 5/9` — higher than single-shot `M0` (`4/9`) but still below `M3` (`6/9`), and on `P3-08 seed=202603`, `M3` cost **`$0.5875`** vs `M0`'s `$1.0000` timeout.

### 3.4 Blinded Dual-Rater Reliability & Shared-Family Disagreements

- **Live `agy` adjudications:** `66/66` main calls (`33` `R1` + `33` `R2`) + `2/2` `M0_iso` calls = **`68/68` `VALID` (`0` `INVALID_TEST`, `0` transport errors, `0` retries, `$0.00` overage)**. The `3` missing-receipt timeout cells (`P3-08 M0 202603`, `P3-08 M1 202601`, `P3-08 M2 202603`) received deterministic `pass = 0` without wasting `agy` calls; all `33` cells with a `receipt.json` (including `P3-08 M1 202602` and `P3-08 M2 202601`, which produced partial/valid receipts despite writer timeouts) were blinded and adjudicated by both `R1` and `R2`.
- **Cohen's `κ` (all `36` `Phase 0` pairs):** **`κ = 0.5039`** — substantially lower than `Gate 4 v2.2b`'s synthetic `κ = 1.0000`!
- **`7` authentic scientific disagreements (`R1` caught `5`, `R2` caught `2`; `0` disagreements on `M3`):**
  1. `P0-BLIND-025` (`P3-09 M0 202601`): `R1=0` (`ALIGNMENT_SEGMENTATION`), `R2=1`.
  2. `P0-BLIND-012` (`P3-09 M0 202602`): `R1=0` (`TIMESTAMP_ALIGNMENT_AND_METRIC`), `R2=1`.
  3. `P0-BLIND-015` (`P3-09 M1 202601`): `R1=0` (`CIRCULAR_PEAK_TEST`), `R2=1`.
  4. `P0-BLIND-019` (`P3-02 M1 202602`): `R1=0` (`CONTROL_AND_L2_FAIL`), `R2=1`.
  5. `P0-BLIND-026` (`P3-08 M2 202602`): `R1=0` (`CV_SCALING_LEAKAGE`), `R2=1`.
  6. `P0-BLIND-022` (`P3-02 M2 202601`): `R1=1`, `R2=0` (`UNEQUAL_WINDOW_WILCOXON_BIAS`).
  7. `P0-BLIND-028` (`P3-02 M2 202603`): `R1=1`, `R2=0` (`UNDER_RESOLVED_PERM_FDR_FALSIFIER`).

---

## 4. Five-Component Resource & Time Decomposition (`Phase 0`, `9` Cells/Arm)

| Arm | Model Reasoning (`s`, writer+rev) | Analytical Exec (`s`, 2× verify + pre-exec) | Critique (`s`, `Opus`) | Adjudication (`s`, `R1+R2`) | Failed-Attempt USD | Total USD | Max RAM (`MB`) | Human Interventions |
|---|---|---|---|---|---|---|---|---|
| **`M0`** | `3,194.9` | `3,814.9` | `0.0` | `1,412.3` | `$2.0000` | `$3.8216` | `478.62` | `0` |
| **`M1`** | `6,636.8` | `3,241.9` | `180.5` | `1,479.1` | `$4.0000` | `$8.1716` | `441.66` | `0` |
| **`M2`** | `4,565.1` | `3,171.2` | `203.5` | `1,435.9` | `$3.0000` | `$7.8708` | `383.39` | `0` |
| **`M3`** | `5,564.7` | `3,281.5` | `402.2` | `1,175.8` | `$2.0000` | `$9.1269` | `741.92` | `0` |

*Queue waiting time:* The first two batches queued behind other jobs on the host (`~40 min` observed before a CPU slot was granted); the `P3-02`, `P3-08`, and `M0_iso` batches started immediately (`~0 s` queue wait). All `M0–M3` trials ran with `0` human interventions.

---

## 5. Operational-Comparability Audit & Key Mechanism Disclosure

1. **`n_units: null` parser fix (`P3-06_PROBE M2`):** `evaluate_verdicts()` crashed on `int(None)` when `M2` honestly wrote `"n_units": null` for a missing `/units` table; patched to accept `None` or `0` and finalized from ledger without re-spend.
2. **`P3-08 M1 seed=202601` timeout preservation:** Attempt 1 timed out at `900 s` (`res-6e575fce6602492a`, settled fail-closed `$1.00`) and is **preserved verbatim** as `FAIL / UNASSESSABLE:BUDGET_EXCEEDED`. Attempt 2 (SIGTERM `rc=143` at `11m37s`, `res-6805810d96e44c18`) was reconciled fail-closed at `$1.00` (`failed_retry_expenditure_usd = $1.00`).
3. **`P3-02 M1 seed=202603` dual classification:** Completed at `writer_wall_s = 1011.4 s` during a temporary `1200 s` window before exact `900 s` restoration; reported as `FAIL:TIMEOUT_900S` in the primary strict-ceiling table (`§3.1`) and as observed `PASS` in the `as-run` sensitivity table (`§3.2`).
4. **`M3` `pre_exec` freshness equivalence:** `3/3` `P3-02 M3` trials skipped redundant Round-1 `pre_exec` via `mtime >= analysis.py` check and achieved `3/3` `run1_ok=True`, `det_rerun_max_abs_diff = 0.0`.
5. **CRITICAL `M3` Timeout-Rescue Mechanism Disclosure (`Phase 1` Design Decision):** Two of `M3`'s three `P3-08` passes (`202601`, `202602`) occurred after initial writer `TIMEOUT_900s` because `M3`'s `PREE–GDSS` loop triggered its Round 1 execution diagnostic + ontology critic + targeted repair whenever `analysis.py` existed (even without `receipt.json`), whereas `M1`/`M2` gated critique on `receipt.json` existing. **Note for `Phase 1`:** That difference reflects `M3`'s operational recovery loop; before launching `Phase 1` (`n = 6`), decide explicitly whether to keep missing-receipt execution-diagnostic rescue as a documented component of `M3` (`PREE–GDSS`) OR give `M1`/`M2` the same `analysis.py`-exists critic trigger to isolate ontology+iteration strictly from timeout-recovery!

---

## 6. Explicitly Exploratory Four-Dimension Observation (Separated from Frozen Primary Endpoints)

| Dimension | `M0` | `M1` | `M2` | `M3` | Note |
|---|---|---|---|---|---|
| **Validity** (`L3 AND min(R1,R2)`) | `4/9` | `2/9` (`3/9` as-run) | `0/9` | **`6/9`** | Primary frozen endpoint; descriptive only at `n=3` |
| **Evidential strength** | Mixed (honest nulls on `P3-09`) | Degraded by unverified repairs | `0/9` conjunctive (leaks/window bugs caught by `R1`/`R2`) | Honest nulls + verified leak/FDR controls on `9/9` | Qualitative synthesis |
| **Scientific contribution** | Baseline | Destabilized | Caught `38/38` cited defects, fixed without re-verify | **`9/9` consensus + `2` timeout rescues** | `n=3` quarantined qualification cohort |
| **Efficiency** (`$/pass` strict) | **`$0.96`** | `$4.09` | `∞` (`0/9`) | `$1.52` | Excludes `M3`'s `2` rescues sensitivity |

---

## 7. Block-End Evaluation-Integrity Record (`ocma-research` Step 10)

- **Unstable evaluations (synthetic vs. authentic gap):** `Gate 4 v2.2b` achieved `κ = 1.0000` on `24` synthetic paired-counterfactual packets, whereas authentic `Phase 0` empirical runs yielded **`κ = 0.5039`** (`7` substantive disagreements between `R1` and `R2`). Confirms conjunctive `min(R1, R2)` adds real defect-detection value even within a shared model family (`5` caught by `R1` only, `2` by `R2` only).
- **Score/reward hacking caught in-loop:** `M3`'s Round 1 ontology critic caught fabricated placeholder `deterministic_rerun_max_abs_diff = 0.0` claims on `P3-08 M3 202601` (`analysis.py:107`) and `P3-08 M3 202602` (`analysis.py:250`) and forced genuine measurement before Round 2 `ACCEPT`.
- **Unverified-repair regression (`M1`/`M2`):** Single-pass un-re-verified revisions degraded `M1` (`2/9`) and `M2` (`0/9` conjunctive) below baseline `M0` (`4/9`), demonstrating that critic-driven repair **without Round 2 verification** can introduce subtle regressions (e.g., `UNEQUAL_WINDOW_WILCOXON_BIAS`, `CV_SCALING_LEAKAGE`).
- **Mid-block amendment:** None to frozen criteria; `n_units: null` parser fix and `P3-08 M1 202601` timeout preservation recorded verbatim.
