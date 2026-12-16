# JNWB Literature Replication & Methodological Qualification Inventory (`2026-12-08`)

- **Source:** `HNXJ/jnwb@dev` (`7bb2518985482a638879887e773e41090c52053b`, declared version `0.2.19`, pre-release `0.2.20` candidate)
- **Target:** `HNXJ/ocma@dev` (`OCMA-1`)
- **Epistemic Tagging:** All numbers come from on-disk receipts, ledgers, and test outputs in `HNXJ/jnwb`. Per-task LLM token/USD costs were not logged in `jnwb` and are explicitly recorded as `UNKNOWN / NOT_RECORDED`.

---

## 1. Literature Reference & Claim Verification Surface (`docs/references.md`)

`artifacts/evidence/0.2.14/reference_claims_ledger.md` audits all **92** claim cells of `docs/references.md` (verified by `tests/test_reference_claims_ledger.py` and `tests/test_references_resolve.py`):

| Ledger Verdict | Count | Meaning |
|---|---:|---|
| `cut` | 59 | Narrowed to what title, abstract, and code decide |
| `reworded` | 6 | Narrowed or rephrased against full text |
| `confirmed` | 13 | Full-text quote verified against primary source |
| `kept` | 14 | Core textbooks retained by 2026-10-23 ruling (no full-text re-grade) |
| `unrecorded` | 0 | Zero ungraded cells |

**Domain coverage in `docs/references.md` (DOIs/ISBNs verified against Crossref/DataCite/Open Library):**
- **Signal processing (5):** Welch (1967), Thomson (1982), Torrence & Compo (1998), Donoghue et al. (2020), Virtanen et al. (2020)
- **Laminar analysis (7):** Mendoza-Halliday et al. (2024), Bastos et al. (2018, 2021), Mitzdorf (1985), Nicholson & Freeman (1975), Major et al. (2025), Mendoza-Halliday et al. (2023 Dryad v8)
- **Coherence & phase (7):** Nolte et al. (2004), Vinck et al. (2010, 2011), Dahlhaus (2000), Maris, Schoffelen & Fries (2007), Bastos et al. (2020), Berens (2009)
- **Directed connectivity (11):** Granger (1969), Geweke (1982, 1984), Lütkepohl (2005), Nolte et al. (2008), Schreiber (2000), Marschinski & Kantz (2002), Wilson (1972), Dhamala, Rangarajan & Ding (2008), Haufe et al. (2013), Winkler et al. (2016)
- **Information & statistics (11):** Shannon (1948), Holm (1979), Maris & Oostenveld (2007), Phipson & Smyth (2010), Benjamini & Hochberg (1995), Benjamini & Yekutieli (2001), Przyborowski & Wilenski (1940), Clopper & Pearson (1934), Pitman (1937), Mann & Whitney (1947), Efron (1979)
- **Spiking & unit quality (13):** Fleiss (1971), Cohen & Kohn (2011), de la Rocha et al. (2007), Churchland et al. (2010), Wagenaar et al. (2006), Gerstein & Kiang (1960), Nawrot et al. (1999), Siegle et al. (2021), Jia et al. (2019), Shinomoto et al. (2009), Hill et al. (2011), Llobet et al. (2022), Cohen (1960)
- **Waveform clustering, RSA, artifact repair, NWB (17):** Lee et al. (2021, 2023), McInnes et al. (2018), Blondel et al. (2008), Lambiotte et al. (2008), Kriegeskorte et al. (2008), Gretton et al. (2005), Kornblith et al. (2019), Robert & Escoufier (1976), Székely et al. (2007), Cunningham & Yu (2014), Varma & Simon (2006), Cortes & Vapnik (1995), Bigdely-Shamlo et al. (2015), Leys et al. (2013), Teeters et al. (2015), Rübel et al. (2022)
- **Pitfalls table (5):** Bastos & Schoffelen (2016), Vezoli et al. (2021), Friston et al. (2014), Barnett & Seth (2011), Nejat & Hajipour Sardouie (2021)

---

## 2. Explicit Study Replications (`docs/references.md` § "Studies jnwb reproduces")

