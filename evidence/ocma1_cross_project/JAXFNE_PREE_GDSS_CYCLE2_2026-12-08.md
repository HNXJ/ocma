# JaxFNE Cycle 2: Natural Ontology-Constrained PREE+GDSS Actor–Critic Trajectory (`2026-12-08`)

- **Canonical Source:** `HNXJ/jaxfne@dev@0106e9264d8650dd199de0f54c07256f6c3e7c39` (`broad --no-stamp` at `33772212`; benchmark baseline `36164e0d` vs. Pack 3 `258954ab`; `gh-pages@684d7f7c` generated from `dev@1a231f5e`).
- **Integration Provenance:** Absorbed from `HNXJ/ocma` temporary transfer branch `_temp_jaxfne_pree_gdss_20261208@5df23f0f` and independently requalified at `L2`/`L4` against canonical `HNXJ/jaxfne@dev@0106e926` and `HNXJ/jnwb@dev@7bb25189`.
- **Epistemic Framing:** Treated strictly as an observational, natural ontology-constrained `PREE+GDSS` actor–critic trajectory. Software acceleration is **not** equated with agent productivity, and passing software/API regression suites is **not** equated with new scientific replications.

---

## 1. Quantitative Before/After Computational Benchmarks (Favorable & Unfavorable)

### 1.1 Isolated-Subprocess Pack 3 Benchmark (`36164e0d` vs. `258954ab`, `24/24` Cells `ok`)

| Workload / Device | Cold `36164e0d` | Cold `258954ab` | Cold Ratio | Warm Med `36164e0d` | Warm Med `258954ab` | Warm Speedup | Peak RSS `36164e0d -> 258954ab` | GPU VRAM `36164e0d -> 258954ab` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `cpu:sim_adex_all_edges` | `0.3382 s` | `0.2124 s` | `1.59×` | `0.1503 s` | `0.0189 s` | **`7.94×`** | `712.3 -> 662.9 MB` | — |
| `gpu:sim_adex_all_edges` | `0.4270 s` | `0.3469 s` | `1.23×` | `0.2105 s` | `0.0487 s` | **`4.32×`** | `877.9 -> 840.0 MB` | `32.08 -> 32.08 MB` |
| `cpu:sim_adex_event` | `0.4946 s` | `0.2975 s` | `1.66×` | `0.2184 s` | `0.0158 s` | **`13.83×`** | `740.4 -> 680.4 MB` | — |
| `gpu:sim_adex_event` | `0.7065 s` | `0.5327 s` | `1.33×` | `0.3617 s` | `0.0815 s` | **`4.44×`** | `926.5 -> 857.5 MB` | `32.11 -> 32.08 MB` |
| `cpu:sim_adex2comp_all_edges` | `0.3797 s` | `0.3105 s` | `1.22×` | `0.2089 s` | `0.0221 s` | **`9.43×`** | `757.4 -> 695.4 MB` | — |
| `gpu:sim_adex2comp_all_edges` | `0.5473 s` | `0.4308 s` | `1.27×` | `0.3437 s` | `0.0612 s` | **`5.62×`** | `894.1 -> 851.0 MB` | `45.46 -> 45.46 MB` |
| `cpu:sim_adex2comp_event` | `0.6408 s` | `0.3356 s` | `1.91×` | `0.3051 s` | `0.0226 s` | **`13.50×`** | `786.1 -> 713.0 MB` | — |
| `gpu:sim_adex2comp_event` | `0.8796 s` | `0.6980 s` | `1.26×` | `0.4966 s` | `0.1120 s` | **`4.43×`** | `942.5 -> 864.0 MB` | `45.46 -> 45.46 MB` |
| `cpu:connectivity` (`80,000` pairs) | `1.5662 s` | `1.5767 s` | `0.99×` (flat) | `1.4418 s` | `1.4487 s` | `1.00×` (flat) | `653.8 -> 655.1 MB` | — |
| `cpu:construct_adex` | — | — | — | `0.4770 s` | `0.4380 s` | `1.09×` | — | — |
| `cpu:fields_kernel_lfp` | `0.6875 s` | `0.8289 s` | **`0.83×` (`+20.6%` reg.)** | `8.80 ms` | `5.07 ms` | `1.74×` | `633.2 -> 634.8 MB` | — |
| `gpu:fields_kernel_lfp` | `1.0265 s` | `1.0685 s` | `0.96×` | `3.02 ms` | `4.55 ms` | **`0.66×` (`+50.8%` reg.)** | `877.5 -> 864.0 MB` | **`68.42 -> 33.95 MB` (`2.02×` cut)** |
| `cpu:jnwb` (`500 × 200`) | `2.48 ms` | `1.57 ms` | `1.58×` | `1.80 ms` | `0.85 ms` | **`2.13×`** | `669.9 -> 656.1 MB` | — |

