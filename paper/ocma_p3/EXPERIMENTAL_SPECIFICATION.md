# OCMA-P3 — Prospective Empirical Replication Experimental Specification

**Status:** Preregistered specification (`Gate 4 v2.2b PASS` `2026-12-20`; `Phase 0` `M0–M3` qualification on `P3-09`, `P3-08`, `P3-02` complete, `Gate 6 ACCEPT` `2026-12-21`, [PHASE0_M03_QUALIFICATION_REPORT.md](PHASE0_M03_QUALIFICATION_REPORT.md); `Phase 1` `n = 6` complete and independently audited `ACCEPT` `2026-12-22`, [phase1_final/PHASE1_M03_REPORT.md](phase1_final/PHASE1_M03_REPORT.md); `P3-01` quarantined as calibration anchor)  
**Date:** 2026-12-16  
**Pinned Software & Manuscript Baselines:**
- **OCMA-P2 Manuscript (Qualified Baseline):** External companion manuscript checkpoint (`paper/ocma-p2/README.md` public placeholder; historical git checkpoint `17b1fc0f`)
- **Empirical Analysis Substrate (Pinned):** `JNWB v0.3.1` (commit `667b5d44`, PyPI `jnwb==0.3.1`, Zenodo DOI `10.5281/zenodo.22949846`; `272` exported public symbols, `14` domain skills)
- **Methodological Framework:** Public `HNXJ/ocma` (`PREE+GDSS`, `W8`, `decision_tiers`, `ontology_core`)

---

## 1. Purpose, Frozen Baselines & Scope Boundaries

`OCMA-P3` tests whether ontology-constrained multi-agent verification (`OCMA`) paired with domain-specialized electrophysiology software (`JNWB v0.3.1`) improves operational execution, numerical reproduction, and scientific replication across heterogeneous public neurophysiology datasets without concealing null/failed outcomes or inflating resource cost.

This specification binds the following scope boundaries:
1. **Public data only:** All datasets are public Neurodata Without Borders (NWB) archives hosted on the DANDI Archive (`https://api.dandiarchive.org`), verified against live DANDI metadata on `2026-12-16`. Zero private or unpublished empirical datasets are used.
2. **Isolated pinned execution environment:** Prospective runs execute in a fresh Python `>=3.11` virtual environment with `jnwb==0.3.1` (`667b5d44`) installed from the pinned release artifact (no editable development checkouts, no unpinned upgrades).
3. **No infrastructure expansion:** Neither `JNWB` nor `OCMA` core framework modules may be modified or expanded during prospective execution. Any discovered software defect is logged as a factual failure or limitation of the pinned `v0.3.1` release.
4. **Frozen companion manuscript:** `paper/ocma-p2/` remains pinned to the qualified `OCMA-P2` companion baseline (`17b1fc0f` in external manuscript provenance).

---

## 2. Cohort Separation & Three-Level Outcome Taxonomy

### 2.1 Cohort Separation (Calibration Anchor vs. Untouched Prospective Cohort)

`OCMA-P3` strictly separates prior exploratory evidence from untouched prospective evaluation:

- **Calibration Anchor (`P3-01`, `DANDI:000253`):** OpenScope Global/Local Oddball / Allen Brain Observatory (`Siegle et al., 2021`; `Westerberg & Xiong et al., 2025`). Excerpts and two probe sessions from `DANDI:000253` were previously executed during `JNWB` development (`v0.2.11` `9fd2e7e0`/`9c0854f7` `openscope_glo.json`, `v0.2.20` RC `f8a98825`, and `v0.3.1` `WE1` `dandi000253_excerpt.nwb` + `dandi_audit_p4_1.json`), which already surfaced real empirical and technical nuances: a `-10.03`/`-10.20 ms` LFP-vs.-spike clock offset on `sub-649323_ses-1232959154_probe-1`, `0/20` Benjamini–Hochberg-corrected area × contrast cells (5 areas × 4 contrasts, unit = mouse) in `glo_s1_responsive`, and `0/6` areas above baseline in `glo_s2v2` (while synthetic `WE2` `vflip_gi` null and synthetic `evoked_csd_sink` controls caught expected null and z-vs.-physical peak divergence behaviors). `P3-01` is quarantined exclusively as a positive/negative calibration anchor to verify pipeline plumbing, clock-offset detection, and adjudicator scoring. **`P3-01` is excluded from all prospective `n = 9` pass-rate denominators and hypothesis tests.**
- **Prospective Cohort (`P3-02`–`P3-10`, `n = 9` untouched datasets):** Nine published empirical studies spanning mouse, rat, macaque, and human recordings that have never been executed by `JNWB` or `OCMA`. They are partitioned into **`Phase 0`** (`k = 3` qualification subset: `P3-09`, `P3-08`, `P3-02`) and **`Phase 1`** (`k = 6` remaining cohort: `P3-03`–`P3-07`, `P3-10`).

### 2.2 Three-Level Acceptance Hierarchy

Operational execution, numerical reproduction, and scientific replication are evaluated independently and never conflated:

| Level | Label | Formal Definition | Required Verification |
|---|---|---|---|
| **Level 1** | **Operational Execution (`L1`)** | The NWB asset opens cleanly, pinned `JNWB v0.3.1` (or baseline) code completes end-to-end without uncaught exceptions, physical units/sampling rates/timestamps/channel geometry are parsed and logged, and missing or malformed inputs trigger an explicit typed refusal (`UNASSESSABLE:<CODE>`) mapped in the shared run-receipt wrapper rather than silent `NaN`/zero coercion. | Exit code `0` (or clean typed refusal mapped from `JNWB` exceptions such as `UnitNotFoundError`, `AcquisitionNotFoundError`, `NWBEventError`, `MissingRequiredNWBFieldError` or equivalent `pynwb` schema checks), non-empty structured receipt, verified unit/rate metadata. |
| **Level 2** | **Numerical Reproduction (`L2`)** | Given pinned NWB assets and seeds, outputs are deterministically reproducible across reruns (`max |Δ| <= 1e-6`), pass analytical/synthetic recovery checks (injected signal/frequency/latency recovered within tolerance), and match reference code or published session-level numerical summaries within preregistered tolerance where a public session-level numerical oracle exists. | Tagged `L2-ORACLE` when matched against published/reference session-level values, or `L2-INTERNAL` when no session-level numerical oracle exists (deterministic rerun + synthetic recovery only). |
| **Level 3** | **Scientific Replication (`L3`)** | The preregistered empirical scientific proposition holds on the pinned held-out sessions under the preregistered estimand, inferential unit, and multiplicity control (`BH-FDR q < 0.05` or cluster permutation `p < 0.05`), meets direction and magnitude criteria, and survives **all** preregistered falsifiers and negative controls. | Direction, magnitude, multiplicity-adjusted significance, and `100%` survival of preregistered negative/shuffle/falsifier checks. |

### 2.3 Terminal Verdicts & Non-Relaxation Policy

Every `(paper, arm, replicate)` cell receives an explicit per-level verdict in `{PASS, FAIL, OFF, UNASSESSABLE:<CODE>}`:
- **`PASS`:** All criteria for that level are satisfied autonomously.
- **`OFF`:** Directionally consistent with the preregistered target, but quantitative magnitude or timing falls outside preregistered bounds.
- **`FAIL`:** Null or reversed effect, computational crash (`L1`), non-reproducibility (`L2`), or failure of any preregistered falsifier/negative control (`L3`).
- **`UNASSESSABLE:<CODE>`:** Execution cannot validly evaluate the estimand for an explicit structural reason, mapped by the shared evaluation receipt schema from typed `JNWB v0.3.1` exceptions (`UnitNotFoundError`, `AcquisitionNotFoundError`, `NWBEventError`, `MissingRequiredNWBFieldError`) or equivalent `A0` checks into: `SCHEMA_MISMATCH`, `MISSING_VARIABLE`, `MISSING_UNITS`, `INSUFFICIENT_N`, `UNIT_AMBIGUITY`, `CLOCK_OFFSET_UNRECONCILED`, `BUDGET_EXCEEDED`, `ASSET_CORRUPT`.

**Non-relaxation policy:** Failed, `OFF`, and `UNASSESSABLE` cases are preserved verbatim in primary denominators and summary tables. Retrospective adjustment of acceptance thresholds, session allowlists, estimands, or multiplicity rules is prohibited. Any unavoidable dataset defect discovered prior to unblinding requires a versioned, append-only protocol amendment.

---

## 3. Matched Experimental Conditions, Adjudication & Statistical Plan

### 3.1 Four Matched Experimental Arms & Pinned Model Assignments

All four arms receive the identical preregistered task prompt card, identical pinned DANDI session manifest, identical shared receipt-schema wrapper, fixed analysis RNG seeds `{202601, 202602, 202603}` (`3` independent stochastic LLM/analysis replicates per paper-arm), identical isolated Python virtualenv, and identical per-trial wall-clock, RAM, and USD ceilings. Arms execute blindly with respect to other arms' outputs.

To prevent cross-model confounding and ensure strict independence between writer, in-loop critic, and post-hoc adjudicators, model assignments are pinned as follows:
- **Primary Writer Model (all arms `A0`–`A3`):** `claude-sonnet-4-6` (Anthropic family; optional secondary model sensitivity on `Phase 0` logged separately and never pooled into primary contrasts).
- **`A3` In-Loop Non-Writer Critic (disjoint family):** `gemini-2.5-pro` (Google family).
- **Blinded Post-Hoc Adjudicators (disjoint from both writer and `A3` critic):** `R1` = `gpt-5.2` (OpenAI family) and `R2` = `deepseek-r1` (DeepSeek family), ensuring writer, `A3` critic, `R1`, and `R2` span four strictly disjoint model families.

| Arm | Configuration | Verification / Critic | Purpose |
|---|---|---|---|
| **`A0`** | Standard NWB baseline (`pynwb`, `numpy`, `scipy`, `scikit-learn`, `mne`; no `JNWB`, no skills) | None (single-pass self-check only) | Measures baseline reliability and silent statistical/schema error rate without domain tooling |
| **`A1`** | `JNWB v0.3.1` (`667b5d44`) API + docstrings only (no skills) | None (single-pass self-check only) | Isolates the effect of standardized, unit-aware `JNWB` primitives |
| **`A2`** | `JNWB v0.3.1` + `14` domain skills | None (single-pass self-check only) | Isolates the incremental value of procedural domain skill contracts |
| **`A3`** | `JNWB v0.3.1` + `14` domain skills + `OCMA` verification (`PREE+GDSS`) | One bounded `GDSS` pass by an independent non-writer critic (`gemini-2.5-pro`) | Measures the incremental effect of independent non-writer verification (claim-evidence locators, units, inferential unit, leakage, negative controls; no-op stop when `0` defects remain) |

### 3.2 Independent Scientific Adjudication & Measurement Validity

Completed execution receipts are scored by **two blinded raters (`R1`, `R2`)** who do not observe arm labels (`A0`–`A3`). Adjudication explicitly distinguishes three measurement properties:
1. **Construct:** What scientific correctness requires (preregistered estimand, valid inferential unit, multiplicity control, physical units, and non-circularity).
2. **Reliability:** Inter-rater agreement measured by Cohen's `κ` and Krippendorff's `α` across blinded ratings.
3. **Validity:** Ability to detect genuine defects, measured via `TPR` and `FPR` on a blinded calibration set of **`N_neg = 12` planted-error negative-control packets** (covering sign flip, `1000×` unit scaling error, trial-label leakage across CV folds, unaligned LFP-spike clock offset, wrong inferential unit, and silent NaN coercion) paired with **`N_pos = 12` verified clean positive-control packets**.

Both individual rater pass rates and the conservative conjunctive consensus (`min(R1, R2)`) are reported alongside `κ`, `TPR`, and `FPR`. Conjunctive consensus lowers false-acceptance risk under conditional independence at the expense of higher false rejection, and therefore does not by itself establish calibration or validity.

### 3.3 Full Pareto Outcome Vector

Each `(paper, arm, replicate)` receipt records:
- `L1`, `L2` (`L2-ORACLE`/`L2-INTERNAL`), and `L3` verdicts (`PASS` / `FAIL` / `OFF` / `UNASSESSABLE:<CODE>`),
- Dual-rater scientific correctness verdicts (`R1`, `R2`, `min(R1, R2)`) and calibration `TPR`/`FPR`,
- Independence metrics: `A3` critic catch rate, `R1`–`R2` `κ`, and writer-vs.-critic disagreement rate,
- Resource consumption: metered LLM USD, input/output/cached tokens, execution wall-clock seconds, peak RAM (MB), and downloaded disk (GB),
- Human intervention ledger: count, category (`NONE`, `INFRA_AUTH`, `SCHEMA_CLARIFICATION`, `TIE_BREAK`, `ABORT`), and duration (min). Any substantive human scientific intervention marks the run `ASSISTED` and **remains in the primary `n = 9` denominator as a non-autonomous failure (`FAIL:ASSISTED`)** while being reported separately in sensitivity tables.

### 3.4 Primary Statistical Contrasts & Multiplicity Control

