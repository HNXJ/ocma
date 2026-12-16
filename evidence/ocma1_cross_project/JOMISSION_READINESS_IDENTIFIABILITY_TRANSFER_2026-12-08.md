# Jomission -> OCMA Cross-Project Transfer: Fixation Experimental Readiness & LANSA Non-Identifiability (2026-12-08)

**Source:** `HNXJ/jomission@dev` (`0ab9eb1` science commit; `bb254c1` two-commit seal; `0afff67` dashboard sync; `main` untouched at `ba541d0`)  
**Sealed Artifacts (`manifests/sealed_artifacts.json`):**
- `results/fixation_boat/experimental_readiness_and_plasticity_phase.json` — blob `93fa16d797902057c410bed414b9dc0acc6f1d2f` (`sealed_in: 0ab9eb1`)
- `results/anatomy/lansa_identifiability_and_constraints.json` — blob `f142ce35439a8336f1787f16c9087aba4c0a52cd` (`sealed_in: 0ab9eb1`)

**Preserved Holds:** Zero new spiking simulations executed; held-out Fixation `seed 2026` untouched; `H_CL1_T4` execution held; frozen `paper/jomission_lansa/main.pdf` (`abb150e5...`) untouched; `OPEN-81..85` preserved.

---

## 1. Fixation: Experimental Readiness, Engaged Homeostasis & FHB/UUB/GAS

1. **Trace vs. Behavioral Optimum & Gain/Acquisition/Occupancy Separation (`jomission/fixation_boat/experimental_readiness.py`):**
   - Analytical Theorem 8 optimality verified (`J'(u*) = -3.12e-17`, `J''(u*) = -0.1079 < 0`; sensitivities `d(tau_e**)/d(tau_loop) = 2.5881`, `d(tau_e**)/d(T_ITI) = 0.2052`, FD err `< 1.2e-10`).
   - Sweeping `tau_e in [0.01, 3.00] s` (`eta=0.25`, `160` episodes, cross-episode ITI decay `exp(-T_ITI/tau_e)`) separates three outcomes: raw restoring gain peaks at `0.04 s` (`kp_eff=0.6799`, acq `0.15`, occ `0.0293`) because `kp_eff` averages only 4 diagonal differences, whereas behavioral acquisition (`0.95`) and occupancy (`0.2013`) peak at `0.80 s` (`1.41x` rightward of open-loop `tau_e** = 0.5656 s`) before ITI bleed-through collapses acquisition at `2.00–3.00 s` (`0.05 -> 0.00`).
   - `5x6` `(tau_loop, tau_e)` phase diagram + prospective falsifiers `F-FIX-PHASE-1..3` (explicitly noting pure-P `tau_max(kp_eff, 0, beta)` assumes `k_d = 0` whereas cortical `k_d > 0` shifts `tau_max`).
2. **Engaged Homeostasis (`eta=0.80`, `tau_e=0.40 s`):**
   - Escaping the unengaged `S3/S4` regime (`eta=0.15`, `||W||_F = 0.9098 < 1.60`): unconstrained `H0` and unengaged cap `10.0` (`H1`, `0.0%` engagement) blow up row norms to `9.1368` (`||W||_F=13.4897`) and collapse acquisition to `0.05` (`0.0030` occ).
   - Stabilizing cap `0.60` (`H2`, `17.73%` engagement) bounds row norms `<= 0.60` (`final 0.5702`) and lifts acquisition `13x` to `0.65` (`0.1073` occ); over-tight cap `0.15` (`H3`, `49.00%` engagement) suppresses `kp_eff` to `0.0496` and yields `0.00` acquisition.
3. **Theorem 9 (FHB vs. UUB vs. GAS) & Consolidated Single-Signature Authorization Package:**
   - Separates Hurwitz-root `GAS` (`final_r = 2.48e-77` at `200 s`, `max_r = 5.0`), saturated `UUB` (`max_r = 5.71 -> 5.74` across `10..200 s`), and `FHB-only` slow bias drift (`1.28 -> 31.68`) / weak exponential instability (`0.12 -> 749.38`).
   - Single-signature package `FIXATION_CONFIRMATORY_AUTHORIZATION_PACKAGE_2026-12-08.md` (`D-FIX-1..4`, shortest 3-stage path `Stage 0 -> Stage 1 -> Stage 2` on `dev_starts_2025`, STOP rules, null-publication commitment).

