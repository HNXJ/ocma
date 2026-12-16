# OCMA P0 Cross-Project Scientific Collaboration Memo (2026-12-07)

**Scope:** Demand-driven technical contributions to `Jomission` (`H_CL1_T3`) and `JNWB` (`0.2.20` Wave 3), plus consolidated cross-project contribution chains for `OCMA-1`. **Zero edits** to consumer repositories; `JaxFNE` axial-current investigation (`3153d973`, `L4`) is **CLOSED**.

---

## 1. P0 — `Jomission` `H_CL1_T3` Mathematical Qualification (`1d09d962`, `L2`)

### 1.1 Exact Qualification of the 8-Corner (`A × B × C`) `DAI` Predictions
`Jomission` (`scripts/lansa_cl1_t3_analytical.py`) evaluated `H_CL1_T3` using static scalar dendritic attenuation factors ($\rho_S, \rho_D$) and a direct `D -> S` feedback edge (`W[0,4], W[1,4]`), even though `H_CL1_T3_PROSPECTIVE_DESIGN_2026-12-07.md` §2 notes `caminos_stack` routes `S <-> M <-> D` without direct `D -> S`. Removing the absent direct `D -> S` edge (`Hub_NoDS`) and replacing static scalar $\rho$ with the exact frequency-dependent 2-compartment dendritic low-pass filter $H_{sd}(\omega) = \frac{\rho_0}{1 + i f / f_c}$ (`Q00`: $f_c = 109.83\,\mathrm{Hz}, \rho_0 = 0.2898$; `Q01`: $f_c = 44.24\,\mathrm{Hz}, \rho_0 = 0.7194$) in $(i\omega I - J(\omega))^{-1} B$ yields:

| Corner | Base (`M->S` gm, `D->S` ab) | `Hub_NoDS` (`D->S = 0`) | `H_sd(w)` `Q00` (`NoDS`) | `H_sd(w)` `Q01` (`NoDS`) |
| --- | ---: | ---: | ---: | ---: |
| `A0_B0_C0` | (`+0.740`, `+0.985`) | (`+0.738`, `-0.106`) | (`+0.496`, `-0.746`) | (`+0.496`, `-0.758`) |
| `A0_B0_C1` | (`+0.565`, `+0.930`) | (`+0.555`, `-0.830`) | (`+0.496`, `-0.746`) | (`+0.496`, `-0.758`) |
| `A0_B1_C0` | (`+0.742`, `+0.846`) | (`+0.741`, `-0.864`) | (`+0.504`, `-0.977`) | (`+0.508`, `-0.889`) |
| `A0_B1_C1` | (`+0.567`, `+0.158`) | (`+0.565`, `-0.983`) | (`+0.504`, `-0.977`) | (`+0.508`, `-0.889`) |
| `A1_B0_C0` | (`+0.974`, `+0.986`) | (`+0.973`, **`+0.762`**) | (`+0.962`, `+0.186`) | (`+0.909`, `-0.563`) |
| `A1_B0_C1` | (`+0.973`, `+0.946`) | (`+0.973`, `+0.293`) | (`+0.962`, `+0.186`) | (`+0.909`, `-0.563`) |
| `A1_B1_C0` | (`+0.974`, `+0.859`) | (`+0.974`, **`-0.200`**) | (`+0.963`, `-0.788`) | (`+0.912`, `-0.788`) |
| `A1_B1_C1` | (`+0.973`, `+0.336`) | (`+0.973`, `-0.717`) | (`+0.963`, `-0.788`) | (`+0.912`, `-0.788`) |

### 1.2 Concrete Implications for `H_CL1_T3` Stage 1 & Stage 2 Falsifiers
1. **Stage 1 (`A0_B0_C0 -> A1_B0_C0`, Falsifier `F1`) is robust:** `DAI_{M->S}(50–100 Hz)` increases strongly under all three models (`+0.740 -> +0.974` Base, `+0.738 -> +0.973` `Hub_NoDS`, `+0.496 -> +0.962` `Q00` $H_{sd}(\omega)$, `+0.496 -> +0.909` `Q01` $H_{sd}(\omega)$).
2. **Stage 2 (`B0 -> B1`, Falsifier `F2`) `DAI_{D->S}` sign-flip under `caminos_stack`:** Without direct `D -> S`, `D -> M -> S` traverses two hops, so dendritic `FB` attenuation (`B=1`, `0.30` on `D->M`) drops `D -> M -> S` below `S -> M -> D` (`+0.762 -> -0.200` at `A1_B0_C0 -> A1_B1_C0`). Thus, `H_CL1_T3` Stage 2 MUST evaluate single-hop `DAI_{D->M}(10–30 Hz)` alongside `DAI_{D->S}` and `I_ax_solved` dipole polarity (`141°–175°`), or explicitly add a direct `D -> S` edge if positive `DAI_{D->S}` is tested.

---