- **Unfavorable Trade-Offs Preserved:**
  - `fields_kernel_lfp` on CUDA GPU achieved a **`2.02×` peak VRAM reduction** (`68.42 -> 33.95 MB`) at the direct cost of a **`1.51×` warm latency regression** (`3.02 -> 4.55 ms`, `0.66×`). On CPU, warm latency improved (`8.80 -> 5.07 ms`, `1.74×`) while cold compilation regressed (`0.6875 -> 0.8289 s`, `0.83×`).
  - `localized_pairs` connectivity construction (`80,000` pairs) remained flat (`1.442 -> 1.449 s` warm).

### 1.2 `GDSS-3` `impact` Gate Pareto Trade-Off (`scripts/run_test_gate.py`)

Evaluated across the last `25` non-state commits (`10` commits with co-changed tests):

| Metric | Baseline Selector | AST Reverse-Import + Structural Selector | Trade-Off |
|---|---:|---:|---|
| Co-changed test recall | `0.377` | **`0.793`** | `+0.416` (`+110%` relative) |
| Commits with missed co-changed tests | `7 / 10` | **`4 / 10`** | `-3` missed commits |
| Mean selected test files | `8.5` | `158.6` | **`18.7×` larger test slice** |
| Total AST selector time (`10` commits) | `36.2 ms` | `27,102.4 ms` (`~2.71 s/call`) | **`749×` slower selector** |

---

## 2. Original Mathematical and Engineering Deficiencies Diagnosed

1. **Automatic Differentiation (`GDSS-1`, 13 AD defects):** Missing or biased reverse-mode gradients in forward/spectral/emitter kernels, including `line_source_lfp` at small `|L|/r0` (replaced by 6-point Gauss–Legendre quadrature for `|L|/r0 < 0.5`, exact `L=0` AD derivative), spectral `z.real**2 + z.imag**2` zero-spectrum gradient, and nested-tracer omission in `_checked_real_array`.
2. **Singularity & Limiting-Case Behavior (`GDSS-2`, 9 defects):** Unstable `dt -> 0` `Im_s`/`Im_d` expressions, weak/stiff `2×2` `AdEx2Comp` decoupling (`hgc < 1e-3 * a11_t` split preserving bit-exact `g_c=0` decoupling & AD), `fit_aperiodic` `<3` finite bins, `ref42_lfp` `lfp_sigma_ms <= 0`, empty `coherence_patches`, and `_exp_euler_gate` `-expm1`.
3. **Hardware Precision & JIT Tracing Failures:**
   - CUDA RTX A4000 `TF32` matmul precision failure in `rs @ qxr0` broke `test_meg_radial_component_equals_primary_current_field` (`b2b8bb02` fix: elementwise `jnp.sum` dot products + `Precision.HIGHEST` complex `einsum`).
   - Closed-over NumPy arrays inside `@jax.jit` in `head.py` raised `TracerBoolConversionError` (fixed via `_host_bool`).