---

## 2. LANSA: Kirchhoff–LFP Non-Identifiability & Non-Circular Constraint Funnel

1. **Kirchhoff–LFP Non-Identifiability Theorem (`jomission/anatomy/lansa_identifiability_and_constraints.py`):**
   - On orthonormal Kirchhoff hyperplane `H_0 = {1^T I = 0}` (`20-D`, orthogonality err `6.66e-16`), `kappa(A_LFP) = 535.82` vs. `19-D` interior range `kappa(A_CSD) = 14.86` (`36.06x` condition-number ratio; 15th mode `0.64%` in LFP vs. `13.27%` in CSD).
   - Zero-sum quadrupolar split-sink perturbation (`Delta z = 0.06 mm`, `0.0 pA` residual) changes currents by `109.1%` yet shifts LFP by only `14.41%` vs. `59.16%` in 1D CSD (`4.11x` discrimination gain).
2. **Non-Circular Joint Constraint Funnel & Preserved Negative Results:**
   - `1,512 (C0) -> 24 (C1: LFP >= 0.60) -> 24 (C2: unimodal CSD) -> 24 (C3: L5/L6 morph.) -> 4 (C4: |xi| <= 0.40)`. `C2` and `C3` are honestly reported as non-binding because `C1` already restricts `Delta z <= 0.04 mm < 0.05 mm` contact spacing and `L_ap in [0.30, 0.40] mm`.
   - Separates mathematical attainability (`9/11` at `|xi| <= 1.0`) from physiological plausibility (`6/11` at `|xi| <= 0.40`, `4/11` incoherent), while preserving negative 1-DOF sink-only (`4/11` unchanged) and non-significant 8-area Chen 2023 heterogeneity (`7A` quarantined; `SST/PV` `r=-0.5610, p=0.1480`; none significant at `alpha=0.05`).

---

## 3. Fresh Scientific-Argument Critic Trajectories (`REVISE -> ACCEPT`) & Costs

- **Fresh Fixation Reviewer (`18427f38`): `REVISE -> ACCEPT`**. Caught: (1) `F-FIX-PHASE-1` already falsified by `0.171 -> 0.323 -> 1.020` in the phase grid & pure-P `k_d=0` assumption (HIGH); (2) unexplained `0.04 s` gain vs. `0.80 s` behavioral peak & undisclosed `4x4` proxy assumptions (HIGH); (3) Theorem 9 presented as 4 rollouts without proof + Fig. 5C `GAS` `final_r` mislabeled `max_r` (HIGH); (4) undefined `S8` (MED); (5) `eta=0.80` motivation, `<= 0.60`, `cap_engagement_fraction > 0.15` scaling, and `seed 2026` start set (MED); (6) narrative cohesion & `$k=0.0$` (MED). All 6 resolved → **`VERDICT: ACCEPT`**.
- **Fresh LANSA Reviewer (`3150c412`): `REVISE -> ACCEPT`**. Caught: (1) internal `OPEN-81`/stage-13 text in Discussion (HIGH); (2) `A_CSD in R^{19x20}` 19-D interior-range vs. 1-D nullspace caveat (MED); (3) unexplained non-binding `C2`/`C3` (MED); (4) `C4` filter precision `|xi|<=0.40` (LOW); (5) undefined `W1`/`E0` (LOW); (6) `"proving"` -> `"demonstrating"` (LOW). All 6 resolved → **`VERDICT: ACCEPT`**.
- **Observed Compute Costs:** Zero spiking sims; zero GPU hours; focused tests `4 passed in 0.05 s`; full regression gate `69 passed in 32.63 s` + `PROJECT_CHECK_PASS`. Per-task USD/tokens: `UNKNOWN`.