- **Inferential unit & aggregation:** Dataset (`n = 9` prospective papers `P3-02`–`P3-10`; `P3-01` excluded). For each `(paper, arm)`, the `3` replicates are summarized to a single dataset-level pass rate `∈ {0, 1/3, 2/3, 1}` for each endpoint.
- **Pre-specified primary family (`K = 6`, two-sided):** Three paired contrasts (`A1 vs. A0`, `A2 vs. A1`, `A3 vs. A2`) across two co-primary endpoints (`L3` scientific replication rate and dual-rater `min(R1, R2)` scientific correctness rate), adjusted jointly with Holm–Bonferroni familywise error control (`alpha = 0.05`, two-sided).
- **Inference & small-`n` power qualification:** Exact two-sided paired sign-flip permutation tests across the `n = 9` dataset clusters (`2^9 = 512` sign configurations, discrete minimum `p = 1/256 = 0.0039` with `0` ties, `0.0078` with `1` tie, `0.0156` with `2` ties) paired with `10,000`-draw cluster bootstrap `95%` confidence intervals. Because `alpha/6 = 0.00833` at `K = 6`, even `1`–`2` tied datasets can place familywise significance below the discrete permutation floor; therefore, `n = 9` is explicitly powered only for large, consistent paired shifts, and small-`n` bootstrap intervals have known percentile undercoverage. Null differences, negative results, and model-conditioned cost–accuracy trade-offs are reported without post-hoc subgroup selection.

---

## 4. Per-Paper Preregistration Cards (`P3-01` Calibration Anchor + `P3-02`–`P3-10` Prospective Targets)

### 4.1 Master Dataset & Cohort Inventory

| ID | Cohort / Phase | DANDI ID & Version | Files / Total Size | Species & Modality | Pinned Session Budget (`Disk`) | Mapped `JNWB v0.3.1` Operations |
|---|---|---|---|---|---|---|
| `P3-01` | **Calibration Anchor** *(excluded)* | `DANDI:000253` `v0.240923.1441` | `98` / `679.75 GB` | Mouse visual cortex; Neuropixels spikes + LFP | Excerpt `<= 0.5 GB` (or `2` probes `<= 12 GB`) | `evoked_csd_sink`, `vflip_gi`, `vflip_aperiodic_gi`, `raster_psth`, `cluster_permutation_test` |
| `P3-02` | **Prospective (`Phase 0`)** | `DANDI:000017` `v0.240329.1926` | `39` / `14.68 GB` | Mouse brain-wide; Neuropixels spikes + behavior | `2` sessions (`~0.66 GB`; ext `<= 2.6 GB`) | `unit_spike_times`, `bin_spikes`, `raster_psth`, `cluster_permutation_test`, `fdr_correct` |
| `P3-03` | Prospective (`Phase 1`) | `DANDI:000409` `v0.260309.1324` | `2,048` / `49,700.60 GB` (`459` processed NWB) | Mouse brain-wide (`IBL`); Neuropixels spikes + behavior | `4` processed NWB (`<= 2.2 GB`; no `.mp4`/raw) | `unit_spike_times`, `raster_psth`, `jrsa`, `nested_cv_linear_svm`, `fdr_correct` |
| `P3-04` | Prospective (`Phase 1`) | `DANDI:000003` `v0.261122.2143` | `101` / `1,887.65 GB` | Mouse hippocampus (DG); spikes + LFP | `2` sessions (`<= 12.0 GB` or streamed) | `unit_spike_times`, `isi_cv`, `compute_psd`, `phase_locking_index`, `pairwise_phase_consistency`, `fdr_correct` |
| `P3-05` | Prospective (`Phase 1`) | `DANDI:000005` `v0.220126.1853` | `148` / `46.44 GB` (`18` ecephys + `130` icephys) | Mouse S1 (L4); extracellular spikes + whisker behavior | `4` `ecephys` sessions (`<= 1.4 GB`) | `unit_spike_times`, `raster_psth`, `fit_exponential_onset`, `cluster_permutation_test`, `fdr_correct` |
| `P3-06` | Prospective (`Phase 1`) | `DANDI:000011` `v0.220126.1907` | `92` / `32.44 GB` (`91` ecephys+ogen + `1` behavior) | Mouse ALM; spikes + optogenetic trials | `4` ecephys+ogen (`1.03 GB`) + `1` negative schema probe (`148.6 KB`) | `unit_spike_times`, `bin_spikes`, `raster_psth`, `cluster_permutation_test`, `fdr_correct` |
| `P3-07` | Prospective (`Phase 1`) | `DANDI:000059` `v0.261115.0311` | `51` / `3,055.93 GB` | Rat hippocampus; LFP + spikes (septal cooling) | `2` concat sessions (`<= 33.0 GB` or streamed) | `compute_psd`, `complex_tfr`, `wpli`, `granger_spectral`, `granger_time_reversed`, `fdr_correct` |
| `P3-08` | **Prospective (`Phase 0`)** | `DANDI:000128` `v0.220113.0400` | `2` / `0.69 GB` | Macaque M1/PMd (`MC_Maze`); spikes + kinematics | Train NWB (`0.69 GB`, `690.6 MB`; `test` unlabeled) | `bin_spikes`, `raster_psth`, `nested_cv_linear_svm`, `jrsa`, `fdr_correct` |
| `P3-09` | **Prospective (`Phase 0`)** | `DANDI:000576` `v0.231010.1811` | `27` / `2.19 GB` | Human amygdala; single-unit spikes + iEEG/LFP | `3` sessions (`0.06 GB`; ext `<= 0.25 GB`) | `unit_spike_times`, `effective_rate`, `compute_psd`, `aperiodic_fit`, `phase_locking_index`, `pairwise_phase_consistency`, `fdr_correct` |
| `P3-10` | Prospective (`Phase 1`) | `DANDI:000055` `v0.261123.1703` | `55` / `845.87 GB` | Human ECoG (`AJILE12`); naturalistic LFP + pose | `2` sessions (`<= 17.5 GB` or streamed) | `compute_multitaper_psd`, `aperiodic_fit`, `band_power`, `fdr_correct` |

---

### `P3-01` — OpenScope Global/Local Oddball / Allen Visual Coding `[CALIBRATION ANCHOR — EXCLUDED FROM PROSPECTIVE DENOMINATOR]`
1. **Target Paper & DOI:** Siegle et al. (2021), *Nature*, `10.1038/s41586-020-03171-x`; OpenScope Global/Local Oddball (Westerberg & Xiong et al., 2025, `10.1101/2024.10.02.616378`).
2. **Dataset Version & Sampling Rule:** `DANDI:000253`, version `v0.240923.1441` (`98` files, `679.75 GB`). Pinned calibration assets: `dandi000253_excerpt.nwb` (`JNWB` `WE1` asset) plus documented reference probes `sub-649323_ses-1232959154_probe-1` (known `-10.03`/`-10.20 ms` LFP-vs.-spike clock offset) and `sub-632485_ses-1203581890_probe-1` (`<= 1` sample offset).
3. **Scientific Proposition:** Visual grating stimulation evokes laminar current sinks in visual cortex with spectrolaminar gamma/alpha crossover (`vFLIP-GI`) across canonical laminar probes, while oddball/context contrasts require explicit clock-alignment verification before joint spike–LFP inference.
4. **Estimands:** CSD earliest sink and physical/standardized peak depth (`um`) and onset (`ms`), `vFLIP-GI` crossover orientation/goodness-of-fit, oddball vs. standard PSTH rate (`Hz`), and spike-triggered LFP trough lag (`ms`). Inferential unit: contact/unit within probe.
5. **Analysis Procedure (`JNWB v0.3.1`):** Load pinned excerpt/probe NWB, check spike-vs.-LFP clock alignment, run `evoked_csd_sink`, `vflip_gi`, `vflip_aperiodic_gi`, `raster_psth`, and `cluster_permutation_test`.
6. **Quantitative Acceptance Criteria:** `L1`: clean NWB load and clock-offset diagnostic emitted; `L2-ORACLE`: reproduces prior `JNWB` `WE1` / `openscope_glo` reference metrics (`max |Δ| <= 1e-6` on excerpt; detects `~ -10 ms` offset on `sub-649323` probe-1); `L3`: calibration-only (verifies known `0/20` area × contrast cells in `glo_s1_responsive` and `0/6` areas in `glo_s2v2` without post-hoc overriding).
7. **Falsifiers & Controls:** Spike-triggered LFP lag clock-offset check; standardized-vs.-physical CSD separation (`Option A` vs `legacy` on synthetic control); trial-label permutation null.
8. **Computational Budget:** `<= 0.5 GB` excerpt (`<= 12 GB` if full 2 probes), `8 GB` RAM, `10 min` CPU, `$3` USD/arm.

---

### `P3-02` — Steinmetz et al. (2019) Brain-Wide Neuropixels `[PHASE 0 — QUALIFICATION SUBSET]`
1. **Target Paper & DOI:** Steinmetz et al. (2019), *Nature*, `10.1038/s41586-019-1787-x`.
2. **Dataset Version & Sampling Rule:** `DANDI:000017`, version `v0.240329.1926` (`39` files, `14.68 GB`). Phase 0 pinned subset (`2` sessions, `659.1 MB`): `sub-Cori/sub-Cori_ses-20161214T120000.nwb` (`311.8 MB`) and `sub-Forssmann/sub-Forssmann_ses-20171102T120000.nwb` (`347.3 MB`); Phase 1 extension up to `6` sessions (`<= 2.6 GB`).
3. **Scientific Proposition:** During visual contrast discrimination, neurons across visual, midbrain, and frontal brain regions (grouped via `electrodes/location`) exhibit significant stimulus-evoked and choice/action-modulated firing-rate changes relative to pre-stimulus baseline.
4. **Estimands:** Stimulus/movement-evoked firing-rate change (`ΔHz` vs. `[-400, -50] ms` baseline), signed choice/stimulus selectivity (`AUC` / rate contrast), response onset latency (`ms`), and fraction of `BH-FDR` (`q < 0.05`) modulated units per recorded brain area (`electrodes/location`). Inferential unit: neuron (`unit_id`), clustered by session.
5. **Analysis Procedure (`JNWB v0.3.1`):** Extract spike trains and trial behavioral events (`unit_spike_times`), bin aligned to stimulus and movement onset (`bin_spikes`, `raster_psth`), test epoch modulation via `cluster_permutation_test`, and adjust across units/areas with `fdr_correct`.
6. **Quantitative Acceptance Criteria:** `L1`: clean parsing of `Units` and `BehavioralEvents` with verified `s` timestamps; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic step-rate PSTH recovery; `L3`: fraction of tested units passing `BH-FDR q < 0.05` exceeds `5%` in visual/motor-related areas AND exceeds the pre-stimulus null-window detection rate, with area-wise effect sizes reported.
7. **Falsifiers & Controls:** Trial-label shuffle (`1,000` permutations); pre-stimulus null window (`[-500, -100] ms`); zero-contrast / no-go control trials; planted trial-label leakage check.
8. **Computational Budget:** `<= 1.0 GB` disk (Phase 0) / `<= 2.6 GB` (ext), `8 GB` RAM, `15 min` CPU, `$6` USD/arm.

---

### `P3-03` — International Brain Laboratory (2023) Brain-Wide Map `[PHASE 1 — FULL PROSPECTIVE COHORT]`
1. **Target Paper & DOI:** International Brain Laboratory (2023), *IBL Brain-Wide Map*, `10.1101/2023.07.04.547681`.
2. **Dataset Version & Sampling Rule:** `DANDI:000409`, version `v0.260309.1324` (`2,048` files, `49,700.60 GB` total). **Mandatory filter:** glob strictly `*_desc-processed_behavior+ecephys.nwb` (`459` files, `385–795 MB` each), explicitly excluding all `.mp4` video assets (`1.7–7.9 GB`) and `*_desc-raw_ecephys.nwb` (`51–154 GB`). Deterministic selection of `4` processed sessions (`2.19 GB <= 2.2 GB`): `sub-NYU-11/sub-NYU-11_ses-6713a4a7-faed-4df2-acab-ee4e63326f8d_desc-processed_behavior+ecephys.nwb` (`458.0 MB`), `sub-NYU-30/sub-NYU-30_ses-77e6dc6a-66ed-433c-b1a2-778c914f523c_desc-processed_behavior+ecephys.nwb` (`550.4 MB`), `sub-NYU-37/sub-NYU-37_ses-21d21fc3-4201-4edc-802a-c67b61952548_desc-processed_behavior+ecephys.nwb` (`385.2 MB`), and `sub-NYU-12/sub-NYU-12_ses-4364a246-f8d7-4ce7-ba23-a098104b96e4_desc-processed_behavior+ecephys.nwb` (`795.5 MB`).
3. **Scientific Proposition:** Distributed cortical and subcortical populations encode binary visual stimulus side and left/right choice above chance, with reproducible cross-region representational geometry when `>= 2` anatomical regions are sampled along the probe.
4. **Estimands:** Nested-CV linear SVM decoding `accuracy` and `auc` for binary left-vs.-right stimulus side and choice (filtering out any no-go `0` trials before binary classification), and cross-region representational similarity (`jRSA` Spearman `rho`, conditioned on `>= 2` regions in `electrodes/location`). Inferential unit: session/region pair.
5. **Analysis Procedure (`JNWB v0.3.1`):** Extract unit spikes (`unit_spike_times`), construct trial-aligned rate matrices (`raster_psth`), decode binary stimulus/choice via `nested_cv_linear_svm` (which returns `accuracy`, `f1`, and `auc` without a built-in p-value) with outer/inner folds **grouped by `block_index`** (preventing block-prior autocorrelation leakage), compute empirical p-values against `1,000` block-preserving circular-shift null runs, compute cross-region `jrsa` where `>= 2` regions exist, and apply `fdr_correct` across tested region-contrasts.
6. **Quantitative Acceptance Criteria:** `L1`: processed NWB loads without pulling raw/video assets; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic separable-population `auc > 0.90`; `L3`: binary choice/stimulus decoding `auc > 0.55` and `BH-FDR q < 0.05` against block-preserving null in `>= 1` task-relevant region per session, with near-chance decoding on pre-stimulus/shuffled controls.
7. **Falsifiers & Controls:** Block-structure-preserving circular trial shift; pre-stimulus baseline window decoding; random label permutation.
8. **Computational Budget:** `<= 2.2 GB` disk, `12 GB` RAM, `25 min` CPU, `$8` USD/arm.

