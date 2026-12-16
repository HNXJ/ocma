# Jomission -> OCMA Cross-Project Transfer: Fixation Plasticity/Survival & LANSA Attainability/Heterogeneity (2026-12-08)

**Source:** `HNXJ/jomission@dev` (`ef500c8` science commit; `412d9a1` two-commit seal; `main` untouched at `ba541d0`)  
**Sealed Artifacts (`manifests/sealed_artifacts.json`):**
- `results/fixation_boat/learning_survival_and_inference.json` — blob `51c091de3420b37aa1613fe7b1d8cdadae6c83ca` (`sealed_in: ef500c8`)
- `results/anatomy/lansa_heterogeneity_and_coherence.json` — blob `edd0e6d38cd06060c7bc1dc7deb847c487c88444` (`sealed_in: ef500c8`)

**Preserved Holds:** Zero new spiking simulations executed; held-out Fixation `seed 2026` untouched (`ValueError` guards verified); `H_CL1_T4` execution held; frozen `paper/jomission_lansa/main.pdf` (`abb150e5...`) untouched; `OPEN-81..85` preserved.

---

## 1. Fixation: Plasticity Mechanism, Survival/RMST & Design-Based Inference

1. **Design-Based Exchangeability vs. Asymmetric Weak Nulls (`jomission/fixation_boat/confirmatory_inference.py`):**
   - Under design-exchangeable skewed `Beta(0.5, 2.0)` marginals (`n=20, m=7, n_mc=1500`), `sign_flip_holm` achieves `FWER = 0.0453` (95% Clopper–Pearson CI `[0.0354, 0.0571]`; `ci_compatible_with_alpha = true`). Explicitly tagged `ci_compatibility_not_proof: true` — CI inclusion demonstrates compatibility under the tested design, not proof of universal control.
   - **Negative Result (Asymmetric Weak Null):** On non-exchangeable `Exp(1)-1` (`skew=+2`), `studentized_boot_t_holm` reduces FWER inflation relative to `sign_flip_holm`, `paired_t_holm`, and `wilcoxon_holm` (`0.0913` vs. `0.1673–0.2100` at `n=20`; `0.0680` vs. `0.1253–0.3533` at `n=40`), yet **all four methods still exceed 0.05**, motivating design-based exchangeability via paired randomization.
2. **Right-Censored Kaplan–Meier Survival, RMST & 4-Way Boundedness (`jomission/fixation_boat/survival_and_boundedness.py`):**
   - Over `10.0 s` (`n_total=300`), `RMST` drops from `10.00 s` (`S(10)=1.000`, `sigma_u <= 2.0`) to `9.95 +/- 0.03 s` (`S(10)=0.990`, `sigma_u=4.0`), `9.03 s` (`S(10)=0.773`, `sigma_u=6.0`), and `3.33 +/- 0.11 s` (`297/300` escapes, `sigma_u=16.0`), incorporating censored trajectories directly rather than conditioning on escape.
   - 4-way separation proves intrinsic linear stability (`max_r=4.9985`, final `2.44e-9`) and delayed nonlinear limit cycle (`tau=1.05s > tau_max`, `u_max=6.0`, `beta=0.5`, `max_r=5.7363`) remain bounded without the `[-10, 10]^2` box, whereas open-loop bias drift (`a0=0.25, kp=0`) grows to `max_r=11.5050` unboxed and is bounded solely by box clamping (`10.0`).
3. **Three-Factor Plasticity & Theorem 8 (`jomission/fixation_boat/plasticity_learning.py`):**
   - **Theorem 8 (Two-Sided Eligibility Window):** `J_clean(tau_e) = exp(-tau_loop/tau_e) * (1 - exp(-T_ITI/tau_e))` is uniquely maximized at `tau_e** = T_ITI / ln(1 + T_ITI/tau_loop) = 0.5656 s` (`J_clean = 0.8732`, admissible window `[0.1803, 0.7971] s` for `tau_loop=0.06 s, T_ITI=2.0 s`).
   - **Zero-Sim Reduced Rate Suite (`S1–S7`, `seed 2025`):** `S3_rpe_centered` & `S4_rpe_homeostatic` (`tau_e=0.40 s`) learn `kp_eff = +0.2313` (`0.40` acquisition, `0.07875` occupancy, `mean_final_r=1.3736`), with explicit disclosure that the homeostatic row-norm cap (`1.60`) was unengaged (`||W||_F = 0.9098 < 1.60`). **Negative/Null Controls:** `S2_uncentered_hebbian` drifts (`kp_eff = -0.0724`, `mean_final_r = 10.5918`; `F-FIX-LEARN-1`); `S5_fast_stdp_20ms` degrades (`kp_eff = +0.0938`, `0.10` acquisition; `F-FIX-LEARN-3`); `S6_case1_unsigned` & `S7_case3_scalar` yield `kp_eff = 0.0000` (`F-FIX-LEARN-4`).