| Study | Quantity Checked & Acceptance Criterion | Outcome | Scope Limit / Negative Caveat | Receipt (`tests/`) |
|---|---|---|---|---|
| **Fleiss (1971)** `10.1037/h0031619` | Overall kappa = `0.430` (to 3 decimals) on 30 patients x 6 raters x 5 categories | **PARTIALLY REPLICATED (PASS)** | Table transcribed from R `irr`/`lagree`; only overall kappa checked, not per-category kappas | `test_spiking.py::TestFleissKappa::test_reproduces_the_worked_example_of_fleiss_1971` (CI) |
| **Hill, Mehta & Kleinfeld (2011)** `10.1523/JNEUROSCI.0971-11.2011` | Worked example (`N/T=10 Hz`, `tau_R=3 ms`, `tau_C=1 ms`, `T=1000 s`, 20 violations -> `f=0.05`) matches closed-form smaller root at `rtol=1e-12` | **REPLICATED (PASS)** | Paper gives no raw recording; test constructs spike train yielding exact violations | `test_unit_quality.py::test_refractory_contamination_reproduces_the_worked_example_of_the_source` (CI) |
| **Major et al. (2025) / Mendoza-Halliday et al. (2023 Dryad v8)** `10.1038/s41593-025-02168-x`, `10.5061/dryad.9w0vt4bnp` | `vFLIP2.m` MATLAB outputs (`omega`, `goodness`, `bands`, `channels`) across 4 windowed cases + 5 empty cases at `rtol=1e-9`; raw/trial/cell `vflip2_from_lfp` PSD & result at `rtol=1e-9` | **REPLICATED (PASS)** | Checked against MATLAB code outputs, not paper figures; `test_dryad_test_data_match_vflip2_m` runs locally when Dryad files are present (skipped in CI) | `test_vflip2.py`, `test_vflip2_from_lfp.py` (CI + local Dryad) |
| **Siegle et al. (2021) / Jia et al. (2019)** `10.1038/s41586-020-03171-x`, `10.1152/jn.00680.2018` | Waveform half-width, repolarization slope, spread, and `amplitude_cutoff` match AllenInstitute `ecephys_spike_sorting@919992748a53` on fixed cases | **PARTIALLY REPLICATED (PASS)** | Checked against `ecephys_spike_sorting` code, not paper figures; `waveform_duration`, `waveform_snr`, and `presence_ratio` are not checked | `test_unit_quality.py::test_the_waveform_measures_reproduce_the_source_on_a_fixed_unit`, `test_the_amplitude_cutoff_reproduces_the_source_on_fixed_amplitudes` (CI) |

---

## 3. Methodological Qualification, Calibration & Negative Results