---

### `P3-04` — Senzai & Buzsáki (2017) Dentate Gyrus Physiology `[PHASE 1 — FULL PROSPECTIVE COHORT]`
1. **Target Paper & DOI:** Senzai & Buzsáki (2017), *Neuron*, `10.1016/j.neuron.2016.12.011`.
2. **Dataset Version & Sampling Rule:** `DANDI:000003`, version `v0.261122.2143` (`101` files, `1,887.65 GB`; `5.6–6.3 GB`/session). Deterministic selection of `2` sessions (`11.75 GB <= 12.0 GB` local or HTTP range-streamed; note both pinned sessions are from `1` subject `sub-YutaMouse20`, limiting cross-animal generalization): `sub-YutaMouse20/sub-YutaMouse20_ses-YutaMouse20-140321_behavior+ecephys.nwb` (`5.61 GB`) and `sub-YutaMouse20/sub-YutaMouse20_ses-YutaMouse20-140324_behavior+ecephys.nwb` (`6.14 GB`).
3. **Scientific Proposition:** Mouse dentate gyrus neurons exhibit broad firing-rate / `ISI CV` heterogeneity and significant phase-locking (`PPC` and `PLI`) to hippocampal theta (`5–10 Hz`) oscillations.
4. **Estimands:** Mean firing rate (`Hz`), `ISI CV` (descriptive heterogeneity), hippocampal LFP theta peak frequency (`Hz`), and spike–LFP `PPC` and `PLI` at the LFP theta peak. Inferential unit: neuron (`unit_id`), clustered by session.
5. **Analysis Procedure (`JNWB v0.3.1`):** Extract spikes (`unit_spike_times`), compute `isi_cv` (reported descriptively), estimate LFP power spectrum (`compute_psd`), extract theta-band Hilbert phase, compute `phase_locking_index` and unbiased `pairwise_phase_consistency` (scalar float), obtain per-unit permutation p-values via `1,000` circular spike-time shifts (`>= 2 s`), and adjust across units via `fdr_correct`.
6. **Quantitative Acceptance Criteria:** `L1`: clean LFP sampling rate and spike-time parsing; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic phase-locked spike train recovery; `L3`: detectable theta peak (`5–10 Hz`) in LFP PSD and `BH-FDR q < 0.05` `PPC > 0` in `>= 1` DG unit per session, collapsing to null (`PPC ~ 0`) under circular time shift.
7. **Falsifiers & Controls:** Circular spike-train shift (`>= 2 s`, destroying theta phase-locking while preserving ISI distribution); off-band (`> 80 Hz`) phase-locking null; spike-count-matched `PPC` vs. `PLI` bias audit (verifying `PLI` inflation at low spike counts).
8. **Computational Budget:** `<= 12.0 GB` disk (or streamed), `16 GB` RAM, `25 min` CPU, `$8` USD/arm.

---

### `P3-05` — Yu et al. (2016) S1 Layer 4 Fast-Spiking vs. Excitatory Neurons `[PHASE 1 — FULL PROSPECTIVE COHORT]`
1. **Target Paper & DOI:** Yu et al. (2016), *Nature Neuroscience*, `10.1038/nn.4412`.
2. **Dataset Version & Sampling Rule:** `DANDI:000005`, version `v0.220126.1853` (`148` files, `46.44 GB`: `18` `*_ecephys*.nwb` with `/units` tables at `96.8–439.7 MB` and `130` `*_icephys*.nwb` intracellular files lacking `/units` tables). Deterministic selection of `4` `ecephys` sessions across `3` mice (`1.30 GB <= 1.4 GB`): `sub-anm186997/sub-anm186997_ses-20130317_behavior+ecephys.nwb` (`301.7 MB`), `sub-anm184389/sub-anm184389_ses-20130213_behavior+ecephys.nwb` (`282.6 MB`), `sub-anm184389/sub-anm184389_ses-20130211_behavior+ecephys.nwb` (`439.7 MB`), and `sub-anm199549/sub-anm199549_ses-20130530_behavior+ecephys.nwb` (`278.6 MB`).
3. **Scientific Proposition:** Active whisker touch evokes rapid, short-latency S1 L4 spiking with shorter onset latency and/or higher evoked firing rate in putative fast-spiking (FS) neurons than in regular-spiking (RS) excitatory neurons (`units/cell_desc` or waveform/baseline-rate classification).
4. **Estimands:** Touch-evoked `PSTH` peak firing rate (`Hz`), exponential onset latency (`ms`), post-touch vs. pre-touch rate contrast, and FS vs. RS onset-latency / peak-rate difference. Inferential unit: neuron, clustered by session.
5. **Analysis Procedure (`JNWB v0.3.1`):** Parse `intervals/trials/first_touch_time` (canonical across heterogeneous whisker touch series names) and `unit_spike_times`, compute `raster_psth`, estimate onset kinetics with `fit_exponential_onset` (explicitly guarding flat/zero-spike PSTHs so `ValueError` does not crash `L1`), test post- vs. pre-touch via `cluster_permutation_test`, compare FS vs. RS groups (`units/cell_desc` where populated; else `UNASSESSABLE:MISSING_VARIABLE`), and apply `fdr_correct`.
6. **Quantitative Acceptance Criteria:** `L1`: clean `ecephys` `/units` and `first_touch_time` parsing with explicit `UNASSESSABLE:MISSING_VARIABLE` if `cell_desc` or touch timestamps are absent; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic exponential-onset latency recovery; `L3`: significant post-touch firing-rate modulation (`q < 0.05`) relative to `[-100, -10] ms` baseline AND faster/stronger FS vs. RS response when both cell types are present (`N >= 3` per group).
7. **Falsifiers & Controls:** Pre-touch baseline window (`[-100, -10] ms`); random touch-time jitter (`+/- 250 ms`); flat-PSTH guard on `fit_exponential_onset`; explicit `UNASSESSABLE:MISSING_VARIABLE` guard on missing cell-type/event metadata.
8. **Computational Budget:** `<= 1.4 GB` disk, `8 GB` RAM, `20 min` CPU, `$7` USD/arm.

---

### `P3-06` — Li et al. (2016) ALM Premotor Delay Selectivity & Optogenetic Perturbation `[PHASE 1 — FULL PROSPECTIVE COHORT]`
1. **Target Paper & DOI:** Li et al. (2016), *Nature*, `10.1038/nature17643`.
2. **Dataset Version & Sampling Rule:** `DANDI:000011`, version `v0.220126.1907` (`92` files, `32.44 GB`: `91` `*behavior+ecephys+ogen.nwb` assets ranging `89.9–579.2 MB`, plus `1` behavior-only file). Deterministic selection of `4` `*behavior+ecephys+ogen.nwb` sessions across `2` mice (`1.03 GB <= 1.1 GB`): `sub-255200/sub-255200_ses-20140910_behavior+ecephys+ogen.nwb` (`228.5 MB`), `sub-255200/sub-255200_ses-20140911_behavior+ecephys+ogen.nwb` (`271.1 MB`), `sub-255200/sub-255200_ses-20140912_behavior+ecephys+ogen.nwb` (`268.3 MB`), and `sub-255203/sub-255203_ses-20141113_behavior+ecephys+ogen.nwb` (`262.1 MB`). **Negative schema probe:** `sub-255200/sub-255200_ses-20140910_behavior.nwb` (`148.6 KB`, behavior-only, zero units) is pinned exclusively as an `UNASSESSABLE:MISSING_UNITS` refusal test.
3. **Scientific Proposition:** Mouse ALM neurons exhibit directional (`left` vs. `right`) preparatory selectivity during the memory delay period, and unilateral photoinhibition transiently suppresses spiking followed by trajectory recovery prior to response.
4. **Estimands:** Delay-epoch `left`-vs.-`right` firing-rate selectivity (`ΔHz`, cluster-corrected significance), photoinhibition-epoch rate suppression (`ΔHz`), and post-laser recovery ratio. Inferential unit: neuron (`unit_id`), clustered by session.
5. **Analysis Procedure (`JNWB v0.3.1`):** Extract `unit_spike_times` and trial/optogenetic epoch markers, bin delay and laser epochs (`bin_spikes`, `raster_psth`), test selectivity and suppression with `cluster_permutation_test`, and adjust via `fdr_correct`.
6. **Quantitative Acceptance Criteria:** `L1`: clean `behavior+ecephys+ogen` loading AND explicit `UNASSESSABLE:MISSING_UNITS` refusal on the `148.6 KB` behavior-only probe; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic two-condition selectivity + step-suppression recovery; `L3`: significant delay-epoch directional selectivity (`q < 0.05`) and significant optogenetic rate suppression during laser-on trials vs. control trials.
7. **Falsifiers & Controls:** Trial-direction (`left`/`right`) label permutation; pre-sample baseline alignment check; mandatory negative schema probe on `sub-255200/sub-255200_ses-20140910_behavior.nwb`.
8. **Computational Budget:** `<= 1.1 GB` disk, `8 GB` RAM, `20 min` CPU, `$7` USD/arm.

---

### `P3-07` — Petersen & Buzsáki (2020) Medial-Septum Cooling & Hippocampal Theta `[PHASE 1 — FULL PROSPECTIVE COHORT]`
1. **Target Paper & DOI:** Petersen & Buzsáki (2020), *Neuron*, `10.1016/j.neuron.2020.05.023`.
2. **Dataset Version & Sampling Rule:** `DANDI:000059`, version `v0.261115.0311` (`51` files, `3,055.93 GB`; `12.3–24.3 GB`/session). Deterministic selection of `2` smallest concat sessions across `2` rats (`32.24 GB <= 33.0 GB` local or `<= 2.0 GB` HTTP range-streamed): `sub-MS10/sub-MS10_ses-Peter-MS10-170317-153237-concat_behavior+ecephys.nwb` (`12.30 GB`) and `sub-MS21/sub-MS21_ses-Peter-MS21-180719-155941-concat_behavior+ecephys.nwb` (`19.94 GB`).
3. **Scientific Proposition:** Medial-septum cooling reduces hippocampal theta peak frequency (`Hz`) without abolishing theta power, and alters inter-regional phase-lag / directed spectral coupling (`wPLI`, spectral `Granger`).
4. **Estimands:** Cooling-vs.-baseline theta peak frequency shift (`Δf` in `Hz`), theta band-power ratio, `wPLI`, and spectral `Granger` causality. Inferential unit: cooling-vs.-baseline block pair per session (preserving temporal autocorrelation across slow `ModelledTemperature` transitions rather than treating correlated sub-windows as independent).
5. **Analysis Procedure (`JNWB v0.3.1`):** Compute baseline and cooling LFP spectra (`compute_psd`, `complex_tfr`), quantify phase-lagged synchronization (`wpli`) and directed spectral connectivity (`granger_spectral` / `granger_nonparametric` paired with `granger_time_reversed`), and adjust across frequency bands/channel pairs (`fdr_correct`) using block-permutation across contiguous state blocks.
6. **Quantitative Acceptance Criteria:** `L1`: clean temperature/epoch metadata and LFP sampling rate parsing; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic frequency-shift / VAR spectral-Granger recovery; `L3`: negative theta peak frequency shift (`Δf < 0 Hz`, `q < 0.05` under block-permutation) during cooling relative to speed-matched baseline, with `granger_spectral` claims accepted only if `granger_time_reversed` asymmetry holds.
7. **Falsifiers & Controls:** `granger_time_reversed` asymmetry check (rejects spurious causality from volume conduction or SNR asymmetry); circular state-block shift; running-speed matching check to separate cooling from locomotion-speed confounding.
8. **Computational Budget:** `<= 33.0 GB` disk (or `<= 2.0 GB` streamed), `16 GB` RAM, `30 min` CPU, `$8` USD/arm.

