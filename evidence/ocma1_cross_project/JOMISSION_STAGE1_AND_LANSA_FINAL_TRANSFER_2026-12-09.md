# Jomission -> OCMA Transfer: Fixation Stage 1 Qualification (`seed 2025`) & LANSA v2 Final Package (`OPEN-81`)

**Date:** 2026-12-09 · **Source:** `HNXJ/jomission@dev` (`<S1> = 1e4cca511c090c09150f9ccfcc1c5570feb58289`, `<S2> = c8df690694fd7d667b969d51ff2c658b062b1dd1`) · **Verification:** `57 passed in 23.44s` (`pytest -q`), `PROJECT_CHECK_PASS` (`--offline --no-tests`), `VERIFY_LANSA_V2_M3_PASS`, `VERIFY_FIXATION_V1_PASS` · **Holds Preserved:** `seed 2026` locked, `H_CL1_T4` held (`OPEN-82`), frozen `paper/jomission_lansa/main.pdf` (`abb150e5...`) untouched, `main@ba541d0` untouched.

---

## 1. Sealed Artifact Blobs (`manifests/sealed_artifacts.json`)

| Path | Git Blob SHA-1 | Sealed In |
|---|---|---|
| `results/fixation_boat/stage1_dev_qualification_2025.json` | `afed01d8fa54d61cca5023d88873634a8ccf2579` | `1e4cca5` |

---

## 2. Fixation Calibration & Stage 1 Trajectory (`seed 2025` ONLY, `D-FIX-1..4`)

1. **Historical Saturation Failure -> Stage 0 Correction (`dev_calibration_r1_r4_and_v1.json`):**
   - Historical `dev100` (`g_d = 24.0`) saturated (`R2 E = 250.0 Hz`, `R4 max = 325.0 Hz`, fail).
   - Stage 0 calibrated `g_d* = 2.0` (`JaxFNE 0.5.13`, `8e601272`) passed `R1–R4` (`R1 = 0.0 Hz`, `R2 E = 41.6875 Hz`, `R3 diff = 46.0 Hz`, `R4 max = 55.5833 Hz <= 100 Hz`), verified `V0/V1`, and achieved `P1` `20/20` vs. `N1` `0/20` on `150`-interval rollouts (`42.79 s/episode` eager `stimulus_schedule`, `1126.9 s` total).
2. **JIT Acceleration & Bit-Identity (`scripts/run_fixation_stage1_dev_qualification.py`):**
   - Replaced eager per-interval `stimulus_schedule` with `jax.jit(simulate_lif_edge)` (shifting `t_last` by `-20` per 20-step interval so local `step_index = 0` preserves exact refractory deltas without recompilation).
   - Verified `max_spike_diff == 0` (`425` ref vs. `425` JIT spikes over `5` intervals), cutting `500`-interval (`10.0 s`) evaluation to `~1.55 s/episode` (**~56x speedup**).
3. **Stage 1a Undamped Diagnostic (`k_v = 0.0, eta = 1.80`, `783.0 s` GPU):**
   - `S4_rpe_homeostatic` learned positive gain (`kp_eff = +0.2387 > S5 +0.1204 > S3 +0.0182 > S1 0.0 > S2 -1.6464`), but omitting `-k_v v_t` decoder damping left `S4` at `acq=0.10, sust=0.00, occ=0.004, cap=0.079`, and open-loop `Case 3` probing yielded `acq=0.00`.
