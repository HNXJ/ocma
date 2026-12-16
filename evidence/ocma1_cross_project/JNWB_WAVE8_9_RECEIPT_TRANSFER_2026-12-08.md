# JNWB Wave 8–9 Optimization & Verification Receipt Transfer (`2026-12-08`)

- **Source:** `HNXJ/jnwb@dev` (`3aee7101`, `b8c1f026`, `7bb25189`)
- **Target:** `HNXJ/ocma@dev` (`OCMA-1`)
- **Baseline Reference:** `0.2.19` (`dedc1c6d`) -> `0.2.20` candidate (`7bb25189`)
- **Holds Preserved:** `18-14` (`evoked_csd_sink` code held pending owner ruling), `18-15`, `20-15` (`AUTONOMY: none`, `main` push, tag, PyPI, `jnwb.__version__ == "0.2.19"`).

---

## 1. Wave 8: Scientific Correctness & Architecture Deduplication (`3aee7101`, `b8c1f026`)

1. **`20-21` Scientific & mathematical defect fixes:**
   - `jnwb/connectivity/_network.py`: fixed `_directed_network_granger_precomputed` (`max_lag=20`, `_granger_order_cap`, per-pair `n_trials`/`n_times` instead of `node_trials[0].shape`, reused `_series_diagnostics`, strict `n_surrogates == 0` & `criterion`).
   - `jnwb/artifact_repair.py`: replaced fixed `_MAD_FLOOR = 1e-9` in `_floored_robust_z` with scale-relative `scale_floor = eps * max(|diff|)` (`scale = np.where(mad > scale_floor, mad, scale_floor)`), restoring amplitude scaling invariance `[1e-11..1e3]` while preserving zero-MAD spike flagging; added `times_ms`/`exclude_window_ms`/`freqs_hz` guards.
   - `jnwb/spectral/_coupling.py`: enforced `min_segments=3` in `partial_coherence`, scoped singularity refusal to `check_mask` (in-band frequencies), added constant per-segment detrending to `wpli` CPU & CUDA, and added finite checks on `wpli` `freq_range`.
   - `jnwb/statistics/_cluster.py`: added two-pass variance fallback in `_paired_perm_t` (`v * (n_obs - 1) <= 1e-8 * sum_diff2`) to eliminate catastrophic cancellation at `1e7+` offsets, and refused explicit `paired=True, scheme="within_group"`.
   - `jnwb/jrsa/_metrics.py`: fixed `_transfer_entropy` NaN/short-input fabrication (`NaN` vs `0.0`) and switched `_granger` lag selection to common-sample AIC (`n_eff = len(a) - max_lag`).
   - Medium guards added in `spiking.py`, `artifact_detection.py`, `connectivity/_granger.py`, `decoding.py`, `filtering.py`, `analyzers.py`, `spectral/_psd.py`, `statistics/_tests.py`, and `laminar_curation.py` (`_robust_z_std_fallback` preserving `NaN`).
2. **`20-22` Architecture deduplication:**
   - Unified lazy export dispatch via `make_lazy_getattr` (`jnwb/_lazy_exports.py`, with `sys.modules["jnwb"]` unshadowing guard) across all 7 facades (`nwb`, `signal`, `spikes`, `spectral`, `laminar`, `statistics`, `decoding`).
   - Unified `_linear_gram_cosine` (`_cka`/`_rv`), `random_derangement` (`jnwb/permutation.py`), `_resolve_window_rows` (`_xflip`/`_zflip`), `_record_qs`, `_resolve_segment_params`, and regenerated `docs/api.md`.
3. **Wave 8 Verification:** `Wave 8 Critic Reviewer` (`cad29119`, 3 blocking findings fixed) -> `Wave 8 Delta Critic Reviewer` (`9cc47709`) **`VERDICT: ACCEPT`**; `harness_gate.py` `22/22 PASS`; `jnwb_suite.sh` at `b8c1f026`: **`11,749 passed, 0 failed`** (`275.84 s`).

---

## 2. Wave 9: Profile-Driven CPU, CuPy CUDA, and JAX JIT GPU Optimizations (`7bb25189`)

Consolidated in `artifacts/evidence/0.2.20/performance_report_0.2.20.md`/`.json` (`2026-12-09T01:34:47Z`, uncontended host `load_avg = 1.89`, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, `24` CPUs, `NVIDIA RTX A4000 16376 MiB`, `Python 3.14.4`):

- **Uncontended Macro Suite `B01–B09` (`baseline_0.2.19.json` at `dedc1c6d` vs `baseline_0.2.20.json` at `b8c1f026`, `2026-12-08T20:09:52Z`):** `import jnwb` `629.83 -> 8.46 ms` (**`74.47x`**), `fit_exponential_onset_10fits` **`34.70x`**, `jrsa_rsa_200x40_200perm` **`28.46x`**, `events_5000rows_codes12` **`22.70x`**, `aperiodic_fit_256x513_fixed` **`14.86x`**, `vflip2_64x150` **`14.10x`**, `granger_20x1000_200surr` **`12.83x`**, `cross_area_coherence_20k_200surr` **`10.80x`**, `imaginary_coherency_20k` **`6.36x`**, `complex_tfr_32x8000x40_cpu` **`3.14x`**.
- **Uncontended Wave 9 Targeted CPU, CuPy CUDA, and JAX JIT GPU Workloads:**