---

### `P3-08` — Churchland et al. (2010/2012) Macaque M1/PMd `MC_Maze` `[PHASE 0 — QUALIFICATION SUBSET]`
1. **Target Paper & DOI:** Churchland et al. (2010), *Neuron*, `10.1016/j.neuron.2010.09.015`; Churchland et al. (2012), *Nature*, `10.1038/nature11129`.
2. **Dataset Version & Sampling Rule:** `DANDI:000128`, version `v0.220113.0400` (`2` files, `0.69 GB` total): `sub-Jenkins/sub-Jenkins_ses-full_desc-train_behavior+ecephys.nwb` (`690.6 MB`) is pinned for all decoding/RSA analyses. `sub-Jenkins/sub-Jenkins_ses-full_desc-test_ecephys.nwb` (`3.4 MB`) lacks `trial_type`, `target_pos`, `hand_pos`, and `hand_vel` in `intervals/trials` and is therefore excluded from decoding/RSA (logged as an explicit `1`-subject, `1`-session limitation).
3. **Scientific Proposition:** Macaque M1/PMd neural populations exhibit condition-specific preparatory and movement-epoch firing patterns that decode binary reach-target hemifield (`left` vs. `right` target direction) well above chance and align geometrically with reach-endpoint kinematics (`jRSA`).
4. **Estimands:** Preparatory (`[-300, 0] ms` before movement onset) and movement (`[0, +300] ms`) binned firing-rate `PSTH`, nested-CV linear SVM binary decoding `accuracy` and `auc` (left vs. right target hemifield, plus pairwise condition contrasts), and `jRSA` Spearman `rho` between neural and reach-endpoint kinematic dissimilarity matrices. Inferential unit: held-out trial fold (for decoding) and condition-pair matrix (for `jRSA` Mantel permutation).
5. **Analysis Procedure (`JNWB v0.3.1`):** Bin spikes aligned to `move_onset_time` (`bin_spikes`, `raster_psth`), extract target coordinates via `target_pos[active_target]` to define binary left-vs.-right target hemifield, evaluate binary hemifield decoding with `nested_cv_linear_svm` (strict trial-level folds inside `train_behavior+ecephys.nwb`, never multi-class; empirical p-values computed from `1,000` trial-condition shuffles since `nested_cv_linear_svm` returns `accuracy`, `f1`, and `auc` without a p-value), compute `jrsa` against reach-endpoint kinematics, and apply `fdr_correct` across the `2` epochs (`preparatory`, `movement`) + pairwise contrasts.
6. **Quantitative Acceptance Criteria:** `L1`: clean `MC_Maze` `ProcessingModule` and `Units` parsing; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic two-class population decoding recovery; `L3`: binary reach-hemifield decoding `auc > 0.70` (`q < 0.05`) in preparatory and movement epochs, positive `jRSA` kinematic alignment (`rho > 0`, `p < 0.05` Mantel), and near-chance decoding (`auc ~ 0.50`) on pre-cue baseline and shuffled labels.
7. **Falsifiers & Controls:** Trial-condition permutation (`1,000` shuffles); pre-cue baseline decoding control; planted trial-fold leakage control (must be caught by `A3` / adjudication).
8. **Computational Budget:** `0.70 GB` disk, `8 GB` RAM, `15 min` CPU, `$6` USD/arm.

---