4. **Stage 1b Unified Decoder Qualification (`k_v = 1.2, eta = 4.50`, `854.14 s` GPU, `10.0 s` eval, `dev_starts_2025` `n = 20`):**
   - `P1`: `acq=1.00`, `sust=1.00`, `occ=0.306`, `esc|acq=0.00`, `RMST=10.00 s` (`31.26 s` GPU).
   - `N1_zero_action`: `acq=0.00`, `sust=0.00`, `occ=0.000`, `RMST=0.00 s` (`29.01 s` GPU).
   - `S4_rpe_homeostatic`: `kp_eff=+0.6259`, `cap=0.066` (`< 0.15`), `acq=0.50`, `sust=0.40`, `occ=0.111`, `esc|acq=0.20`, `rec|esc=0.00`, `RMST=4.311 s` (`58.49 s` train + `30.55 s` eval).
   - `S3_rpe_centered`: `kp_eff=+1.9617` (overshoot), `acq=0.45`, `sust=0.25`, `occ=0.063`, `esc|acq=0.556`, `rec|esc=0.40`, `RMST=2.698 s` (`57.31 s` train + `30.66 s` eval).
   - `S5_fast_stdp_20ms`: `kp_eff=+0.3481`, `cap=0.008`, `acq=0.15`, `sust=0.10`, `occ=0.026`, `esc|acq=0.333`, `RMST=1.492 s` (`60.18 s` train + `31.17 s` eval).
   - `S1_static`: `kp_eff=0.0000`, `acq=0.00`, `sust=0.00`, `occ=0.000`, `RMST=0.00 s` (`57.36 s` train + `31.13 s` eval).
   - `S2_uncentered_hebbian`: `kp_eff=+0.5038`, `acq=0.05`, `sust=0.00`, `occ=0.003`, `esc|acq=1.00`, `RMST=0.134 s` (`56.76 s` train + `30.88 s` eval).
   - `S6_case1_unsigned`: `kp_eff=0.0000`, `cap=0.006`, `acq=0.10`, `sust=0.10` (`2/20` quadrant-aligned), `occ=0.020`, `esc|acq=0.00`, `RMST=1.000 s` (`59.09 s` train + `47.62 s` eval).
   - `S7_case3_scalar`: `kp_eff=0.0000`, `cap=0.005`, `acq=0.05`, `sust=0.00`, `occ=0.005`, `esc|acq=1.00`, `RMST=0.194 s` (`148.73 s` train + `61.07 s` eval).
   - `Case3_active_probe`: `acq=0.05`, `sust=0.00`, `occ=0.003`, `esc|acq=1.00`, `RMST=0.173 s` (`31.11 s` eval; `p_holm=1.0` vs `S7`).
   - **Holm Inference (`B=10,000`):** `S4` beats `S1, S2, S7` on `occupancy` & `RMST` (`p_holm = 0.0189, 0.0189, 0.0235`), while `S4 vs S3/S5/S6` are `p_holm = 0.1004` (`n=20`), `cap = 0.066 < 0.15`, and `Case3_active_probe = 0.05` — **`seed 2026` remains LOCKED** under `D-FIX-4`.

---

## 3. LANSA v2 Final Package (`OPEN-81`)

- **`paper/jomission_lansa_v2/main.pdf` (13 pp.):** `sha256: 41d535be717f2a4db975c8115b0257b6c31243fa2df3aaf9d9e970fca5c6467a`.
- **`paper/jomission_lansa_v2/supplement.pdf` (3 pp., `scripts/build_lansa_v2_supplement.py`):** `sha256: 8babc06f73afda144a296442430832bbc0b12997f75172f17a64381c380a8c93` (Supplementary Notes S1–S2, Tables S1–S4).
- Emphasizes exact algebraic sub-grid non-identifiability (`dim ker = 19`, `||K_LFP I||_2 = 1.54e-15`) vs. matched full-rank ill-conditioning (`kappa = 535.82` vs. `14.86`), covariance-aware LFP–CSD Data Processing Inequality (`SNR_CSD,w / SNR_LFP,w <= 1.0`, unwhitened crossover `ell_c* = 0.2005 mm`), Table 3 epistemic constraint separation, and all preserved negative results (`0/324`, `0/64`, `Stage 2A/2B`, `0/12` KKT cone, `4/11` 1-DOF sink-only, `n=8` OLS).

---

## 4. Independent Critic Trajectories & Compute Summary

- **Fresh LANSA Final Review Critic (`7345c98b`):** `VERDICT: ACCEPT` (verified `main.{tex,pdf}`, `supplement.{tex,pdf}`, `LANSA_V2_OPEN81_OWNER_REVIEW_PACKAGE_2026-12-09.md`, zero path leaks, zero reference warnings).
- **Fresh Fixation Stage 1 Qualification Critic (`fe0ac83f`):** `VERDICT: ACCEPT` (verified `seed 2026` purity, `max_spike_diff=0`, Stage 1a/1b numbers, honest negative/partial falsifiers, `fig_fixation_v1_stage1_qualification.png`, `main.{tex,pdf}`, `FIXATION_CONFIRMATORY_AUTHORIZATION_PACKAGE_2026-12-08.md`).
- **Observed GPU Compute (RTX A4000, `JaxFNE 0.5.13`):** Stage 0 eager `1,126.9 s` (`42.79 s/ep`) -> Stage 1a JIT `783.0 s` -> Stage 1b JIT `854.14 s` (total `~46.1 min` GPU across Stage 0 + Stage 1a + Stage 1b).