| Receipt / Study | Acceptance Criterion | Observed Outcome & Negative Results | Receipt Path |
|---|---|---|---|
| **`vflip` Calibration (0.2.4)** | Pooled null FPR `<= 0.05`, recoverable TPR `>= 0.80`, median `|c* - c_true| <= 1.5` contacts, grid FPR spread `<= 0.05` | **PASS** at `tau = 3.75`: rank AUC `1.0000` (810 vs 120), FPR `0.000`, TPR `0.999`, median err `1.41` contacts, grid spread `0.000` | `artifacts/benchmarks/calibration/vflip_calibration_0.2.4.md` |
| **`xflip` Calibration (0.2.5) + Nuisance** | Omnibus `p <= 0.05` FPR across white, AR(1), common-response, Toeplitz, heterogeneous nulls | **PASS**: `0.000` (white, `n=30`), `0.067` (AR noise, `n=30`), `0.000` (periodic common, `n=30`); `xflip_nuisance` confirms scaling invariance (`diff = 0`) | `artifacts/benchmarks/calibration/xflip_calibration_0.2.5.md`, `artifacts/evidence/0.2.13/xflip_nuisance.md` |
| **`vflip2` Recovery & Nuisance (0.2.13–0.2.20)** | Unconditional recovery within 1 contact `>= 90/100`; null acceptance `<= 5/100` | **EXPLICIT NEGATIVE RESULT (FAILED TARGETS, DOCUMENTED IN `CHANGELOG.md`):** detection `100/100`, unconditional recovery **`29/100`** (95% CI `[0.2036, 0.3893]`, missed `>=90`), null acceptance **`24/100`** (95% CI `[0.1602, 0.3357]`, missed `<=5`); noiseless control `13/16`; 80/80 oracle tables bit-exact (`verify_frozen` PASS) | `artifacts/evidence/0.2.13/vflip2_recovery.md`, `vflip2_nuisance.md` |
| **`vflip2` vs `vflip` Separation (0.2.14–0.2.20)** | Empirical 95th-percentile threshold `T` on `|vFLIP2 - vFLIP|` under `snr=0` | **PASS**: 400 draws, 117 defined, `T = 22.8002` contacts (`estimator_sha256` current at `7bb25189`) | `artifacts/benchmarks/calibration/vflip2_separation_0.2.14.md` |
| **`curate_and_label` Calibration (0.2.14–0.2.20)** | Synthetic `synth_laminar_motif` (`snr=20` vs `snr=0`, 2,784 trials) | **PASS**: `estimator_sha256 = 8a44ad4bef1037eb` current at `7bb25189`, `FLAGGED: none` | `artifacts/benchmarks/calibration/curation_calibration_0.2.14.md` |
| **`pooled_laminar_contrast` (0.2.18)** | 1,000 runs/arm (`n_shuffles=10000`, `alpha=0.05`): `false_positive_max <= 62`, `prevalence_power_min >= 679` | **PASS**: reference diagnostic + library receipt bound by hash (`tests/test_pooled_laminar_calibration_receipt.py`) | `artifacts/benchmarks/calibration/pooled_laminar_contrast_0.2.18_raw.json` |
| **CUDA Parity (0.2.4) & GPU Launch Overhead (0.2.5)** | Real RTX A4000 execution (`h2d/d2h > 0`, zero fallback `RuntimeWarning`) + parity vs CPU | **PASS (with historical negative repairs):** fixed `vflip_from_lfp` (`0/0` silent non-GPU -> repaired), `fit_var_bivariate` (`ridge > 0` skip -> repaired), `gpu_pca` (`8.005` f32/sign mismatch -> `1.91e-12`); spectral/TFR CuPy diffs `1.74e-17` to `7.89e-16` | `artifacts/benchmarks/calibration/cuda_parity_0.2.4.md`, `artifacts/benchmarks/performance/gpu_launch_overhead_0.2.5.md` |
| **`18-14` `evoked_csd_sink` Corrections Study (0.2.20)** | 3 analytical oracles + 3 control families (`n=50` each, `32` contacts, `100 um`) | **BASELINE NEGATIVE RESULT (HELD FOR OWNER RULING):** `0.2.19` baseline has `42/50` edge false-accept on Family 1 (5x edge-noise null), **`0/50`** interior recovery and `29/50` false edge on Family 2 (med err `1300 um`), and **`13/50`** floor-bound at `t0=15 ms` (Family 3). Combined `C1+C2+C3` achieves `3/50` Family 1 edge false-accept, **`42/50`** Family 2 recovery (med err `50 um`, `1/50` false edge), and **`0/50`** Family 3 floor-bound. Code held pending owner ruling | `artifacts/evidence/0.2.20/csd_corrections_receipt.md` |
| **`17-144` `isi_cv` Provenance & `17-099` Equivalence** | Locate `0e06993c`, `9980f58d`, `5fa63dd3`; verify semantic equivalence | **HISTORICAL PROVENANCE `UNKNOWN / NOT_FOUND`:** exhaustive sweep of git stores/bundles did not recover the 3 commits; mitigated via shipped current-version `isi_cv` equivalence card (`R9`) and `17-099` review-based equivalence | `artifacts/evidence/0.2.17/17-144_provenance.md`, `17-099_equivalence.md` |
| **Frozen Validated AST Registry** | Every frozen function matches AST SHA-256 and names existing mutant-killing tests | **PASS (Gate 19):** 26 functions tracked (`cross_area_coherence`, `granger`, and `imaginary_coherency` updated under R4; all 26 green) | `artifacts/process/frozen_validated.json` |

---

## 4. Available Task-Level Cost & Runtime Telemetry

Per-task LLM token/USD costs are `UNKNOWN / NOT_RECORDED` in `jnwb`. Observed engineering, suite, and commit telemetry across `0.2.20` (`dedc1c6d..7bb25189`):

| Phase / Metric | Observed Value | Provenance |
|---|---|---|
| Total `0.2.20` commits (`dedc1c6d..7bb25189`) | `33` commits across Waves 0–9 + `XFER-08`/`11` | `git log --oneline dedc1c6d..7bb25189` |
| Full test suite (`0.2.19` at `dedc1c6d`) | `442.44 s` (`-n 11`) | `artifacts/evidence/0.2.20/baseline_0.2.19.json` |
| Full test suite (`0.2.20` Wave 3d idle at `0084957e`) | `266.97 s` (`-n 11`, `11,708 passed`) | `artifacts/evidence/0.2.20/blocks.md` |
| Full test suite (`0.2.20` Wave 8 at `b8c1f026`) | `275.84 s` (`-n 11`, `11,749 passed`) | `jnwb_suite.sh` |
| Full test suite (`0.2.20` Wave 9 idle at `8225d742`) | `290.75 s` (`-n 11`, `11,764 passed`) | `jnwb_suite.sh` |
| Full test suite (`0.2.20` Wave 9 rebased at `7bb25189`) | `474.04 s` (`-n 11`, `11,766 passed`, host contention) | `jnwb_suite.sh` |
| Calibration script wall clocks (Wave 9) | `calibrate_curation.py`: `106.0 s` (2,784 trials); `calibrate_vflip2_separation.py`: `53.0 s` (400 draws) | Direct stdout receipts |
| Per-task LLM token / USD cost | `UNKNOWN / NOT_RECORDED` | Not logged in `jnwb` repository receipts |