## 2. P0 — `JNWB` `0.2.20` Interoperability & Optimization Evaluation (`53e753f4`, `L2`)

### 2.1 Verified `jnwb/tfr_accumulator.py` (`53e753f4`) Numerical Findings
1. **Large-finite `p = diff*diff` overflow bypass (`jnwb/tfr_accumulator.py:541-543`, `389`):** When `z[0,0,0] = 1e200 + 0j` (`n=65535` and `n=65536`), `np.abs(z128)` (`1e200`) is finite, so the `all_fin` check passes, after which `p = diff * diff` overflows to `+inf`, yielding `mean[0] = inf`, `M2[0] = nan`. Checking `np.isfinite(float(p.max()))` after `np.multiply(diff, diff, out=p)` routes extreme magnitudes to the masked fallback.
2. **Subnormal `complex128` `1/diff -> inf -> NaN` (`jnwb/tfr_accumulator.py:436,441,684`):** For `z[0,0,0] = 1e-310 + 0j`, both `n=65535` (`z_i / mag_i`) and `n=65536` (`1.0 / diff` in `_update_flat_uniform`) produce `sum_unit_z[0] = inf + nan*j` and `itc[0] = nan` (`nan_count=1`), because NumPy `complex / float` and `1.0 / diff` overflow on float64 subnormals. Normalizing via real/imag division (`z.real / mag + 1j * (z.imag / mag)`) on subnormal magnitudes (`0 < mag < finfo(float64).tiny`) eliminates the `NaN` (`0` NaNs, `max_diff_vs_1.0` $= 0.0$ verified). *(Note: `b6f1abe0` did not introduce a regression relative to `n=65535`; both paths share the edge case.)*

### 2.2 `jnwb.mne` Interoperability & Wave 3 (`20-12`, `20-13`) Observations
1. **`jnwb.mne` lazy `preload=False` `ch_indices` (`jnwb/mne/_convert.py:118-130`):** `_read_segment_file` currently reads and scales the full channel matrix (`ds[s0:s1, :]` or `ds[:, s0:s1]`) before slicing `block[ch_indices]`. Pushing `ch_indices` into HDF5 slab selection (or bounding contiguous `min(ch_indices):max(ch_indices)+1`) avoids reading unpicked channels on high-density probes.
2. **Wave 3 (`20-12` `cross_area_coherence` `[FROZEN]`):** `jnwb/spectral/_coupling.py:253` is marked `[FROZEN]` under `R4` (Gate 19); any shared-FFT / `dpss` / surrogate optimization requires exact RNG-stream invariance (`DEFAULT_SEED=42`, `surrogate_seed_entropy`) and `rtol=1e-12` parity.

---

## 3. P1 — Consolidated Cross-Project Contribution Chains (for OCMA-1 Publication)

| Chain | Mechanism | Specific Transferred Contributions | `L1`–`L4` | Preserved Negatives / Counter-Evidence / Interventions |
| --- | --- | --- | --- | --- |
| **1** | **Numerical correction** | `JaxFNE` `3153d973` stiff-coupling `I_ax_solved` fix | **`L4`** (**CLOSED**) | `23,516×` cut at $g_c=10^6\,\mathrm{nS}$ active; `nz_asym_cancel_gc20` (`1.072e-5 pA`, `1.726%`) unimproved (negative control preserved). |
| **2** | **Architecture reuse** | `JaxFNE` `AdEx2Comp` `axial_source_mode="i_ax_solved"` (`ddeca0a9`) & `M3_K3`/Mejias reuse in `Jomission` (`1d09d962`) | **`L3`** | `H_psi` (`3.36e-13 pA` KCL) reused across `Node 0`–`CL1-T2`; `0.0` bitwise parity (`db690e40` vs `c572d5b7`); `6` owner rulings in `LANSA`. |
| **3** | **Mathematical transfer** | `Jomission` `H_CL1_T3` passive FF/FB dipole-ratio law (`c250d101...`) & `Hub_NoDS` / $H_{sd}(\omega)$ qualification | **`L2`** | Reveals `DAI_{D->S}` sign-flip (`+0.762 -> -0.200`) under `caminos_stack` without direct `D->S`. |
| **4** | **Software / CI lessons** | `JNWB` `0.2.19` scroll (`RC2–RC5` hosted-CI escapes) + `0.2.20` (`53e753f4`) `TFRAccumulator` / `jnwb.mne` audit | **`L1` / `L2`** | `RC2–RC5` hosted-CI escapes (`dedc1c6d`) demonstrate local-gate sufficiency limits. |
| **5** | **Negative escalation** | `OCMA-3 Exp C` (`60` trials, `$0.7329`, `fb6b8e9e`) & `CL1-T2` (`I_burst_duty=0.0` at `6 SD` floor) | **Verified Null / Negative** | `E_cond_v2` `16/20` (`1.97x` USD) vs `A2_verify` `17/20`; `0/20` causal repairs; comparative OCMA superiority **unestablished**. |