---

## 2. LANSA: Coherence Attainability, Cross-Area Heterogeneity & Kirchhoff Non-Uniqueness

1. **Physiological Coherence Attainability (`gamma_S/D = 0.20`, 11 areas):**
   - Under working anti-phase bound `|xi|_req <= 0.40, xi < 0`: `4 INCOHERENT_PASS` (`MST, MT, TEO, V1`), `2 PHYS_COHERENCE_PASS` (`PFC: 0.2367`, `8A: 0.3455`; `PROTO: 0.2684`), `3 EXTREME_COHERENCE_ONLY` (`PMD: 0.7103`, `LIP: 0.7269`, `V4: 0.9546`), and `2 UNATTAINABLE` (`7A: r_max=0.5822`, `V3: r_max=0.1821`).
2. **8-Area Heterogeneity & 1-DOF Sink-Adaptation Negative Result (`7A` quarantined per `OPEN-84`):**
   - Chen et al. (2023) `SST/PV` ratio shows `r = -0.5610` (`R^2 = 0.3147, p = 0.1480`; Spearman `rho = -0.6429, p = 0.0856`), vs. `E` fraction (`r = 0.1949, p = 0.6438`) and peak-depth mismatch (`r = -0.3438, p = 0.4044`) — none reaching statistical significance at `alpha = 0.05` (`n=8`).
   - **Negative Result:** 1-DOF area-adapted infragranular sink depth leaves `n_passing_060_area_adapted = 4/11` unchanged (`7A: 0.5969`, `PFC: 0.5830`, `V4: 0.5597`, `V3: 0.5180`). `F-T4-1` updated accordingly to test the joint 3-compartment + morphology + coherence/`gamma_S/D` hypothesis in Paper 2.
3. **Kirchhoff Non-Uniqueness:**
   - Monopolar deep sink (`+0.30 mm`) vs. split deep sink (`0.24, 0.36 mm`) both satisfy Kirchhoff (`0.0 pA` residual) and match LFP potential (`r=0.9873`) & LFP power (`r=0.9044`), while diverging in 1D CSD second difference (`r=0.6423`, gap `0.2621`).

---

## 3. Independent Review–Revision Trajectories & Costs

- **Fixation Critic (`c806bacc`): `REVISE -> ACCEPT`**. Caught: (1) missing `exp(-tau_loop/tau_e)` factor on the second term of Theorem 8 in `main.tex` (HIGH); (2) undisclosed unengaged homeostatic cap (`1.60` vs. `0.9098`) making `S3` and `S4` bit-identical (HIGH); (3) `ci_compatible_with_alpha` checking only `ci_lo <= alpha` instead of `ci_lo <= alpha <= ci_hi` (MED); (4) `sigma_u = 0.5` hidden under `2.0` in Fig. 4A (LOW). All 4 fixed and re-verified (`VERIFY_FIXATION_V1_PASS`, `VERDICT: ACCEPT`).
- **LANSA Critic (`cd6a8af9`): `REVISE -> ACCEPT`**. Caught: (1) `F-T4-1` claiming 1-DOF sink adaptation raises recovery from `4/11 -> >= 8/11` despite the `4/11` null in the same JSON (HIGH); (2) blank off-scale `V3` row in Fig. 6A (MED); (3) missing `mm` units in Fig. 6B and A-vs-B linestyle labels in Fig. 6C (MED); (4) unqualified `|xi| <= 0.40` threshold and omitted explicit non-significance note (`alpha=0.05, n=8`) (LOW). All 4 fixed and re-verified (`VERIFY_LANSA_V2_M3_PASS`, `VERDICT: ACCEPT`).
- **Observed Compute Costs:** Zero spiking simulations; zero GPU hours; focused unit suite `5 passed in 0.06 s`; post-seal regression gate `65 passed in 23.20 s` + `PROJECT_CHECK_PASS`. Per-task USD/token cost: `UNKNOWN`.
