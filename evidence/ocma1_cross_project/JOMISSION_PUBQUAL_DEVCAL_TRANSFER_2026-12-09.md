# Jomission -> OCMA Transfer: LANSA v2 Publication Qualification (`OPEN-81`) & Fixation Stage 0 Calibration (`seed 2025`, `D-FIX-1..4`)

**Date:** 2026-12-09 · **Source:** `HNXJ/jomission@dev` (`<S1> = a43b30fed485193c67ecf4e8e48d99a5d20ae9e0`, `<S2> = 94deb7e721a1284e04b73a19586bd09e4064d6ee`, `<S3> = 01052a8505f0cceb583e101ddbd1249259ba9b47`) · **Verification:** `56 passed in 21.87s` (`pytest -q`), `PROJECT_CHECK_PASS` (`--offline --no-tests`), `VERIFY_LANSA_V2_M3_PASS`, `VERIFY_FIXATION_V1_PASS` · **Holds Preserved:** `seed 2026` locked, `H_CL1_T4` held (`OPEN-82`), frozen `paper/jomission_lansa/main.pdf` (`abb150e591655215baf69b32583e7332a62866cc5933d0305bbcc488a841d8f4`) untouched, `main@ba541d0` untouched.

---

## 1. Sealed Artifact Blobs (`manifests/sealed_artifacts.json`)

| Path | Git Blob SHA-1 | Sealed In |
|---|---|---|
| `results/anatomy/lansa_noise_and_identifiability.json` | `731f074ff28965c6a9ed467eabe358a19aea05f3` | `a43b30f` |
| `results/fixation_boat/dev_calibration_r1_r4_and_v1.json` | `769d7df00e6acc483fc429cce8e73c49ab944516` | `a43b30f` |

---

## 2. LANSA v2 Publication Qualification (`OPEN-81`)

- **Candidate PDF:** `paper/jomission_lansa_v2/main.pdf` (`sha256: 16e2677d0194e9a26e742485f405512c3fc7e13e65798dd037631b6b5f9489bc`), owner review package at `docs/laminar_motif/LANSA_V2_OPEN81_OWNER_REVIEW_PACKAGE_2026-12-09.md`.
- **Exact Non-Identifiability vs. Numerical Ill-Conditioning (`jomission/anatomy/lansa_noise_and_identifiability.py`):**
  - `A_LFP_matched` (`21 x 20`): full column rank `20`, `nullspace_dim = 0`, `kappa = 535.82` (`ILL_CONDITIONED_FULL_RANK`).
  - `A_LFP_underdetermined` (`21 x 40`, 41 sub-grid sources): `numerical_rank = 21`, `nullspace_dim = 19`, silent unit current `||I||_2 = 1.0`, `|1^T I| = 5.00e-16`, `||K_LFP I||_2 = 1.54e-15` (`EXACT_ALGEBRAIC_NONIDENTIFIABILITY`).
  - `A_CSD_interior` (`19 x 20`): `numerical_rank = 19`, `nullspace_dim = 1` (`boundary_linear_null_norm = 1.02e-13`), `kappa_19d_range = 14.86`.
- **Propagated LFP Noise Covariance (`Sigma_CSD = D_2 Sigma_Phi D_2^T`):**
  - Optimal whitened SNR obeys the Data Processing Inequality everywhere (`SNR_CSD,w / SNR_LFP,w in [0.9316, 0.99996] <= 1.0`).
  - Unwhitened CSD/LFP SNR crosses `1.0` at `ell_c* = 0.2005 mm` (`0.4042x` under white noise `0.0 mm` vs. `1.4037x` at `0.40 mm`, `1.9816x` at `0.80 mm`).
- **Epistemic Constraint Taxonomy (`Table 3`):** Separates independent physical/measured constraints (`Kirchhoff`, `PROTO + 11 areas`, `Chen 2023 mmc5`, `L5/L6 L_ap in [0.20, 0.50] mm`) from non-binding grid filters (`C2`, `C3` satisfied by `C1`) and working assumptions (`|xi| <= 0.40`, `gamma_S/D = 0.20`, `r_0 = 0.10 mm`, `sigma = 0.30 S/m`, `OPEN-80` uniform delay).

---

## 3. Fixation Stage 0 Development Calibration (`seed 2025` ONLY, `D-FIX-1..4`)