4. **Cross-Gate Numerical Trade-Off (`XFER-10` / `_x_over_expm1`):**
   - `jaxfne@a61e8b0c` (`jnp.expm1` for `|x| >= 1e-2`) passed `tests/test_emitters_hh.py` (`35/35`) yet **broke chaotic network parity** in `gsdr2026::test_batch_matches_serial_losses_and_spikes` (`634 vs 637` spikes, `abs = 3 > 2`).
   - `jaxfne@33772212` widened the 6th-order Bernoulli Taylor branch to `|x| < 2e-2` and reverted `exact` to `x / (_save_exp(safe_x) - 1.0)` (`jnp.minimum(safe_x, 20.0)`), restoring `gsdr2026` (`15/15`, `broad` `11/11` lanes) at the cost of a `float32` value jump (`2.861e-6`) and `20–105×` reverse-mode AD double cancellation at `|x| = 2e-2+` (masked by stale `±1.01e-2` unit tests; caught by independent OCMA `L2` requalification in §6).
5. **Open Packaging Gap:** `pyproject.toml:68` still pins `jnwb>=0.2.9` rather than `>=0.2.19` despite `XFER-08`/`XFER-11` relying on `0.2.19+` APIs.

---

## 3. Two-Layer Actor–Critic Trajectory: Reviewer Findings, Responses, and Corrections

| Layer / Critic | Target | Verdict | Concrete Defects Caught | Author Response & Outcome |
|---|---|---|---|---|
| **Layer 1:** Internal non-writer `pro` critic (`a2facc29`) | `4a0bc569` | **`REJECT`** | (1) `emitters_adex2comp.py:206` passed `parameterization_mode="matched_single_comp_partition"` instead of `"matched_partition"`; (2) `_checked_real_array` missed nested JAX tracers; (3) `scripts/run_test_gate.py` omitted relative `ImportFrom` and left dead `mod_to_rel`; (4) requested `jaxfne/__init__.py` ancestry docstring verification (`09f815ae`) | Items (1)–(3) patched in `a9b783e6` + `state.md` `0106e926` (item 4 verified intact in `09f815ae`); targeted `155 passed, 0 failed`; re-audit **`VERDICT: ACCEPT`** |
| **Layer 2:** Cross-project OCMA `L2` audit (`0106e926`) | `0106e926` | **`REGRESSED` (`XFER-10`) / `L4` (`XFER-11`)** | Caught `33772212` `_x_over_expm1` `float32` value jump (`2.861e-6`), `20–105×` AD cancellation at `|x|=2e-2+`, `x=20.0` `minimum` tie kink (`2.061e-8` grad err), and stale `±1.01e-2` test blindness—which passed both `a2facc29` and `broad` (`9,040` tests) | Logged in `CONSUMER_SCIENTIFIC_AUDIT_2026-12-07.md` §§7–8 and `COORDINATION_LOG_2026-12-07.md`; canonical `XFER-11` upgraded to **`L4`** |

---

## 4. Scientific Replication Outcomes Strictly Separated from Operational Progress

- **`dashboard/data/replications.json` (`dev_sha = 33772212`, `gh-pages@684d7f7c`):**
  - **`16` literature studies (`by_paper` status):** `2` `reproduced conditional` (`brunel2000`, `jansen1995`), `1` `mixed` (`caminos`), `7` `in progress` (`42` pass / `37` fail / `0` pending criteria across the 16 studies), `6` `pending`.
  - **`8` tolerance-qualified core-method suites:** `48` pass / `0` fail / `0` pending.
  - Cycle 2 updated only `lane.sha` (`8539adc0 -> 740323fc`) for `mejias2016`, `mazzoni2015`, and `lee2025`.
- **Replication vs. Regression Boundary:** **Zero (`0`) new scientific replications** were achieved in Cycle 2. Passing `broad --no-stamp` (`9,040 passed, 53 skipped, 0 failed`, `11/11` paper lanes at `33772212`) and `123` dashboard suite tests confirms software/API regression stability only—not scientific replication. Note also that `broad` ran at `33772212`, prior to `a9b783e6`/`0106e926` (`155 passed` targeted post-audit).

---

## 5. Development, Verification, and Human-Intervention Costs

- **Observed Verification Wall-Clock Times:**
  - `broad --no-stamp` (`33772212`): `~37 min` total (`866 s` main + `447 s` caminos + `533 s` potjans2014 + remaining lanes).
  - Live CUDA GPU verification runs: `230 + 320 + 38 + 9 + 9 = 606 s`.
  - Post-audit targeted runs (`a9b783e6`): `184 s` / `552 s`.
  - `impact` AST selector across `10` commits: `27.10 s` (`~2.71 s/call`).