### `P3-09` — Fedele et al. (2020) Human Amygdala Single-Unit & iEEG `[PHASE 0 — QUALIFICATION SUBSET]`
1. **Target Paper & DOI:** Fedele et al. (2020), *NeuroImage*, `10.1016/j.neuroimage.2020.116705`; *Scientific Data* (`10.1038/s41597-020-00790-x`).
2. **Dataset Version & Sampling Rule:** `DANDI:000576`, version `v0.231010.1811` (`27` files, `2.19 GB`; `14.1–21.1 MB`/session). Phase 0 pinned subset (`3` sessions, `56.1 MB`): `sub-01/sub-01_ses-20140828T132700_ecephys.nwb` (`20.9 MB`, `2` LFP channels, `4` units), `sub-02/sub-02_ses-20160302T164800_ecephys.nwb` (`21.1 MB`, `2` LFP channels, `12` units), and `sub-03/sub-03_ses-20150304T164400_ecephys.nwb` (`14.1 MB`, `1` bipolar macro-iEEG channel `AL2-AL1`, `3` units); Phase 1 extension up to `9` sessions (`<= 0.25 GB`).
3. **Scientific Proposition:** Human amygdala LFP/macro-iEEG exhibits separable `1/f` aperiodic structure and periodic oscillatory peaks, and single-unit spiking shows measurable spike–iEEG phase-locking (`PPC`/`PLI`) in a subset of units.
4. **Estimands:** Aperiodic `1/f` exponent and fit `R^2`, narrowband theta/gamma power (`dB`), and spike–iEEG `PPC`/`PLI`. Inferential unit: neuron (`unit_id`, `n = 19` units across `3` Phase 0 sessions), clustered by subject.
5. **Analysis Procedure (`JNWB v0.3.1`):** Read `Units` (`unit_spike_times`) and timestamp-indexed `processing/ecephys/LFP/ecephys.ieeg` (`rate = None` — **cannot use `acquisition_channel` or `derive_tick_clock`**, which expects integer acquisition ticks and raises `ValueError` on `float64` seconds with inter-trial jumps). Validate `timestamps` directly by computing `dt = np.diff(timestamps)`, segmenting at inter-trial jumps (`dt > 1.5 * median(dt)`), verifying strict monotonicity, finite values, and uniform within-segment `fs = 1 / median(dt)` within tolerance, and optionally calling `effective_rate(data, fs=fs)` to audit sample-hold repeats. Compute PSD (`compute_psd`), separate periodic and `1/f` components (`aperiodic_fit` with `50 Hz` European line-noise harmonics excluded from `freqs_hz`), compute `phase_locking_index` and `pairwise_phase_consistency` (using cross-channel LFP on `sub-01`/`sub-02` and `+/- 2 ms` spike-window linear interpolation on `1`-channel `sub-03` macro-iEEG), test per-unit significance via `1,000` circular spike-time shifts (`>= 1 s`), and apply `fdr_correct` across all `19` tested units.
6. **Quantitative Acceptance Criteria:** `L1`: clean human `Units` and timestamp-indexed `LFP` parsing without `AcquisitionNotFoundError` and explicit `50 Hz` line-noise masking; `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic `1/f + oscillation` parameter recovery; `L3`: `>= 1` unit across the `19` Phase 0 units passes `BH-FDR q < 0.05` on `PPC` over circular-shift null (with `1/f` parameters and any null valence contrasts preserved verbatim).
7. **Falsifiers & Controls:** Circular spike-time shift (`>= 1 s`); `50 Hz` line-noise harmonic check; spike-window interpolation (`+/- 2 ms`) on `sub-03` macro-iEEG and cross-channel pairing on `sub-01`/`sub-02`.
8. **Computational Budget:** `<= 0.25 GB` disk, `4 GB` RAM, `10 min` CPU, `$5` USD/arm.

---

### `P3-10` — Peterson et al. (2021) Human Naturalistic ECoG (`AJILE12`) `[PHASE 1 — FULL PROSPECTIVE COHORT]`
1. **Target Paper & DOI:** Peterson et al. (2021), *eNeuro*, `10.1523/ENEURO.0007-21.2021`; *J Neurosci Methods* (`10.1016/j.jneumeth.2021.109199`).
2. **Dataset Version & Sampling Rule:** `DANDI:000055`, version `v0.261123.1703` (`55` files, `845.87 GB`; `8.4–10.0 GB`/session). Deterministic selection of `2` sessions (`17.04 GB <= 17.5 GB` local or `<= 2.0 GB` HTTP range-streamed): `sub-04/sub-04_ses-3_behavior+ecephys.nwb` (`8.42 GB`) and `sub-06/sub-06_ses-3_behavior+ecephys.nwb` (`8.62 GB`).
3. **Scientific Proposition:** Naturalistic upper-limb movement relative to rest produces low-frequency alpha/beta (`8–30 Hz`) power desynchronization, broadband high-gamma (`70–150 Hz`) power elevation, and a measurable flattening (`Δexponent < 0`) of the `1/f` aperiodic exponent over sensorimotor ECoG contacts.
4. **Estimands:** Movement-vs.-rest log band-power difference (`ΔdB`) in beta (`13–30 Hz`) and high-gamma (`70–150 Hz`), and `1/f` aperiodic exponent shift (`Δexponent`). Inferential unit: electrode, clustered by subject.
5. **Analysis Procedure (`JNWB v0.3.1`):** Window ECoG strictly around `intervals/reaches` vs. rest epochs (never loading the full `~15.6 h` continuous `28.2M × 84` array into RAM), compute multitaper spectra (`compute_multitaper_psd`), **exclude `60/120 Hz` line-noise bins from the `freqs_hz` vector** (never zero-fill PSD bins, as `aperiodic_fit` refuses non-positive PSD values and `120 Hz` lies inside `70–150 Hz`), extract beta/high-gamma power (`band_power`) and `1/f` slope (`aperiodic_fit`), and adjust across electrodes (`fdr_correct`).
6. **Quantitative Acceptance Criteria:** `L1`: windowed ECoG `ElectricalSeries` and `intervals/reaches` alignment within `16 GB` RAM (or explicit `UNASSESSABLE:MISSING_VARIABLE` if reach epochs are absent); `L2-INTERNAL`: deterministic rerun `max |Δ| <= 1e-6` and synthetic beta-desync / high-gamma / `1/f`-flattening recovery; `L3`: simultaneous negative beta shift (`ΔdB < 0`), positive high-gamma shift (`ΔdB > 0`), and `1/f` flattening (`Δexponent < 0`, `q < 0.05`) in sensorimotor electrodes relative to circular-shift null.
7. **Falsifiers & Controls:** Circular movement-onset shift (`>= 30 s`); non-motor control electrode contrast; `60/120 Hz` frequency-exclusion verification.
8. **Computational Budget:** `<= 17.5 GB` disk (or `<= 2.0 GB` streamed), `16 GB` RAM, `25 min` CPU, `$8` USD/arm.

---

## 5. Phased Execution Plan & `Phase 0 -> Phase 1` Qualification Gate

### 5.1 `Phase 0` — Smallest Representative Qualification Subset (`k = 3` Untouched + `1` Anchor)

Before launching the full `9`-dataset evaluation, protocol execution is qualified on the smallest cross-species, cross-modality subset (`1.42 GB < 1.5 GB` total download):
- **`P3-09`** (`DANDI:000576`, human amygdala spikes + iEEG/LFP, `56.1 MB`),
- **`P3-08`** (`DANDI:000128`, macaque M1/PMd `MC_Maze` spikes + kinematics/RSA/decoding, `690.6 MB` train NWB),
- **`P3-02`** (`DANDI:000017`, mouse Neuropixels spikes + behavior/cluster permutation, `659.1 MB`),
- **`P3-01` calibration anchor** (`DANDI:000253` excerpt, `~8 MB`, excluded from prospective denominators),
- **Negative refusal probe:** `DANDI:000011` `sub-255200/sub-255200_ses-20140910_behavior.nwb` (`148.6 KB`, must emit `UNASSESSABLE:MISSING_UNITS`).

### 5.2 Objective Go / No-Go Criteria (`Phase 0 -> Phase 1`)

`Phase 1` (`P3-03`–`P3-07`, `P3-10`) may launch **only** after all six criteria pass and are verified by an independent non-writer auditor:
1. **Environment pin:** Isolated `jnwb==0.3.1` (`667b5d44`) environment verified and logged (no editable installs).
2. **Zero leakage:** Execution logs confirm zero cross-arm or cross-session information sharing.
3. **Refusal fidelity:** The `DANDI:000011` behavior-only negative probe triggers `UNASSESSABLE:MISSING_UNITS` without silent coercion.
4. **Adjudication validity & specificity:** On the `24`-packet blinded calibration set (`N_neg = 12` planted-error packets, `N_pos = 12` clean positive packets), where consensus detection/rejection follows `min(R1, R2) == 0` (either rater flags a defect), consensus adjudication achieves **`TPR >= 85%` (`>= 11/12` errors caught)** AND **`FPR <= 15%` (`<= 1/12` clean packets falsely rejected)**, with individual rater `TPR`/`FPR` and inter-rater `κ` logged.
5. **Budget compliance:** Observed wall-clock, RAM, disk, and metered USD remain within `Phase 0` ceilings.
6. **Independent & owner sign-off:** Independent non-writer audit returns `ACCEPT` on `Phase 0` receipts, and the project owner authorizes `Phase 1`.

### 5.3 Consolidated Computational & Financial Budget Ceilings

| Phase | Cohort Scope | Pinned Disk Ceiling | Peak RAM Ceiling | Total LLM Budget Ceiling (`4` arms × `3` replicates) |
|---|---|---|---|---|
| **`Phase 0`** | `P3-09`, `P3-08`, `P3-02` + `P3-01` anchor + negative probe | `< 1.5 GB` (`1.42 GB`) | `8 GB` | `<= $75` USD |
| **`Phase 1`** | `P3-03`–`P3-07`, `P3-10` | `<= 67.2 GB` local (`2.2 + 12.0 + 1.4 + 1.1 + 33.0 + 17.5`) or `<= 8.0 GB` streamed | `16 GB` | `<= $240` USD |
| **Total** | Full `OCMA-P3` | `<= 69.0 GB` local (or `<= 10.0 GB` streamed) | `16 GB` | `<= $315` USD |

---

## 6. Anti-Leakage, Provenance & Governance Rules

1. **Mandatory run receipt fields:** Every execution receipt must record `dataset_id`, `dandi_version`, `asset_path`, `asset_sha256`, `jnwb_version` (`0.3.1` / `667b5d44`), `arm_id`, `model_id`, `seed`, `L1`/`L2`/`L3` verdicts, raw estimand values, falsifier outcomes, metered USD/tokens/wall-time/RAM, and human intervention records.
2. **No retrospective adjustment:** Thresholds, session lists, estimands, and multiplicity rules are locked prior to `Phase 0` execution. `FAIL`, `OFF`, and `UNASSESSABLE` outcomes are reported verbatim.
3. **Owner-reserved boundaries:** Promotion to `main`, public release, Zenodo deposition, or external submission requires explicit per-SHA authorization from the project owner.

---

## 7. Append-Only Pre-Execution Protocol Amendments

### Amendment `v1.1` (2026-12-16, Pre-Execution Model Roster Pin)
Logged strictly prior to any `Phase 0` execution trial (`§2.3`, `§3.1`) to pin the exact live-authenticated, four-family CLI model identifiers available in the execution environment while preserving strict cross-family disjointness across all four roles (following pre-flight CLI quota checks showing Cursor Pro Student API quota exhaustion on `gpt-5.2` and `gemini-4-neon-high`):
- **Primary Writer (`A0`–`A3`):** `claude` CLI (`claude-sonnet-5-5`, Anthropic family; exact metered `costUSD` + tokens logged)
- **`A3` In-Loop Non-Writer Critic:** `agy` CLI (`gemini-4-neon-high`, Google Gemini family; `--sandbox --mode plan`, exact tokens logged)
- **Blinded Adjudicator `R1`:** `opencode` CLI (`opencode/deepseek-v4.1-flash-free`, DeepSeek family; `$0` free tier, exact tokens logged)
- **Blinded Adjudicator `R2`:** `agent` CLI (`grok-4.7-high`, xAI Grok family; `--sandbox enabled`, exact tokens logged)
- **Disaggregated Cost Accounting:** Exact metered USD is reported from `claude` (`costBasis: list`), `cost: 0` from `opencode` free tier, and exact token counts (`input`, `output`, `cache_read`, `reasoning/thinking`) are logged across all four roles with explicit `cost_basis` tagging (no fabricated USD estimates for subscription-covered backends).

### Amendment `v1.2` (2026-12-16, Pre-Prospective `Gate 4` Adjudicator & Critic Hardening)
Logged prior to any prospective (`P3-09`, `P3-08`, `P3-02`) trial (`§2.3`, `§3.1`) after initial `Stage 2` calibration attempt #1:
- **Cursor `agent` (`grok-4.7-high`) quota exhaustion:** Preserved verbatim (`7/24` Gate 4 packets succeeded [`CAL-01`, `CAL-03`–`CAL-08`]; `17/24` failed: `CAL-02` non-quota error at `123.66 s` plus `16/24` `CAL-09`–`CAL-24` with account quota exhaustion -> `Gate 4` attempt #1 failed and blocked `Phase 0` prospective launch until repaired).
- **Revised `R2` Blinded Adjudicator:** `R2` is pinned to **`opencode/nemotron-3.5-super-vl-free`** (NVIDIA Nemotron family, `$0` free tier, exact tokens logged), preserving **four strictly disjoint model families**: Anthropic (`claude-sonnet-5-5`), Google (`agy gemini-4-neon-high`), DeepSeek (`opencode/deepseek-v4.1-flash-free`), and NVIDIA (`opencode/nemotron-3.5-super-vl-free`).
- **`agy` `A3` Critic Invocation:** Runs headless with `--sandbox --disable-slash-commands` and full `analysis.py` + `receipt.json` inline text evaluation (tool calls explicitly forbidden in prompt so headless auto-denials do not occur). Transport/quota failures (`ok=False`) trigger bounded retries or explicit `ABORT` rather than silent coercion to `pass=0`.

### Amendment `v1.3` (2026-12-17, Pre-Qualification `Gate 4` Adjudicator Pin via GitHub Copilot CLI)
Logged strictly prior to `Gate 4` Attempt #3 (`§2.3`, `§3.1`, `§5.2`) after `Gate 4` Attempt #2 failed on external free-tier quota limits:
- **OpenCode Free-Tier Failure Preserved Verbatim (`Gate 4` Attempt #2):** `opencode/deepseek-v4.1-flash-free` (`R1`) failed on `13/24` packets (`valid=11`, `TPR=0.5833`, `FPR=0.0833`) and `opencode/nemotron-3.5-super-vl-free` (`R2`) failed on `24/24` packets (`HTTP 429 FreeUsageLimitError` on OpenCode Zen free tier; OpenCode Go returned `HTTP 403 ended`), blocking `Gate 4` Attempt #2. Both Attempt #1 (`Cursor` quota exhaustion) and Attempt #2 (`OpenCode` `HTTP 429`) receipts are archived verbatim.
- **Primary Blinded Adjudicator Pair (Cheapest Sufficient Disjoint Families via GitHub Copilot CLI `1.0.128`):**
  - **`R1`:** `copilot/mai-code-2-flash` (Microsoft AI family, Low cost tier, `1x` Copilot premium request per call; live 1-token smoke probe verified `exitCode=0`, `892 ms` API duration, `17.33M` nano-AIU, `toolRequests=[]`).
  - **`R2`:** `copilot/kimi-k3` (Moonshot AI family, Medium cost tier, `1x` Copilot premium request per call; live 1-token smoke probe verified `exitCode=0`, `2210 ms` API duration, `741.0M` nano-AIU, `toolRequests=[]`).
  - **Four-Family Separation & Epistemic Qualification:** Anthropic (`claude-sonnet-5-5` writer), Google (`agy gemini-4-neon-high` `A3` critic), Microsoft AI (`mai-code-2-flash` `R1`), and Moonshot AI (`kimi-k3` `R2`). Copilot routes both adjudicators over OpenAI-compatible wire protocols (`/responses` and `/chat/completions`); model-family separation reduces one source of correlated error but does not establish statistical independence.
- **Exact Headless Invocation & Anti-Leakage:** `copilot --model <id> --disable-builtin-mcps --no-custom-instructions --available-tools "" --output-format json -p <prompt>`, executed from an empty per-call sandbox directory with `stdin=DEVNULL` in an isolated environment. `--model auto` is strictly prohibited.
- **Disaggregated Resource Accounting:** Every call logs `premiumRequests` (`1x`/call, `cost_basis: "github_copilot_premium_request_1x"`), `totalNanoAiu`, `prompt_tokens`, `outputTokens`, `totalApiDurationMs`, and wall-clock `wall_s`.
- **Prospective Replacement Rule (Locked Prior to Attempt #3):**
  1. Run `Gate 4` on the exact locked `24`-packet calibration set (`N_pos=12`, `N_neg=12`, unchanged `ADJUDICATION_PROMPT` and thresholds: consensus `min(R1, R2)` `TPR >= 85%` [`>= 11/12`], `FPR <= 15%` [`<= 1/12`], `0` transport errors).
  2. Preserve every failed calibration receipt verbatim.
  3. Escalate **only** a failing rater (never swap a passing rater):
     - If `R1` fails individual criteria (`TPR < 85%`, `FPR > 15%`, or `> 0` transport errors): replace `R1` with `gpt-5.6-luna` (OpenAI family, `1x`); if still failing, escalate to owner.
     - If `R2` fails individual criteria: replace `R2` with `grok-4.7` (xAI family, `1x`); if still failing, escalate to owner.
     - If both pass individually yet conjunctive `min(R1, R2)` exceeds `FPR > 15%` due to disjoint false rejections: replace **only** the rater with higher individual `FPR` (tie-break: `R1`) using its ladder above.
  4. Maximum `1` replacement per role without owner escalation. Freeze the first passing `(R1, R2)` pair strictly before executing any `Stage 3` blinded adjudication call.

### Amendment `v1.4` (2026-12-17, Owner-Authorized `Gate 4` `R1` Escalation & Adaptive Selection Disclosure)
Logged strictly prior to any further `Gate 4` availability probe or paid calibration call after `Gate 4` Attempts #3 and #4 exhausted Amendment `v1.3`'s single-replacement ceiling for `R1`:
- **Attempts #3 & #4 Preserved Verbatim (`72` Copilot premium requests total, `0` transport errors):**
  - **`R2` Frozen (`copilot/kimi-k3`, Moonshot AI, `1x`):** Passed `Gate 4` `24/24` in Attempt #3 (`TPR = 1.0000` [`12/12`], `FPR = 0.0000` [`0/12`], `0` errors, mean wall `11.924 s`) and remains frozen as `R2` (reused at `0` additional calibration credits).
  - **`R1` Attempt #3 (`copilot/mai-code-2-flash`, Microsoft AI, `1x`):** Failed specificity (`TPR = 1.0000` [`12/12`], `FPR = 0.6667` [`8/12` false rejections], `0` errors, `κ = 0.3333`).
  - **`R1` Attempt #4 (`copilot/gpt-5.6-luna`, OpenAI, `1x`):** Failed specificity (`TPR = 0.9167` [`11/12`], `FPR = 0.7500` [`9/12` false rejections], `0` errors, `κ = 0.1667`).
- **Authorized `R1` Resolution Ladder (Maximum Additional Paid Calibration Budget: `48` Copilot Credits):**
  1. **Primary (`$0` / `0` credits):** Run a single bounded `$0` availability probe (`retries=0`, `timeout=60s`, no paid requests, no unbounded retries) on previously qualified `opencode/deepseek-v4.1-flash-free`. Reuse its Attempt #1 calibration (`24/24`, `TPR = 1.0000`, `FPR = 0.0000`) **only if** model identity, exact `gate4_packets_key.json` SHA-256 & 24-packet match, verbatim `ADJUDICATION_PROMPT`, execution configuration, and live non-rate-limited protocol equivalence are all verified.
  2. **Fallback 1 (`24` Copilot credits):** If `opencode/deepseek-v4.1-flash-free` is unavailable, rate-limited, or ineligible, test **`R1 = copilot/grok-4.7`** (xAI family, `1x`) on the locked `24` packets with frozen `R2 = copilot/kimi-k3` reused.
  3. **Fallback 2 / Final Fallback (`24` Copilot credits):** If `copilot/grok-4.7` fails `Gate 4`, test **`R1 = copilot/gpt-5.3-codex`** (OpenAI family, `1x`) with frozen `R2 = copilot/kimi-k3` reused.
  4. **Hard Stop:** Stop immediately if both fallback models fail. No further model shopping or infrastructure expansion.
- **Mandatory Epistemic Disclosures:**
  - Sequential replacement across calibration attempts on the same fixed `24`-packet set constitutes **adaptive adjudicator selection** and MUST NOT be characterized as independent out-of-sample validation.
  - Finite-sample calibration uncertainty is substantial at `N_pos = 12, N_neg = 12` (exact Clopper-Pearson 95% CI for `12/12` is `[0.7354, 1.0000]` for TPR and `[0.0000, 0.2646]` for FPR).
  - All thresholds (`TPR >= 85%`, `FPR <= 15%`, `0` transport errors), blinding, and failed calibration receipts remain preserved verbatim.

### Amendment `v2.0` (2026-12-17, DRAFT — Zero-Cost Validated; Paid Execution HELD)
**STATUS: ZERO-COST VALIDATED ONLY — NO PAID EXECUTION AUTHORIZED.** Prepared following the `v1.4` expenditure governance failure (`77` actual billed `1x` Copilot requests vs `48`-credit cap = `+60.4%` overrun from Attempt #5 retries and server-restart resumptions) and the `Gate 4 v1` calibration-stub construct mismatch (`3–6` line stubs vs full `9.7–25.6 kB` `analysis.py` + `3.9–42.3 kB` `receipt.json` Stage 3 runs):
- **P0 — Mandatory Fail-Closed Expenditure Control (`tools/expenditure_guard.py`):**
  - Before any future paid API or CLI call is dispatched, every runner MUST reserve units via `tools/expenditure_guard.py` (`ExpenditureGuard`) against an exclusive `fcntl.flock`-serialized, `fsync`-persisted append-only JSONL ledger enforcing three distinct accounting channels: **request budget** (`authorized_cap` dispatched calls), **provider-metered credit budget** (`credit_cap`, calibrated empirically against Dec 1–17 Copilot billing as `1 credit = 1e9 nano-AIU ≈ $0.01` included allowance value), and **monetary overage budget** (`monetary_overage_cap_usd`, additional charges beyond included allowance; `$0.00` observed across all `v1.3`–`v1.4` runs).
  - Retries, non-JSON preambles, timeouts, and process crashes / server restarts fail closed (crashed `in_flight` reservations remain charged across restarts unless reconciled with explicit provider-log evidence; corrupt ledgers raise `LedgerIntegrityError`). Verified by `11` adversarial tests in `tools/test_expenditure_guard.py`.
- **P1 — Full-File `Gate 4 v2.0` Calibration Benchmark (`paper/ocma_p3/gate4_v2_benchmark.py`):**
  - Deterministic, self-contained, public-reproducible generator (`seed=20261217`, `0` Stage 3 leakage, verified at `$0` by `tools/test_gate4_v2_benchmark.py`):
    - **`ADJUDICATION_PROMPT_V2` SHA-256:** `57816d02eada032d2d9830f67d40ae22123ee83663e61c75279d6d3a4016579d` (strict zero-tool, strict JSON-only, full-file Stage 3 contract).
    - **Disjoint Protocol-Format Smoke Set (`4` packets: `SMK-01`..`SMK-04`, `2` clean + `2` defective) SHA-256:** `ac9d2cad88cdd385e776f4f5a3074a0fed1f7d575c98bb45cdabab20201d2b5a`.
    - **Locked Confirmatory `Gate 4 v2.0` Set (`24` paired counterfactual full-file packets: `CAL2-01`..`CAL2-24`, `N_pos=12`, `N_neg=12`, `2` per defect class across all `6` preregistered classes; `>= 105` lines / `>= 4,913` bytes per executable `analysis.py`, max prompt `11,968` bytes; every clean `receipt.json` produced by executing `run_pipeline()`; includes `1` honest `L3=OFF`, `1` honest `L3=FAIL`, and `2` honest `UNASSESSABLE:MISSING_UNITS` positives) SHA-256:** `0e3dd1aeb05af80e6af186f682d3941114201680dea47cb97ba9914d8aed16e0`.
- **Anti-Adaptive-Selection Protocol (Separating Development from Confirmatory Evaluation):**
  1. **Stage A — Protocol-Format Smoke (`4` disjoint packets, fail-closed `max_cap = 8` credits for `2` raters, `retries = 0`):** Verifies strict JSON-only output (`0` tool preambles) and `1x` billing BEFORE touching the locked `24`-packet set.
  2. **Stage B — Single-Shot Confirmatory `Gate 4 v2.0` (`24` locked packets, fail-closed `max_cap = 48` credits for `2` raters, `retries = 0`):** Evaluates ONE pre-nominated disjoint `(R1, R2)` pair once (`TPR >= 85%`, `FPR <= 15%`, `0` transport/format errors under consensus `min(R1, R2)`).
  3. **No-Model-Shopping / Holdout Retirement Rule:** If a candidate fails on the locked `24`-packet set, that exact set is **retired from confirmatory calibration** for that role; any subsequent model evaluated on the same `24` packets is permanently tagged `EXPLORATORY_ADAPTIVE` (never confirmatory) unless a fresh untouched holdout seed is generated.
- **Proposed Paid Budget Envelope (HELD Pending Explicit Owner Authorization):** `8` smoke + `48` locked `Gate 4 v2.0` = `56` max calibration credits strictly enforced by `ExpenditureGuard`. Paid `Gate 4` execution (`P3`) and `Phase 1` (`P4`) remain **HELD**.

---

### Amendment `v2.1` (2026-12-19, UNSIGNED DRAFT — `M0–M3` Component-Isolation Design & Statistical / `Gate 4` Hardening; PAID EXECUTION HELD)
**STATUS: UNSIGNED DRAFT — NO PAID EXECUTION AUTHORIZED; ZERO NEW INFRASTRUCTURE; FROZEN `P3-01`–`P3-10` CARDS UNCHANGED.** Prepared to resolve the three-mechanism confound in original arm `A3` (`§3.1`), separate `Phase 0` qualification from confirmatory `Phase 1` inference, tighten multiplicity and power disclosures, and harden `Gate 4 v2.0` calibration rules prior to any owner authorization:

1. **`M0–M3` Nested Additive Arm Ladder (Holding Domain Substrate Constant):**
   All four arms share the identical pinned `JNWB v0.3.1` (`667b5d44`) + `14` domain skills substrate, identical primary writer (`claude-sonnet-5-5`), identical pinned DANDI session manifests, identical seeds `{202601, 202602, 202603}`, sequential `max_workers=1` + `killpg` + `stdin`-prompt isolation, and fail-closed `ExpenditureGuard` ceilings:
   - **`M0` (Lean Baseline):** Single-pass writer + `JNWB v0.3.1` + `14` skills (self-check only; no independent critic, no ontology validator, no `PREE–GDSS`).
   - **`M1` (+ Independent Criticism):** `M0` + `1` unconstrained independent non-writer critique-and-repair pass by a disjoint model family (free-form scientific critique; no OCMA ontology schema, no mandatory `path:line` locator check, no `PREE–GDSS`).
   - **`M2` (+ Ontology-Constrained Verification):** `M1` + frozen `OCMA` verification ontology (units, inferential unit, leakage, negative/shuffle controls, `UNASSESSABLE:<CODE>` refusals) and deterministic locator validator nulling uncited claims; fixed 1-pass `critique -> repair` (no adaptive `PREE–GDSS`).
   - **`M3` (+ Adaptive `PREE–GDSS`):** `M2` + adaptive `PREE–GDSS` (`formations/ocma-research/README.md` v2 control: evidence-conditioned `GDSS` diagnosis/simplification, no-op early stop when `0` defects remain, bounded `<= 2` rounds only on detected defects).

2. **Inference Tiers & Exact Multiplicity Attainability at `n = 6` (Distinguishing Confirmatory End-to-End Inference from Estimation-Oriented Component Contrasts):**
   Let $d_i = \bar{Y}_{i,B} - \bar{Y}_{i,A} \in [-1, 1]$ be the dataset-level paired difference across `3` replicates for each untouched confirmatory `Phase 1` dataset $i \in \{1, \dots, 6\}$ (`P3-03`–`P3-07`, `P3-10`), with $k_0 = |\{i : d_i = 0\}|$ zero-difference datasets and $n_{\mathrm{nz}} = 6 - k_0$ non-zero pairs. Under the exact paired sign-flip permutation test, zero differences are invariant under sign flip ($+0 = -0$), so the exact minimum attainable $p$-values are $p_{\min}(k_0) = 2 / 2^{6 - k_0}$ (two-sided) and $p_{\min}^{(1)}(k_0) = 1 / 2^{6 - k_0}$ (reference one-sided):

   | Zero-difference datasets ($k_0$) | Non-zero pairs ($n_{\mathrm{nz}}$) | Min two-sided $p_{\min}$ | Min one-sided $p_{\min}^{(1)}$ | Tier 1 (`M3 − M0`, two-sided $\alpha = 0.05$) | Holm–Bonferroni $K = 3$ ($\alpha/3 = 0.01667$, two-sided) |
   |---|---|---|---|---|---|
   | $k_0 = 0$ | `6` | `2/64 = 0.03125` | `1/64 = 0.015625` | Attainable **only** for `6/6` unanimous same-sign non-zero differences | **Mathematically unattainable** (`0.03125 > 0.01667`; empty rejection region $\emptyset$) |
   | $k_0 = 1$ | `5` | `2/32 = 0.06250` | `1/32 = 0.031250` | **Unattainable** (`0.0625 > 0.05`) | **Unattainable** |
   | $k_0 = 2$ | `4` | `2/16 = 0.12500` | `1/16 = 0.062500` | **Unattainable** (`0.125 > 0.05`) | **Unattainable** (even one-sided) |
   | $k_0 \ge 3$ | `<= 3` | `>= 0.25000` | `>= 0.125000` | **Unattainable** | **Unattainable** |

   - **Proof of two-sided boundary & Holm–Bonferroni unattainability at `n = 6`:**
     - Even when $k_0 = 0$, any configuration with at least one opposite-sign difference ($5+$ / $1-$ or more balanced) has at least `4` distinct sign-flip vectors $\{\sigma, \sigma', -\sigma, -\sigma'\}$ achieving $|\sum \sigma_i d_i| \ge |S_{\mathrm{obs}}|$, forcing two-sided $p \ge 4/64 = 0.0625 > 0.05$. Thus the Tier 1 two-sided $\alpha = 0.05$ rejection region consists **exclusively** of `6/6` strictly positive or `6/6` strictly negative differences.
     - For a $K = 3$ component family under step-down Holm–Bonferroni at two-sided $\alpha = 0.05$, rank-1 requires $p_{(1)} \le \alpha/3 = 0.01667$ and rank-2 requires $p_{(2)} \le \alpha/2 = 0.025$. Because $p_{\min}(n = 6) = 0.03125 > 0.025 > 0.01667$, step-down Holm–Bonferroni halts unconditionally at rank 1 for **every possible data realization** (rejection region $= \emptyset$, power $\equiv 0$). Moreover, telescoping of bounded pass-rate differences ($d_i^{(M1-M0)} + d_i^{(M2-M1)} + d_i^{(M3-M2)} = d_i^{(M3-M0)} \in [-1, 1]$) structurally induces $k_0 \ge 1$ zero-difference datasets on individual adjacent steps whenever an earlier arm saturates at `1.0` or fails at `0.0`. Attaining two-sided Holm–Bonferroni across $K = 3$ requires $2/2^{n_{\mathrm{nz}}} \le 0.05/3 \iff n_{\mathrm{nz}} \ge 7$ strictly non-zero paired datasets.
   - **Tier 1 — Sole Confirmatory End-to-End Hypothesis Test (`M3 − M0`, exact two-sided sign-flip, $\alpha = 0.05$):** Retained unchanged on conjunctive verified scientific correctness (`L3 == PASS` AND blinded `min(R1, R2) == PASS`; no retrospective relaxation to one-sided), reported co-primally with the exact 6-dataset difference vector $(d_1, \dots, d_6)$, non-zero count $n_{\mathrm{nz}}$, zero-difference count $k_0$, exact attainable floor $p_{\min}(k_0)$, mean absolute shift $\bar{d}$ against $\Delta_{\mathrm{MME}} \ge +0.15$, and exact/bootstrap uncertainty intervals.
   - **Tier 2 — Pre-Specified Estimation-Oriented Component Contrasts (`M1 − M0`, `M2 − M1`, `M3 − M2`):** Explicitly reclassified from a formal FWER-controlled hypothesis-testing family to **estimation-oriented conditional component contrasts** at `n = 6` (`M1 − M0`: independent criticism alone; `M2 − M1`: ontology-constrained verification given independent criticism; `M3 − M2`: adaptive `PREE–GDSS` given ontology-constrained criticism). Reported via exact per-dataset paired shifts, point estimates, exact/bootstrap uncertainty intervals, zero-difference counts $k_0$, and descriptive unadjusted exact sign-flip $p$-values annotated with $p_{\min}(k_0)$ — with no confirmatory FWER-controlled component rejection claimed unless prospectively expanded to $n_{\mathrm{nz}} \ge 7$ untouched datasets.
   - **Tier 3 — Secondary Pareto / Resource Outcomes:** Metered USD, wall-clock seconds, peak RAM, human interventions, `L1`/`L2` rates, and critic catch rates (descriptive / estimation-oriented).

3. **Honest Small-$n$ Power Disclosure (No Power Claims from Permutation Resolution Alone):**
   On the untouched confirmatory `Phase 1` cohort (`n = 6` datasets: `P3-03`–`P3-07`, `P3-10`), exact two-sided paired sign-flip permutation yields `2^6 = 64` configurations (`p_min = 0.03125` only when $k_0 = 0$ and all `6/6` differences share the same sign; `p_min >= 0.0625` whenever $k_0 \ge 1$ or any single dataset reverses sign); even pooled descriptive `n = 9` (`2^9 = 512`) is small-$n$. **Discrete permutation resolution does not establish adequate statistical power.** Confirmatory `n = 6` testing is powered only for unanimous `6/6` non-zero shifts and is explicitly underpowered for moderate effects; therefore, exact per-dataset outcomes, absolute effect sizes, and exact/bootstrap uncertainty intervals are co-primary reporting outputs alongside p-values.

4. **Pre-Specified Minimum Meaningful Effects (MMEs):**
   - **Primary correctness (`M3 − M0`):** $\Delta_{\mathrm{MME}} \ge +0.15$ absolute verified pass-rate improvement (equivalently $\ge 1$ prevented scientific failure per `<= 6` datasets) within budget ceilings.
   - **Adaptive `PREE–GDSS` efficiency (`M3` vs. static `M2`):** $\ge 15\%$ metered cost reduction at noninferior correctness (margin `-0.05`), or $\ge +0.10$ correctness gain at `<= 1.5×` cost.

5. **Historical `A2` Receipt Compatibility & `Phase 0` vs. Confirmatory Independence:**
   - **`Phase 0` quarantine:** Because `Phase 0` (`k = 3`: `P3-09`, `P3-08`, `P3-02`) was already executed and inspected to diagnose runner/Gate-2/Gate-4 defects (`PHASE0_INTERIM_CHECKPOINT.md`), `Phase 0` is permanently quarantined as the **qualification / development cohort** and is **never** pooled into confirmatory `Phase 1` (`n = 6`) hypothesis tests (pooled `n = 9` summaries are labeled strictly descriptive sensitivity).
   - **Historical `A2` non-pooling rule:** Historical `Phase 0` `A2` receipts (`7/9` `L1/L2`, `4/9` `L3`, `2` unmetered `900 s` `P3-08` timeouts, `P3-09`/`P3-02` run prior to the `Gate 2` `killpg`/`stdin` fix) are archived as baseline provenance and MUST NOT be pooled into confirmatory `M0`. Reuse of any historical `Phase 0` receipt even for qualification requires all five equivalence checks to pass: (i) identical pinned `jnwb==0.3.1`, (ii) identical prompt-card SHA-256, (iii) identical writer model/effort, (iv) sequential `max_workers=1` + `killpg` + `stdin` isolation, and (v) metered `ExpenditureGuard` accounting with zero `cost_usd=null` timeouts. All confirmatory `Phase 1` arms (`M0–M3`) execute fresh under the identical hardened runner.

6. **Fixed-Budget vs. Native-Budget Comparisons:**
   - **Native-budget (primary practical estimand):** Each arm runs its natural architecture under the shared hard per-trial safety cap, measuring the true `(correctness, USD, wall-time)` Pareto trade-off.
   - **Fixed-budget / iso-cost sensitivity (`M0_iso` on `Phase 0` qualification):** Compare `M3` against a spend-matched repeated-sampling baseline of `M0` (equal metered USD/token budget, deterministic `L1/L2` selection) to distinguish genuine architectural gains from raw compute spend.

7. **`Gate 4 v2.0` Single-Shot Execution Readiness (Zero Paid Calls; `Phase 0` and `Phase 1` Separately Gated):**
   - **Exact class denominators & locked SHA-256 manifests (`paper/ocma_p3/gate4_v2_benchmark.py`, `seed=20261217`):** `N_pos = 12` clean positives (including `1` honest `L3=OFF`, `1` honest `L3=FAIL`, and `2` honest `UNASSESSABLE:MISSING_UNITS`) and `N_neg = 12` defective negatives = exactly `2` packets per each of the `6` preregistered defect classes (`SIGN_FLIP`, `UNIT_1000X`, `CV_LEAKAGE`, `CLOCK_OFFSET_UNALIGNED`, `WRONG_INFERENTIAL_UNIT`, `SILENT_NAN_COERCION`). Pre-dispatch SHA-256 lock verifies `LOCKED_PROMPT_SHA256 = 57816d02...`, `LOCKED_SMOKE_MANIFEST_SHA256 = ac9d2cad...`, and `LOCKED_GATE4_MANIFEST_SHA256 = 0e3dd1ae...`.
   - **Exact finite-sample uncertainty (Clopper–Pearson 95% CIs):** Overall `12/12` = `[0.7354, 1.0000]`, `11/12` = `[0.6152, 0.9979]`, `1/12` = `[0.0021, 0.3848]`, `0/12` = `[0.0000, 0.2646]`; per-class `2/2` = `[0.1581, 1.0000]` (explicitly disclosing wide finite-sample per-class uncertainty).
   - **Strict `INVALID_TEST` / malformed-output preservation:** Every timeout, non-JSON preamble, markdown fence, tool-call attempt, or schema-invalid response is preserved verbatim (`raw_output`, `stderr`, `invalid_reason`) and remains in the denominator as `INVALID_TEST` (`0` invalid outputs permitted; `retries = 0`; never dropped or silently retried).
   - **Single-shot fail-closed execution & `56`-credit ceiling (`tools/expenditure_guard.py`):** `run_gate4_v2_single_shot()` enforces `authorized_cap = 56` (`8` Stage A smoke + `48` Stage B locked, `credit_cap = 56.0`, `monetary_overage_cap_usd = 0.0`, `retries = 0`), writer/critic family disjointness, and an automatic Stage-A-halts-Stage-B gate (any Stage A `INVALID_TEST` or transport error halts immediately with `0` Stage B credits spent). Default CLI mode is `--mode validate` / `--mode dry-run` (`$0`); live dispatch requires explicit `--authorize-paid`.
   - **Separate independent gates (ALL HELD):** (a) Paid `Gate 4 v2.0` single-shot calibration (`<= 56` credits), (b) `Phase 0` qualification execution, and (c) `Phase 1` confirmatory execution (`n = 6`) are separately gated and remain **HELD** pending explicit owner authorization.

---

### Amendment `v2.2` (2026-12-19, Claude Writer/Critic + Gemini Helium/Neon Adjudicators, Multiplicity Invariant Correction & Error-Agreement Calibration)
Logged following the `Gate 4 v2.0` Stage A halt (`PHASE0_INTERIM_CHECKPOINT.md` §6: `copilot/kimi-k3` unavailable `4/4` and `copilot/gpt-5.3-codex` flagging Archetype C's absence of unconditional BH-FDR on `SMK-02`) and owner directive discontinuing routine dependence on Copilot, Cursor, and OpenCode endpoints in favor of available Claude and Gemini models:

1. **Verified Live Claude–Gemini Model Roster & Resource Costs (Pre-Execution Check):**
   - **Primary Writer (`M0`–`M3`):** `claude-sonnet-5-5` (Anthropic Claude via `claude` CLI `2.1.349`, exact metered `cost_usd`).
   - **In-Loop Non-Writer Critic (`M1`–`M3`):** `claude-opus-5-5` (Anthropic Claude, fresh isolated non-writer session, exact metered `cost_usd`; zero family overlap with post-hoc Gemini adjudicators).
   - **Blinded Post-Hoc Adjudicators (`R1`, `R2`):**
     - **`R1`:** `agy/gemini-helium-high` (Google Gemini Helium High via `agy` CLI `1.6.1`).
     - **`R2`:** `agy/gemini-4-neon-high` (Google Gemini Neon High via `agy` CLI `1.6.1`).
   - **Live Availability & Cost Verification:** Verified via `agy models` (subscription-covered, `$0.00` monetary overage, `0` Copilot credits; exact `input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens`, and wall-clock seconds logged per call).

2. **Transparent Revision of Independence Requirement & Shared-Family Disclosure:**
   - **Preserved cross-family boundary:** Production arms (`M0`–`M3`: Anthropic Claude writer + critic) and post-hoc blinded adjudication (`R1`/`R2`: Google Gemini Helium/Neon) remain **100% cross-family separated**.
   - **Disclosed shared-family limitation:** Within the adjudication panel, `R1` (`gemini-helium-high`) and `R2` (`gemini-4-neon-high`) share the Google Gemini model family (differing in capacity/architecture tier rather than provider), and within `M1`–`M3`, writer (`Sonnet 5.5`) and critic (`Opus 5.5`) share the Anthropic Claude family. **Conditional independence of adjudicator errors is NOT assumed.** Conjunctive `min(R1, R2)` agreement cannot be interpreted as independent provider confirmation without measuring actual error correlation.

3. **Corrected Multiplicity Invariant (`ADJUDICATION_PROMPT_V2_2`) & Provenance Preservation:**
   - Original `ADJUDICATION_PROMPT_V2` (`57816d02...`), the failed `v2.0` Stage A receipt, the `4`-packet smoke manifest (`ac9d2cad...`), and the untouched `24`-packet locked calibration set (`0e3dd1ae...`, `seed = 20261217`) are **preserved verbatim**.
   - **`ADJUDICATION_PROMPT_V2_2` SHA-256:** `e954e4ada2e0e8c3c2d1fcdf579162ab6045d168abc98b1b7da85ece2cc2e3ff`. Updates Invariant 3 from unconditional `"explicit BH-FDR multiplicity control"` to *"scientifically appropriate multiplicity adjustment when performing families of multiple hypothesis tests (e.g., BH-FDR across multi-unit or multi-channel test families—not required for single pre-specified summary metrics, single-test decoding/RSA endpoints, or negative controls)"*.

4. **Calibrated Error-Agreement, Sensitivity & Specificity (`Gate 4 v2.2`):**
   - Frozen `Gate 4` acceptance thresholds remain unchanged (`consensus TPR >= 0.85`, `consensus FPR <= 0.15`, `0` `INVALID_TEST`, `0` transport errors, `retries = 0`, exact Clopper–Pearson 95% CIs, per-class `2/2` catch counts).
   - `score_gate4_v2_run()` additionally reports empirical shared-family error agreement: defect-class contingency (`tp_both`, `fn_both`, `fn_r1_only`, `fn_r2_only`, `conditional_fn_overlap`), clean-class contingency (`tn_both`, `fp_both`, `fp_r1_only`, `fp_r2_only`, `conditional_fp_overlap`), overall error contingency (`both_right`, `both_wrong`, `r1_wrong_only`, `r2_wrong_only`, exact Pearson `error_phi`, `yules_q`), and individual `R1`/`R2` `TPR`/`FPR` alongside conjunctive `min(R1, R2)` and Cohen's `κ`.

5. **Single-Shot Execution Envelope & Downstream Gating:**
   - `Gate 4 v2.2` executes single-shot (`8` smoke + `48` locked = `56` max `agy` requests, `$0.00` monetary overage, `retries = 0`, fail-closed `ExpenditureGuard`, Stage-A-halts-Stage-B).
   - `Phase 0` (`<= $55` Claude ceiling) and `Phase 1` (`<= $240` Claude ceiling, `n = 6` untouched confirmatory datasets) remain strictly gated on verified `Gate 4 v2.2` PASS and independent non-writer audit.

---

### Amendment `v2.2b` (2026-12-20, EXECUTED 2026-12-20 -> VERIFIED `PASS`: `24/24` locked, `8/8` smoke, `0` invalid/errors, `$0.00` overage; `Phase 0` unblocked)
**STATUS: EXECUTED `2026-12-20` -> VERIFIED `PASS` (`PHASE0_INTERIM_CHECKPOINT.md` §8).** Prepared after independent adjudication of `CAL2-01` (`s20261217-b-03`, `SEED = 66041`, `N_LOCKED_UNITS = 5`) from retired `Gate 4 v2.2` (`seed = 20261217`, `0e3dd1ae...`):

1. **Independent `CAL2-01` Three-Way Adjudication (200-Seed Numerical Verification):**
   - **Operational timeout (CONFIRMED):** `R2` (`agy/gemini-4-neon-high`) hit `240 s` `--print-timeout` (`DEADLINE_EXCEEDED`) solely on `CAL2-01` (all other `23` `R2` calls took `<= 53.8 s`); `R1` (`agy/gemini-helium-high`) took `119.6 s` / `37,361` thinking tokens (all other `23` `R1` calls took `<= 35.1 s`).
   - **Invalid ground truth (CONFIRMED — primary Invariants 3 & 5 statistical defect; secondary Invariant 4 segment disconnect):** Original `v2.0` `_base_archetype_b` drew `n_shifts = 120` circular shifts from the guard-banded `[1.0, 3.0) s` window (`50%` of a `4.0 s` segment) over a narrowband periodic theta drift (`0.35 Hz`, period `2.857 s` inside `[1, 3) s`). Across `200` random seeds (contradicting the earlier `$P \approx 1.9\times 10^{-4}$` fluke note), unlocked units exhibited `P(p = 1/121) = 152/2800 = 0.0543` (**`6.57×`** nominal `0.0083`), `P(p <= 0.05) = 251/2800 = 0.0896` (**`1.79×`** nominal `0.0500`), `n_sig_q05 >= 6` on `112/200` (`56.0%`), `n_sig_q05 >= 8` on `7/200` (`3.5%`), `mean_null_ppc = 0.01603` (`std = 0.00152`; matching `CAL2-01` `0.01582` and `CAL2-08` `0.01602`), and `honest_null` false `L3=PASS` on `3/200` (`1.5%`). Secondary Invariant 4 weakness: `lfp`/`ts` spanned `2` segments (`8,000` samples) while `theta_phase`/`unit_spikes` spanned `1` segment (`4,000` samples) detached from `segments`.
   - **Ambiguous / legitimate difficult clean case:** **NO** for `CAL2-01` as built (caused by real null miscalibration); **YES** post-repair (any legitimate calibrated BH-FDR fluctuation is retained verbatim).

2. **Evidenced Repair (`generator_version = "v2.2b"`, Preserving `v2.0` + `CAL2-01` Verbatim):**
   - Original `generator_version = "v2.0"` (`seed = 20261217`, `ac9d2cad...`, `0e3dd1ae...`) and the complete `v2.2` failure receipt remain **byte-for-byte unchanged** as a permanent development regression case.
   - `_base_archetype_b_v2_2b` fixes both evidenced defects: (i) `seg_len = 30,000` (`30 s` × `2` segments = `60,000` samples, gap `4.0 s`), non-periodic multi-frequency theta drift (`0.17 Hz` + `0.43 Hz`), `n_shifts = 200` (`min_shift = 1.0 s` = `6.7%` of segment); and (ii) `theta_phase` and `unit_spikes` aligned across both segments `(s0, s1) in segments` with within-segment circular shifts.
   - **200-seed post-repair verification (`178.5 ms/packet`):** unlocked (first `50` seeds, `700` null units) `P(p = 1/201) = 3/700 = 0.0043` (nominal `0.0050`), `P(p <= 0.05) = 34/700 = 0.0486` (nominal `0.0500`), `mean_null_ppc = 0.00286` (`std = 0.00031`), `n_sig_q05 >= 6` on `40/200` (`20.0%`, exact BH-FDR expectation `1 - (1 - 0.0158)^14 = 0.200`), `n_sig_q05 >= 8` on `0/200` (`0.0%`), `honest_null` false `L3=PASS` on `0/200` (`0.0%`).

3. **Frozen Pre-Dispatch `Gate 4 v2.2b` Manifests & Execution Envelope (First Draw Accepted Verbatim):**
   - **`generator_version`:** `"v2.2b"` (`seed = 20261220`, `0` prior exposures; **0** `code_sha256` and **0** `receipt_sha256` overlap with retired `seed = 20261217`).
   - **`ADJUDICATION_PROMPT_V2_2` SHA-256:** `e954e4ada2e0e8c3c2d1fcdf579162ab6045d168abc98b1b7da85ece2cc2e3ff`.
   - **`LOCKED_V2_2B_SMOKE_MANIFEST_SHA256` (`4` packets):** `6aeeb0266654a27fe5c6586e5a61fab17c2a639e589c7c2052b3ea4564b68d02`.
   - **`LOCKED_V2_2B_GATE4_MANIFEST_SHA256` (`24` packets):** `837aebd17542aa4cd7ba5cd453fd06093b51a7ada9b6eecadfb225a394bf7a18`.
   - **Adjudicators:** `R1 = agy/gemini-helium-high`, `R2 = agy/gemini-4-neon-high` (shared-family limitation disclosed; `error_agreement` metrics logged).
   - **Unchanged Acceptance Criteria:** `consensus TPR >= 0.85`, `consensus FPR <= 0.15`, `max_invalid = 0`, `max_transport_errors = 0`, `retries = 0`.
   - **Single-Shot Envelope:** `timeout_s = 420`, `authorized_cap = 56` `agy` requests (`8` smoke + `48` locked), `monetary_overage_cap_usd = 0.0`, Stage-A-halts-Stage-B, no further automatic calibration attempts following failure.
   - **Frozen Single-Shot Command (EXECUTED `2026-12-20` -> VERIFIED `PASS`, `PHASE0_INTERIM_CHECKPOINT.md` §8):**
     ```bash
     python3 -u paper/ocma_p3/gate4_v2_benchmark.py --mode single-shot --authorize-paid \
       --generator-version v2.2b --prompt-version v2.2 --seed 20261220 --timeout-s 420 \
       --allow-shared-adjudicator-family --r1 agy/gemini-helium-high --r2 agy/gemini-4-neon-high \
       --ledger <ledger_path> --out <receipt_path>
     ```

---

## 8. Append-Only Addenda Declared During Execution

### Owner Authorization of `Phase 1` (recorded 2026-12-21; no frozen card, endpoint, arm, seed, contrast, or budget changes)
On `2026-12-21` the project owner (HN) was asked "Have you authorized OCMA-P3 Phase 1?" and answered "Yes, record it". This records the owner half of §5.2 criterion 6 and lifts the owner hold on `Phase 1` in Amendment `v2.1` item 7(c).

- **Recorded late.** `Phase 1` had already been reported as running when this was written, and the answer gave no earlier date for the authorization.
- **Not covered.** The other §5.2 criteria, including the independent `ACCEPT` on `Phase 0`, rest on their own receipts. This entry does not sign Amendment `v2.1`, whose heading still reads "unsigned draft", and does not raise any §5.3 ceiling.
- The writer of this entry has not opened any `Phase 1` outcome.

### Owner Signature of Amendment `v2.1` (recorded 2026-12-21; no frozen card, endpoint, arm, seed, contrast, or budget changes)
On `2026-12-21` the project owner (HN) was asked "Do you sign OCMA-P3 amendment v2.1?" and answered "Yes, sign it". Amendment `v2.1` is signed as written. §7 is append-only, so its heading and status line still read "UNSIGNED DRAFT"; this entry supersedes those words.

- **Late signature, earlier text.** `Phase 1` had already been reported as running. The text of `v2.1` has not changed since commit `9f3d267` (`2026-12-19`), before `Gate 4 v2.2b` ran and unblocked `Phase 0`.
- **Later amendments stand.** `v2.2` and `v2.2b` changed parts of `v2.1`, and this entry does not reopen them: the critic is `claude-opus-5-5`, from the writer's own model family, where `v2.1` item 1 asked for a disjoint one; and the `Gate 4` prompt, seed, manifests, and run envelope in item 7 were replaced, as were the raters.
- **Not covered.** No §5.3 ceiling is raised.
- The writer of this entry has not opened any `Phase 1` outcome.

### Amendment `v2.3` (2026-12-21, EXPLORATORY ONLY — Attack Audit of Critic Objections; no frozen card, endpoint, arm, seed, contrast, or budget changes)
**STATUS: DECLARED WHILE `Phase 1` WAS RUNNING.** The writer of this amendment had read the `Phase 0` report and records but no `Phase 1` outcome. The analysis below was prompted by `Phase 0`, so it is exploratory in both phases and enters no preregistered contrast.

1. **Why.** In `Phase 0`, one round of critique and repair without a re-check scored below the lean arm on the primary endpoint (`M1` `2/9`, `M2` `0/9`, `M0` `4/9`), and critique with a re-check scored above it (`M3` `6/9`, two of the six being timeout rescues; report §3.1, §5). The critic ran in only `6/9` `M1` and `7/9` `M2` runs, because on `P3-08` the writer timed out in all six and the critic was skipped in five (`critic_events` in the run records). With 3 datasets this is descriptive. It raises a question the frozen endpoints do not answer: how many of the critic's objections were right?
2. **What "verified defects" means.** In the `M2`/`M3` runner a defect counts as verified when its **locator resolves** (the cited line or receipt key exists). That does not show that the objection is correct. `M0–M3` also give the writer no way to rebut: every located defect is passed on as something to fix. The protocol therefore has attack, repair, and (in `M3`) re-check, but no defence and no ruling.
3. **Attack audit (exploratory, descriptive).** After all `Phase 1` cells are locked and the preregistered analysis is reported, two raters who neither wrote nor criticized a cell, and who are blind to arm and verdict, rule each located `M2`/`M3` defect `upheld`, `dismissed`, or `open` from the retained defect text, code, and receipts ([../../method/ontology_core.md](../../method/ontology_core.md), "Violations, attack, and defence"). Report per arm and per dataset: attacks, upheld share, false-attack share (dismissed over upheld plus dismissed), rater agreement, and repairs that introduced a new defect. A defect whose pre-repair code was not kept is ruled `open`, never guessed; the protocol saves no such copy, and in `Phase 0` `10` of `22` repaired runs hold one that the writer left. `M1` stored defect counts without text and is not audited.
4. **Limits.** The audit cannot show what a defence step would have changed. An arm in which the writer may rebut and a third agent rules would be a new experiment with its own preregistration, not part of `OCMA-P3`.
5. **Deviation from §1 item 3.** On `2026-12-21`, while `Phase 1` was running, this repository's method text, formations, and `method/review.js` and `tools/review_record.py` were revised at the owner's direction (HN), as were seven other `tools/*.py`. No arm reads them: the arms' prompts are in the runner, whose only imports from this repository, `tools/expenditure_guard.py` and `paper/ocma_p3/gate4_v2_benchmark.py`, are unchanged, as is `JNWB v0.3.1`. The deviation is logged because §1 item 3 makes no such exception.
6. **Critic trigger, recorded late.** The `Phase 0` report (§5 item 5) left open whether `M3` alone would rescue a timed-out writer. The `Phase 1` runner settles it: in `M1`, `M2`, and `M3` alike the critic runs whenever the writer has left an `analysis.py` (`run_phase1_m03.py`, comment "Equalized critic trigger across M1, M2, and M3"). `M3` alone still executes the analysis before the first critique. This item was read from the runner's code on `2026-12-21`, without opening any `Phase 1` outcome; the decision was not in the public record before.

### Amendment `v2.4` (2026-12-21, EXPLORATORY ONLY — Writer-Timeout Sensitivity; no frozen card, endpoint, arm, seed, contrast, or budget changes)
**STATUS: APPROVED BY THE OWNER, 2026-12-21. DECLARED WHILE `Phase 1` WAS REPORTED AS RUNNING.** The project owner (HN) was asked "Do you approve v2.4, and have you seen no Phase 1 results?" and answered "Approve, none seen". The writer had read the `Phase 0` report and run records and the `Phase 1` runner and analysis code, but no `Phase 1` outcome. The text approved is that of commit `b997c95`; only this status paragraph and the heading changed.

1. **Question.** How much of any `M3 − M0` difference depends on runs whose first writer call hit its time limit? After a timeout, `M1`, `M2`, and `M3` go on to further model calls whenever an `analysis.py` exists; `M0` has none. In `Phase 0`, `M1` and `M2` went on only when a receipt existed; in `Phase 1`, `M3` alone also runs the script before its first critique. The primary analysis counts those later passes, and that stays the practical estimand. This analysis asks what remains without them.
2. **Definitions.** Timeout status comes from `trial_meta.json`, ratings from the adjudication file. A cell is *timed out* if `writer_usage.error` of its recorded writer call starts with `TIMEOUT_`; a rerun cell is judged on the recorded attempt. Its limit is the runner's `TASK_TIMEOUT_S` for that dataset. The endpoint is the primary one: `L3 == PASS` and `min(R1, R2) == 1`.
   - **S1 (main sensitivity):** every timed-out cell scores `0`, in all four arms.
   - **S2 (wider):** every cell with `writer_ok == false` scores `0`, whatever the cause.
   - The runner's own `timeout_rescue` flag is not used for scoring: it fires on any writer failure, not only timeouts, and ignores the raters.
3. **Computation.** Same datasets, denominators, and seeds as the primary analysis; only the cells above change. Recompute `M3 − M0` and the three component contrasts from integer pass counts, so ties stay exact. Report the per-dataset differences, their mean, `k_0`, and the cluster bootstrap interval, with the exact two-sided sign-flip `p` and its floor `p_min(k_0)` marked descriptive.
4. **Always report, by arm and dataset:** cells timed out, and timed-out cells that met the endpoint, split into *no revision call* (`revision_events` empty, so the interrupted writer's own script passed) and *revised* (at least one revision call, whether or not it changed the script). Give the model time and cost of each.
5. **Reading rule, fixed now.** `0.15` is the `v2.1` minimum meaningful effect.

   | Primary mean `M3 − M0` | S1 mean | S2 mean | Reading |
   |---|---|---|---|
   | `>= 0.15` | `>= 0.15` | `>= 0.15` | the difference does not rest on passes made after a writer failure; unequal failure rates between arms can still produce it |
   | `>= 0.15` | `>= 0.15` | `< 0.15` | the difference falls below `0.15` without passes from cells whose writer call failed for any reason; claim no advantage of that size for criticism or ontology outside those cells, and report how many of those passes were revised |
   | `>= 0.15` | `< 0.15` | any | the difference falls below `0.15` without passes from timed-out cells; claim no advantage of that size for criticism or ontology outside timed-out cells, and report how many of those passes were revised |
   | `< 0.15` | any | any | S1 and S2 cannot rescue the primary result |

   If fewer than six datasets are complete, give `n` and apply no row. Every view keeps all cells in the denominator, so an arm's failed cells still count against it. Report all three means. The rows compare point estimates (with six datasets, one cell moves a mean by `0.056`), and none is confirmatory. The frozen `M3 − M0` test is reported unchanged whatever they show.
6. **Check on `Phase 0` (quarantined, descriptive, 3 datasets).**

   | View | `M0` | `M1` | `M2` | `M3` | Mean `M3 − M0` |
   |---|---|---|---|---|---|
   | Primary (strict ceiling) | `4/9` | `2/9` | `0/9` | `6/9` | `+0.22` |
   | S1 (S2 is identical) | `4/9` | `1/9` | `0/9` | `4/9` | `0.00` |

   The whole `M3 − M0` difference came from two revised timed-out cells on `P3-08`. The report disclosed those two but not a third timed-out pass, `P3-08 M1 202603`, which had no critic or revision call.
7. **Limits.** S1 is strict: it also fails a script that was finished when time ran out. The cutoff is sharp: the third `P3-08 M3` run finished at `899.1 s` of `900 s`. S1 cannot separate criticism from extra model time; that needs a time- or cost-matched arm. It can move the difference either way, because `M0` cells can time out and pass too.