- **Engine & Seed Provenance:** Executed on RTX A4000 GPU under `JaxFNE 0.5.13` (`8e6012720073b700a9f697c5c89d126b5f0157a3`) with `seed_used = 2025` and `held_out_seed_2026_touched = false`.
- **Resting/Responsiveness (`R1–R4`) & `V0/V1`:** Historical `g_d = 24.0` reproduces saturation (`R2 E = 250.0 Hz`, `R4 max = 325.0 Hz`, fail). Calibrated `g_d* = 2.0` passes all four gates (`R1 = 0.0 Hz`, `R2 E = 41.6875 Hz`, `R3 diff = 46.0 Hz` across 4 cardinal positions, `R4 max = 55.5833 Hz <= 100 Hz`), with `V0` schematic and `V1` `1 s` spiking raster recorded (`fig_fixation_v1_dev_calibration_v0_v1.png`).
- **Closed-Loop `dev_starts_2025` (`n = 20`, `k = 0.0`, `beta = 0.5`, `150` intervals = `3.0 s`):** `P1` achieves `1.00` (`20/20`) acquisition (`mean_min_r = 0.3251`, `mean_occupancy_tail = 0.2167`) vs. `N1` zero-action `0.00` (`0/20`, `mean_final_r = 5.0000`).
- **Observed GPU Compute Cost:** Steady median `42.7886 s/episode` (`1126.90 s` total for `20` `P1` starts; `19m8s` wall-clock including `R1–R4` + `N1`), projecting `6,846.18 s` (`~1.90 h`) per `8`-arm × `20`-start `150`-interval stage (`+0.48 h` if `P1/N1` are re-run, scaling proportionally for `500`-interval `10.0 s` rollouts).
- **Consolidated Authorization (`OPEN-83`):** `D-FIX-1..4` awaits owner single-signature approval in `FIXATION_CONFIRMATORY_AUTHORIZATION_PACKAGE_2026-12-08.md` while keeping gain (`0.04 s`), trace (`0.5656 s`), and behavioral (`0.80 s`) optima distinct and `F-FIX-PHASE-1..3` as prospective predictions.

---

## 4. Natural-Work Critic & Guard Trajectories (OCMA-1 Process Evidence)

1. **Fresh LANSA Critic (`b04b7a45-f403-4356-b82d-55e0ba6e1402`, `REVISE -> ACCEPT`):**
   - Round 1 (`REVISE`, 6 findings): `Figure 7B -> 7C` panel citation mismatch (`main.tex:161`), stale `:193 -> :209` `OWNER_METADATA_PENDING` line ref in `OPEN-81` package, internal tracker/code strings in prose (`OPEN-84`, `OPEN-85`, `fb_comp=1`, `x_M_S_e_*`, etc.) cleaned while preserving `verify_lansa_v2_m3.py` tokens, missing symbol definitions (`D_2`, `r_0`, `\sigma`, `\mathrm{SNR}_{\mathrm{CSD,w}}`, `\mathrm{DAI}`, etc.) & `\gamma_{S\to D}` -> `\gamma_{S/D}`, unperturbed baseline JS labeling in `tab:prospective`, and missing `main.pdf` SHA-256 in `OPEN-81` package.
   - Round 2: All 6 verified resolved -> `VERDICT: ACCEPT`.
2. **Fresh Fixation Critic (`416a311a-66e8-40c2-aea8-f060cc883c50`, `REVISE -> REVISE -> ACCEPT`):**
   - Round 1 (`REVISE`, 3 findings): `"zero new spiking simulations"` -> `"zero confirmatory spiking simulations"` (clarifying Stage 0 `seed 2025` calibration), `tab:open83` sync for `D-FIX-2`/`D-FIX-4`, and `150`-interval scaling note in `FIXATION_CONFIRMATORY_AUTHORIZATION_PACKAGE_2026-12-08.md`.
   - Round 2 (`REVISE`, 1 regression catch): Round 1 edit introduced `Section~\ref{sec:dev_cal}` without adding `\label{sec:dev_cal}` on `main.tex:169`; added `\label{sec:dev_cal}`, recompiled with 0 reference warnings.
   - Round 3: Verified -> `VERDICT: ACCEPT`.
3. **Deterministic Harness Guard Catch (`test_scientific_verdicts_do_not_fail_pytest`):**
   - Initial `test_fixation_dev_calibration.py` used `assert cal["R1"]["pass"] is True`, which tripped `tests/test_harness_guards.py:212` (guard against asserting `["pass"]` strings/keys directly in pytest). Replaced with numeric/schema invariants (`g_d == 2.0`, `R1 == 0.0`, `1.0 <= R2 <= 100.0`, `R4 <= 100.0`) -> `56 passed in 21.87s`.