- **Human Interventions:** `1` parallel side-task prompt (`gh-pages` dashboard refresh); `0` avoidable approval requests during autonomous Cycle 2 execution.
- **Per-Cycle Token / USD Cost:** **`UNKNOWN` / `NOT_RECORDED`** (host Antigravity logs in `HOST_TELEMETRY_RECOVERY_2026-12-08.md` record multi-cycle `jaxfne` aggregates with `USD = NOT_RECORDED`).

---

## 6. Independent Canonical Requalification Receipts (`2026-12-08`, `JaxFNE@0106e926` + `JNWB@7bb25189`)

1. **`XFER-10` (`REGRESSED_AT_CANONICAL_DEV` / `L2_REGRESSION_CAUGHT`):**
   - Live CPU & CUDA GPU `float32` evaluation against `float64` reference (`x / expm1(x)`) and `a61e8b0c` `jnp.expm1`:
     - Stale test points (`±9.9e-3`, `±1.01e-2`): all fall inside `|x| < 2e-2` (`val_err <= 1.045e-7`, `grad_err <= 2.677e-8`), so `test_emitters_hh.py` + `test_gsdr2026_fidelity.py` (`40 passed in 9.05 s`) pass blindly.
     - Actual `2e-2` crossover (`|x| = 2e-2+`): CPU `x=+0.020001` `val_err = 1.892e-6`, `grad_err = 9.214e-5` (`28.6×` worse than `a61e8b0c`'s `3.225e-6`); `x=-0.020001` `grad_err = 6.544e-5` (`20.3×` worse). GPU `x=+0.020001` `grad_err = 8.833e-5` (`12.5×` worse); `x=-0.020001` `grad_err = 8.715e-5` (`27.0×` worse); `x=-0.0201` `grad_err = 6.801e-5` (`104.5×` worse than `a61e8b0c`'s `6.507e-7`). Boundary jump at `+2e-2`: `2.861e-6` (`> 1e-6`).
     - Upper clamp tie at `x = 20.0`: `grad_f32 = -1.855e-8` vs. `-3.916e-8` (`grad_err = 2.061e-8` vs. `2.713e-15` in `a61e8b0c`).
2. **`XFER-11` (`VERIFIED_DOWNSTREAM_CONTRIBUTION` (`L4`) on Canonical `jaxfne@0106e926` <-> `jnwb@7bb25189`):**
   - Live `AdEx2Comp` `Model.simulate` -> `to_jnwb` / `to_jnwb_trials` -> `write_simulation_view_nwb(verify=True)` NWB/HDF5 round-trip passed for single run and 2-trial batch (`batch_id="ocma-xfer11-requal-batch"`, `trials_metadata={"campaign": "requalification", "seed": 7}`, `trials_len=2`), persisting all 6 two-compartment channels + `sources` (`I_ax_active`, `I_ax_raw`, `I_ax_solved`, `I_reset`, `V_d`, `V_m`, `sources`) with exact units (`mV`, `pA`) at `rtol=1e-12`.
   - `source_contract` fallback (`sources_unit` omitted) -> `"pA"` verified; unknown non-`None` `trials_obj` attribute refused (`ValueError`); missing unit refused (`UndeclaredUnitError`).
   - `JNWB` `tests/test_jaxfne_bridge.py`: **`17 passed in 9.19 s`** against canonical `jaxfne@0106e926`.

---

## 7. Complete 7-Stage `XFER-10` Scientific GDSS Trajectory & Distribution Compatibility (`JaxFNE@8e601272`)

Under `Verified(P | v, D, epsilon, M)`, `XFER-10` (`jaxfne/emitters_hh.py::_x_over_expm1`) demonstrates why verification is version-, boundary-, and device-conditional rather than permanent:

1. **Original deficiency (`d8c2046f`):** `_save_exp(x) - 1.0` for `|x| >= 1e-2` caused `float32` cancellation (`val err = 6.1e-6–8.8e-6`, `grad err = 6.0e-4–8.8e-4` at `±1.01e-2`), `4.53e-6` boundary jumps, and linear growth `x / (exp(20) - 1)` for `x > 20`.
2. **Initial correction (`a61e8b0c`):** Replaced `_save_exp(safe_x) - 1.0` with `x / jnp.expm1(safe_x)` (`|x| < 1e-2` Taylor) and `x_pos * exp(-x_pos)` (`x > 20`).
3. **Independent verification (`8030141e`):** Passed `tests/test_emitters_hh.py` (`35/35`), GPU (`81 passed`, `72.63 s`), CPU (`60 passed`, `14.89 s`), `f64` (`1 passed`, `1.57 s`), and `ACCEPT`.
4. **Subsequent regression (`33772212` / `0106e926`):** `a61e8b0c` broke chaotic `gsdr2026` batch-vs.-serial spike parity (`634 vs 637` spikes, `abs = 3 > 2`). `33772212` widened Taylor to `|x| < 2e-2` and reverted `exact` to `x / (_save_exp(safe_x) - 1.0)` with `jnp.minimum(safe_x, 20.0)`.
5. **Passing but insufficient tests (`33772212` / `0106e926`):** `40` unit+fidelity tests (`9.05 s`) and `9,040` `broad` tests (`11/11` lanes) passed blindly because `tests/test_emitters_hh.py:442-455` only checked `±9.9e-3` and `±1.01e-2` inside `|x| < 2e-2`.
6. **Independent rediscovery (`0106e926`):** OCMA `L2` IEEE-754 audit caught the `2.861e-6` `+2e-2` boundary jump, `20–105×` `float32` AD double cancellation at `|x|=2e-2+` (`grad_err = 9.214e-5` CPU, `8.833e-5` / `6.801e-5` GPU), and `x=20.0` `jnp.minimum` tie kink (`grad_err = 2.061e-8`).
7. **Verified multi-device/multi-precision repair (`8e601272`):** Set `_X_OVER_EXPM1_SMALL = 0.25`, `_X_OVER_EXPM1_LARGE = 38.0`, `x_small = jnp.where(small, x, 0.0)` 12th-order Horner Bernoulli Taylor (avoiding `1e30**12` `Inf*0` AD `NaN`), `x / jnp.expm1(safe_x)`, and `jnp.where(large, x, 38.0)` asymptote.
   - **Red-first -> green (`tests/test_emitters_hh.py`):** Failed on `0106e926` (`x=-0.0201`, `1.422e-6`); passed on `8e601272` (`36 passed in 9.39 s` CPU, `2 passed` GPU).
   - **Live CPU & CUDA GPU receipts (`float32` & `float64`):** `f32` max val/grad rel err `1.450e-6` / `1.415e-6`, `±0.25` jump `<= 1.089e-7` (CPU) and `<= 2.277e-8` (GPU); `f64` max val/grad rel err `2.198e-16` / `2.855e-14`, `±0.25` jump `<= 4.441e-16` (CPU & GPU).
   - **Chaotic device-scope boundary (`M`):** CPU `83 passed` (`test_emitters_hh`, `test_hh_batch`, `test_jnwb_view`, `test_fit_gsdr_batch`), `gsdr2026` paper lane `15 passed in 47.66 s`, `JNWB` `test_jaxfne_bridge.py` `17 passed in 9.15 s`. On CUDA GPU, `test_fit_gsdr_batch.py` (`float32` chaotic `vmap`-vs.-serial HH) diverges (`633 vs 637` spikes TF32; `7372 vs 7100` loss `highest`), consistent with `scripts/run_test_gate.py:57,616,1182` qualifying `paper-lanes` on CPU (`JAX_PLATFORMS="cpu"`).
   - **Distribution compatibility (`pyproject.toml:68`):** Updated `jnwb` extra floor from `>=0.2.9` to `>=0.2.19` (actual released PyPI floor providing `jnwb.jaxfne.write_simulation_view_nwb`), while explicitly preserving that `XFER-08`/`XFER-11` extensions require `jnwb>=0.2.20` once released. Non-writer `pro` auditor `c1963371`: **`VERDICT: ACCEPT`**.
