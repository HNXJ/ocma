# Jomission Natural-Work Transfer: Fixation Autonomous Damping (`seed 2025`, `k_v=0.0`), Isolated `S3` Counterfactuals & LANSA v2 Forensic Adjudication (2026-12-09)

- **Source Repository & Verified SHA:** `HNXJ/jomission@dev` (`a554689070d0f1507bbe0a0568a7c73ba301c5e8`; `<S1>=312a764`, `<S2>=a554689`).
- **Holds Preserved:** Held-out Fixation `seed 2026` strictly locked; frozen `paper/jomission_lansa_v2/{main,supplement}.pdf` (`41d535be...`, `8babc06f...`) and `paper/jomission_lansa/main.pdf` (`abb150e5...`) byte-identical.

---

## 1. Fixation: Isolated `S3` Curl/Anisotropy Decomposition & Overclaim Correction (`seed 2025`, `k_v=1.2`)

- **Methodological Lesson:** Owner critique correctly flagged that `S3_symmetrized_same_kp` simultaneously altered curl ($K_a$), anisotropy, operating points, and saturation — making `"proving"` an overclaim.
- **Isolated Counterfactuals (`results/fixation_boat/stage1_autonomous_damping_study_2025.json`):**
  - `S3_raw`: `sust = 0.25`, `aniso = 0.296`, `curl = 1.081`, circulatory injection `67.5%`, net energy growth $\mathbb{P}(-v^\top K_a x > v^\top B v) = 38.3\%$, `clip = 30.8%`.
  - `S3_cross_axis_zeroed` (zeroes ONLY the 8 cross-axis synapses, keeping `aniso = 0.304`): `curl = 0.000`, `circ_inj = 0.0%`, `net_energy_growth = 0.0%`, **`sust = 1.00`** (`0.85` when gain-matched to `S4`).
  - `S3_anisotropy_removed_only` (equalizes same-axis weights to `aniso = 0.049`, keeping `curl = 1.083`): `circ_inj = 64.6%`, `net_energy_growth = 32.2%`, **`sust = 1.00`**.
  - **Conclusion:** Both factors independently rescue `S3`; `S3_sym` was a conditional rescue, and `S3` fails from the joint interaction of circulatory curl, anisotropy, and high-gain saturation. `paper/jomission_fixation_v1/main.tex` (§5.3) was revised accordingly.

---

## 2. Fixation: Autonomous Restoring–Dissipative Control at `k_v = 0.0` Strictly (`seed 2025`, `1,618.08 s` GPU)

- **Question:** Under what biologically admissible plasticity and circuit constraints can a `4x8` spiking network jointly learn restoring ($K_s \succ 0$) and dissipative ($D \succ 0$) control at $k_v = 0.0$ (`beta = 0.5, k = 0.0`)?
- **Results (`A0..A5`, `120` training episodes/arm, Jacobian trajectories logged):**
  - `A0` (`R_prog`, unconstrained): `kp = +0.174`, `kd = -1.302`, `max_eig = +1.052`, `acq = 0.10`, `sust = 0.00` (**H1 confirmed**: $R_{\mathrm{prog}} = -\dot{r}$ reinforces negative damping).
  - `A2` (`R_prog` + decorr $v_0$): `kp = -0.260`, `kd = +0.174`, `max_eig = +0.572`, `acq = 0.05` (decorrelation alone insufficient).
  - `A1` (`H1` Lyapunov modulator $R_{\mathrm{Lyap}}$): `kp = +0.260`, `kd = +1.476`, `curl = 0.087`, `max_eig = -0.097 < 0`, `acq = 0.00`.
  - `A4` (`H1+H3` axis-segregated push-pull): `kp = +0.174`, `kd = +1.476`, `curl = 0.000`, `max_eig = -0.088 < 0`, `acq = 0.00`.
  - `A5` (`H1+H2+H3` combined): `kp = +0.260`, `kd = +1.764`, `curl = 0.000`, `max_eig = -0.075 < 0`, `acq = 0.00`.
- **Negative Behavioral Finding & Diagnosis:** Row-norm cap engagement is negligible (`0.1%`, `0.0%`, `3.3%`), ruling out weight-cap saturation. Instead, immediate 1-step braking credit under $R_{\mathrm{Lyap}}$ drives $k_d$ rapidly upward into an overdamped regime ($\zeta_{\mathrm{eff}} \approx 1.94\text{--}2.37$), slowing approach and attenuating delayed inertial credit on position inputs (`acq = 0.00` within `10 s`).

---

## 3. LANSA v2 Forensic Adjudication of All 9 OCMA Referee Findings

- **Receipt:** `results/anatomy/lansa_v2_referee_adjudication.json` + `docs/laminar_motif/LANSA_V2_FINDINGS_ADJUDICATION_2026-12-09.md` (`0` spiking sims; `0/9` findings require re-simulation).
  - **Transcription-only (`F1`, `F2`):** `supplement.tex:60` omitted $e\xi^2$ while `lansa_t4_analytical.py:51` uses the exact derivative; Fig. 3 `A–D` prose letters shifted vs rendered PNG.
  - **Subsets & Invariance (`F4`–`F7`):** `432` vs `324` dendritic ANOVA $\eta^2_R = 0.6485 \to 0.6766$; referenced SVD/DPI invariant (`kappa = 887.6/707.3` vs `14.9` CSD, whitened DPI $\le 1.0$); exact continuous root $\ell_c^* = 0.200458\text{ mm}$ (`0.2005 mm` to 4 d.p., $\sqrt{N}$ cancels); $r_0 \in \{0.08, 0.10, 0.12\}\text{ mm}$ preserves $\kappa_{\mathrm{LFP}} \gg \kappa_{\mathrm{CSD}}$ and `C4 = {4, 16, 15}`.
  - **Disclosures (`F3`, `F8`, `F9`):** `40–100 Hz` (proxy/`T3`) vs `50–150 Hz` (`Node 0c`/`T2`); `V3` (`V3d/V3v`) & `PMD` (`F2/F7`) exclusions + `22.3%` $n=8$ OLS power ($r=0.50$); `P-SST-1` baseline (`g_eff,0 = 10 nS, C_d = 100 pF`).

---

## 4. Verification, Fresh Critics & Compute Accounting

- **Fresh Read-Only Critics:**
  - `73da99df` (LANSA v2 forensic adjudication): **`VERDICT: ACCEPT`**
  - `f28350b5` (Fixation isolated `S3` + autonomous `k_v=0.0` study & `Fixation v1`): **`VERDICT: ACCEPT`**
- **Gates (`a554689`):** `74 passed in 22.82s` (22 test files), `VERIFY_FIXATION_V1_PASS`, `VERIFY_LANSA_V2_M3_PASS`, `PROJECT_CHECK_PASS`.
- **Compute:** `1,618.08 s` GPU (`seed 2025`, RTX A4000, `JaxFNE 0.5.13`, `JitLifRunner` `max_spike_diff = 0`) + `1m59s` `--smoke` + `<30 s` CPU LANSA adjudication/builds.