| Workload | Dimensions / Precision | Before Warm (ms) | Wave 9 Cold / Warm (ms) | Speedup | Parity Contract / Measured |
|---|---|---:|---:|---:|---|
| `nested_cv_linear_svm` | `50 bins x (80 x 32)`, `float64` | `38900.00` | `5100.79 / 5087.74` | **`7.65x`** | Exact vs `GridSearchCV` (`rtol=1e-12`) |
| `vflip2 (random PSD)` | `64 ch x 150 freqs`, `float64` | `1162.00` | `169.01 / 167.72` | **`6.93x`** | Bit-exact oracle / `rtol=1e-12` (`B08 vflip2_64x150`: `244.09 -> 17.32 ms`, **`14.10x`**) |
| `imaginary_coherency (40k)` | `40,000 samples`, `float64/complex128` | `—` | `2.90 / 1.60` | `—` | `rtol=1e-12` vs SciPy (2-FFT) (`B05 20k`: `6.53 -> 1.03 ms`, **`6.36x`**) |
| `partial_coherence (50 surr)` | `20,000 samples, 50 surr`, `float64/complex128` | `318.00` | `115.07 / 115.73` | **`2.75x`** | `rtol=1e-12` vs `linalg.inv` |
| `phase_slope_index (50 surr)` | `16 tr x 1000, 50 surr`, `float64/complex128` | `289.60` | `10.11 / 9.73` | **`29.77x`** | `rtol=1e-12`, exact RNG |
| `jrsa (cka, 500 perm)` | `60 x 16, 500 perm`, `float64` | `194.00` | `22.68 / 16.78` | **`11.56x`** | `rtol=1e-12`, exact RNG |
| `jrsa (rv, 500 perm)` | `60 x 16, 500 perm`, `float64` | `189.00` | `16.99 / 17.20` | **`10.99x`** | `rtol=1e-12`, exact RNG |
| `jrsa (hsic, 500 perm)` | `60 x 16, 500 perm`, `float64` | `237.00` | `15.80 / 15.49` | **`15.30x`** | `rtol=1e-12`, exact RNG |
| `repair_lfp_trials` | `30 tr x 16 ch x 2000`, `float64` | `—` | `49.69 / 48.38` | `—` | `rtol=1e-12` |
| `_onset_counts` | `200 onsets x 100 bins`, `float64` | `—` | `1.92 / 1.76` | `—` | Bit-exact vs `np.histogram` |
| `phase_locking_index` | `600k LFP, 5k spikes`, `float64` | `—` | `2.79 / 2.27` | `—` | `rtol=1e-12` vs `np.interp` |
| `_discrete_mi_from_labels` | `10,000 binary labels`, `int64->float64` | `—` | `0.07 / 0.05` | `—` | `rtol=1e-12` vs `np.add.at` |
| `complex_tfr (CPU c64)` | `8 ch x 4000 x 25 freqs`, `complex64 (f64 FFT)` | `—` | `10.35 / 7.73` | `—` | `rel_err < 1e-5` vs `c128` |
| `complex_tfr (CuPy CUDA)` | `8 ch x 4000 x 25 freqs`, `complex64` | `—` | `149.30 / 2.60` | `—` | `rel_err=3.42e-07` vs CPU |
| `complex_tfr (JAX JIT GPU)` | `8 ch x 4000 x 25 freqs`, `complex64 (f32 highest)` | `—` | `89.48 / 3.05` | `—` | `rel_err=3.73e-07` vs CPU |

- **Precision decision recorded:** `_convolve_cpu` intentionally retains `float64`/`complex128` internal FFTs when `dtype=np.complex64` because `float32` CPU FFT exceeded `test_probe10_complex64_vs_complex128_precision`'s `< 1e-5` bound.
- **Wave 9 Verification:** Critic (`fd36523b`, `a004d510`) caught `_psi_from_spectra` monkeypatch fallback, `refuse_infinite` `pooled_laminar_contrast` hash shift, and stale receipts -> all resolved -> `Wave 9 Final Critic Reviewer` (`5740917a`) **`VERDICT: ACCEPT`**. `harness_gate.py` `22/22 PASS` (`HELD 46, UNHELD 0`); `docs_build.py` strict `PASS`; `ruff C901` `PASS`; `jnwb_suite.sh` at `7bb25189`: **`11,766 passed, 0 failed, 101 skipped, 31 xfailed, 36 subtests passed`** (`290.75 s` idle at `8225d742`, `474.04 s` under load at `7bb25189`).
