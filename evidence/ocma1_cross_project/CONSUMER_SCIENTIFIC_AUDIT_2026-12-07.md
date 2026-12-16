# OCMA-1 Cross-Project Scientific & Engineering Audit (2026-12-07)

**Scope:** Read-only scientific, numerical, and engineering audit of live consumer repositories (`JaxFNE`, `Jomission`, `JNWB`). **Zero consumer edits** were made; all active repository holds and the omission firewall are preserved.

---

## 1. Contribution-Level Evidence Ladder (`L1`–`L4`)

`L1`–`L4` attach strictly to **individual transferred contributions**, never to entire consumer projects (a consumer project's own scientific accomplishment is distinct from causal attribution to OCMA):

| Level | Criterion |
| --- | --- |
| **`L1`** | OCMA adopted by a project (natural work scrolls / formation contracts) |
| **`L2`** | OCMA identifies a material scientific, numerical, or engineering problem/opportunity |
| **`L3`** | Consumer integrates the specific contribution |
| **`L4`** | Independent verification establishes downstream consequences of that specific contribution |

### Current Contribution Attribution (Natural Work Only — No Manufactured Cases)

| Specific Contribution | Project | Current Evidence | Notes & Counter-Evidence |
| --- | --- | --- | --- |
| Stiff-coupling `float32` `I_ax_solved` numerical correction (`3153d973`) | `JaxFNE` (`_temp_adex2comp_phase_a@3153d973`) | **`L4` — CLOSED** | Integrated in `3153d973:jaxfne/emitters_adex2comp.py:463-475`; independently verified (`23,516×` cut at $g_c=10^6\,\mathrm{nS}$ active; `1.072e-5 pA` near-zero control preserved; **investigation closed**). |
| Physical source contract (`axial_source_mode="i_ax_solved"`) | `JaxFNE` (`ddeca0a9` / `3153d973`) | **`L3` — Integrated** | Wired in `jaxfne/_model_simulate.py:2865-2868` (Ruling `D4`), avoiding `I_ax_raw` spike jumps; `dev@f2c53550` merge awaits owner go. |
| `H_CL1_T3` FF/FB dipole-ratio law, `Hub_NoDS` topology & $H_{sd}(\omega)$ qualification | `Jomission` (`dev@1d09d962`) | **`L2` — Analytical Contribution** | Matches `174.98°`/`141.71°` to `0.00°`; proves `DAI_{D->S}` sign-flip (`+0.762 -> -0.200`) under `caminos_stack` (`D->S=0`) (`P0_CONSUMER_COLLABORATION_2026-12-07.md` §1). |
| `TFRAccumulator` (`53e753f4`) subnormal/overflow & `jnwb.mne` `ch_indices` slab audit | `JNWB` (`dev@53e753f4`) | **`L2` — Falsified Defects** | Reproduced `1e-310` subnormal `NaN` (`itc[0]=nan`) & `1e200` `p=diff^2 -> inf` overflow (`mean[0]=inf, M2[0]=nan`) + verified fix (`P0_CONSUMER_COLLABORATION_2026-12-07.md` §2). |
| `k=6 SD` burst duty cycle (`I_burst_duty`, `XFER-01`) | `Jomission` (`f446e335`) | **Verified Null (`0.0` floor)** | Executed in `64` runs (`CL1_T2_NULL_OR_UNREPLICATED`); preserved without retuning. |
| `LANSA Node 0 → CL1-T2` adaptive investigation (`dc16d603`, `fe1d4787`) | `Jomission` | **Completed natural-work case** | `Jomission`'s own scientific accomplishment; does **not** by itself establish `L4` attribution to OCMA. |
| `JNWB 0.2.19` (`devour/_mne.py`, `jaxfne.py`) & `0.2.20` (`53e753f4`) | `JNWB` | **Active consumer adoption / dev** | Natural scroll `scroll-jnwb-fe8ee8abff27-efaa635a29`; `RC2–RC5` hosted-CI escapes preserved as negative counter-evidence; `20-10` & `20-11` landed independently. |
| OCMA comparative superiority | Program-wide | **Unestablished** | Experiment C negative (`0/20` causal repairs, `1.97x` USD); Experiment D (`D96`) held. |

---

## 2. JaxFNE (`_temp_adex2comp_phase_a@3153d973`) — Independent `L4` Numerical Verification

`3153d973:jaxfne/emitters_adex2comp.py:427-475` replaced `I_ax_solved = gc_eff * (Vd_solved - Vs_solved)` (`ddeca0a9`) with the `r_s, r_d` difference formulation avoiding subtraction of nearly equal solved voltages at stiff $g_c$.

**Qualification:** This correction avoids subtracting nearly equal solved voltages $V_d - V_s$ at stiff $g_c$; it is **not** universally cancellation-free when numerator terms themselves nearly cancel near zero axial current (see `nz_asym_cancel_gc20` below).

| Condition (`f64` Reference, pA) | `ddeca0a9` `f32` Abs (Rel) Err | `3153d973` `f32` Abs (Rel) Err | `3153d973` KCL `f32` / `f64` (pA) |
| --- | ---: | ---: | ---: |
| `gc=0.1` active (`-2.3603e-2`) | `3.061e-7` (`1.297e-5`) | `2.919e-8` (`1.237e-6`) | `2.57e-2` / `4.32e-12` |
| `gc=20` active (`-4.6291e+0`) | `1.587e-7` (`3.429e-8`) | `5.563e-6` (`1.202e-6`) | `3.48e-3` / `5.66e-12` |
| `gc=20` refractory (`+2.0069e+2`) | `4.205e-5` (`2.095e-7`) | `1.898e-5` (`9.459e-8`) | `0.00` / `0.00` |
| `gc=20` spike (`-2.1984e+2`) | `2.323e-5` (`1.057e-7`) | `7.291e-6` (`3.317e-8`) | `5.55e-3` / `1.97e-11` |
| `gc=1e3` active (`-1.1842e+2`) | `1.019e-3` (`8.607e-6`) | `1.404e-4` (`1.186e-6`) | `1.24e-2` / `2.79e-11` |
| `gc=1e3` refractory (`+6.7696e+3`) | `3.972e-3` (`5.867e-7`) | `5.538e-4` (`8.180e-8`) | `0.00` / `0.00` |
| **`gc=1e6` active (`-2.3741e+2`)** | **`6.735` (`2.837%`)** | **`2.864e-4` (`1.206e-6`)** (`23,516×` cut) | `5.37e-3` / `3.90e-11` |
| **`gc=1e6` refractory (`+2.0349e+4`)** | **`1.462` (`7.185e-5`)** | **`8.978e-4` (`4.412e-8`)** (`1,628×` cut) | `0.00` / `0.00` |
| Near-zero eq `gc=20` (`-1.0792e-4`) | `4.467e-5` (`41.39%`) | `8.662e-13` (`8.027e-9`) | `4.27e-3` / `1.59e-11` |
| Near-zero eq `gc=1e6` (`-5.5253e-3`) | `5.525e-3` (`100.0%`) | `2.839e-10` (`5.138e-8`) | `1.11e-2` / `4.45e-11` |
| Near-zero $\Delta I=10^{-3}$ `gc=20` (`-6.1127e-4`) | `9.227e-7` (`1.510e-3`) | `1.045e-8` (`1.709e-5`) | `7.89e-3` / `7.05e-12` |
| Near-zero $\Delta I=10^{-1}$ `gc=1e3` (`+9.0634e-3`) | `1.434e-3` (`15.82%`) | `6.620e-7` (`7.304e-5`) | `4.54e-4` / `1.25e-11` |
| **Near-zero $\Delta I=1.0$ `gc=1e6` (`+4.6770e-1`)** | **`7.162` (`1,531%`)** | **`3.289e-7` (`7.031e-7`)** (`2.18e7×` cut) | `2.54e-2` / `1.97e-11` |
| **Near-zero asym cancel `gc=20` (`-6.2103e-4`)** | `1.068e-5` (`1.720%`) | **`1.072e-5` (`1.726%`)** (unimproved) | `3.41e-3` / `2.23e-11` |
| Near-zero asym cancel `gc=1e6` (`-9.8932e+1`) | `3.565` (`3.603%`) | `5.521e-4` (`5.581e-6`) | `4.49e-3` / `2.55e-11` |

---

## 3. Jomission (`dev@1d09d962`, `c4457f0f`) — `H_CL1_T3` Closed-Form FF/FB Benchmark (`L2`)

For the passive 2-compartment admittance matrix $\begin{bmatrix}Y_s+g_c & -g_c \\ -g_c & Y_d+g_c\end{bmatrix}$ with $Y_k(\omega) = g_{k,\mathrm{tot}} + i\omega C_k$, somatic (`FF`) vs dendritic (`FB`) unit current injection obeys exact closed-form ratios:
$$\frac{I_{\mathrm{ax}}^{\mathrm{FB}}(\omega)}{I_{\mathrm{ax}}^{\mathrm{FF}}(\omega)} = -\frac{Y_s(\omega)}{Y_d(\omega)}, \qquad \frac{V_s^{\mathrm{FB}}(\omega)}{V_s^{\mathrm{FF}}(\omega)} = \frac{g_c}{Y_d(\omega) + g_c}.$$
Evaluated at `H_CL1_T3_PROSPECTIVE_DESIGN_2026-12-07.md` §1.1 parameters ($C_s=C_d=100\,\mathrm{pF}$, $g_c=20\,\mathrm{nS}$; `Q00`: $g_s=33.07, g_d=49.01\,\mathrm{nS}$; `Q01`: $g_s=43.95, g_d=7.80\,\mathrm{nS}$):
- **`Q00`:** `15 Hz` $\angle = 174.98^\circ$, $|I_{\mathrm{ax}}^{\mathrm{FB}}/I_{\mathrm{ax}}^{\mathrm{FF}}| = 0.6890$, $|V_s^{\mathrm{FB}}/V_s^{\mathrm{FF}}| = 0.2871$; `80 Hz` $\angle = 169.07^\circ$, $|I_{\mathrm{ax}}^{\mathrm{FB}}/I_{\mathrm{ax}}^{\mathrm{FF}}| = 0.8571$, $|V_s^{\mathrm{FB}}/V_s^{\mathrm{FF}}| = 0.2343$.
- **`Q01`:** `15 Hz` $\angle = 141.71^\circ$, $|I_{\mathrm{ax}}^{\mathrm{FB}}/I_{\mathrm{ax}}^{\mathrm{FF}}| = 3.6742$, $|V_s^{\mathrm{FB}}/V_s^{\mathrm{FF}}| = 0.6813$; `80 Hz` $\angle = 147.66^\circ$, $|I_{\mathrm{ax}}^{\mathrm{FB}}/I_{\mathrm{ax}}^{\mathrm{FF}}| = 1.3126$, $|V_s^{\mathrm{FB}}/V_s^{\mathrm{FF}}| = 0.3482$.

All four phase angles and $|V_s^{\mathrm{FB}}/V_s^{\mathrm{FF}}|$ values match `H_CL1_T3` §1.1 to `0.00°`, providing an exact passive benchmark for `H_CL1_T3` Falsifiers `F1` & `F2` (deviations measure active `-Cov(g, V)`).

---

## 4. JNWB (`dev@53e753f4`, `b6f1abe0`) — `0.2.20` Progress

`JNWB` landed `20-10` (NWB `h5py` readers + continuous epoching) and `20-11` (`TFR` + `TFRAccumulator`) plus `53e753f4` edge-case/vFLIP2 fixes. Remaining `0.2.20` Wave 3 items (`20-12` `frozen_validated.json` R4 parity + Gate 19, `20-13` stats/JRSA/laminar, `20-14` test consolidation) remain open for targeted independent verification when requested.

---

## 5. Cross-Project `L2` Addendum (`2026-12-08`, `JaxFNE@258954ab` / `JNWB@0b32b306`)

1. **`XFER-08` — `JaxFNE <-> JNWB` Two-Compartment NWB Bridge Audit (`L2` Negative / Gap):**
   - `JaxFNE@258954ab` (`jaxfne/jnwb_view.py:51-56`) exports six `AdEx2Comp` fields on `JnwbView`: `V_d`, `I_ax_solved`, `I_ax_raw`, `I_ax_active`, `I_reset`, `q`.
   - `JNWB@0b32b306` (`jnwb/jaxfne.py:30-31`) persists only `_PROXY_FIELDS = ("lfp_proxy", "csd_proxy", "phi_e_proxy")` and `_OPTIONAL_SERIES_FIELDS = ("V_m", "sources")`.
   - **Executed `pynwb` check (`jnwb` virtualenv `python`):** `write_simulation_view_nwb` returned `MutationReport.ok == True` while persisting only `V_m`, `lfp_proxy`, and `sources` (all labeled `RELATIVE_PROXY`) and **silently dropping** all six `AdEx2Comp` fields (`['V_d', 'I_ax_solved', 'I_ax_raw', 'I_ax_active', 'I_reset', 'q']`). Queued in `COORDINATION_LOG_2026-12-07.md` as `XFER-08`.
2. **`XFER-09` — Independent `L2` Verification of `JaxFNE` `anatomy_chen2023.py` vs. Primary `Chen et al. (2023)` Sources:**
   - Verified primary source SHA-256s: `mmc5.xlsx` (`7903754359423734665db961af564b747c103afb6bb75ffd6759a79cd4102fa3`) and `composition_f001.csv` (`33545e31cbeb6355de2a8ce5efe83bb0ce9321c08953583991b91f10658d10d3`).
   - Independently parsed `mmc5.xlsx` sheets `1. Glutamatergic cell types` (`16,732` rows) and `2. GABAergic cell types` (`17,447` rows, excluding sheet-2 non-neuronal rows `MG.*`, `OLG.*`, `OPC.*`, `VLMC.*`) across `143` cortical regions via stdlib `zipfile` + `xml.etree.ElementTree`. Across all `18` areas × `7` neuronal classes (`126` values) in `CHEN2023_AREA_NEURONAL_COMPOSITIONS`, max absolute discrepancy vs. `jaxfne/anatomy_chen2023.py` is **`1.110e-16`** (`max_sum_err = 1.110e-16`).
   - Independently recomputed `S/M/D` `SST/PVALB` ratios from `composition_f001.csv` (`n=1` provisional `monkey_f001`) across all `18` areas: max discrepancy **`0.000e+00`** (exact match, including `M is None` in agranular `F1`, `F2`, `F7`). Truth-gate flags (`constrains_synaptic_weights=False`, `constrains_compartment_targeting=False`, `constrains_dipole_geometry=False`, `laminar_smd_n_animals=1`) verified intact.
3. **`JaxFNE@d8c2046f` `_x_over_expm1` Numerical & Autodiff Audit (`L2` Mixed Positive/Limiting):**
   - Executed in JAX `float32` vs. `float64` `x / expm1(x)` reference across `[-100, 100]`:
   - **Within `|x| < 1e-2` (`0`, `±1e-4`, `±9.9e-3`):** `val err <= 1.045e-7`, `grad err <= 2.263e-8`, `0` `NaN`/`Inf`.
   - **Limiting behaviors outside `1e-2`:** At `x = ±1.01e-2`, `float32` `_save_exp(x) - 1.0` exhibits cancellation (`val err = 6.106e-6` / `8.802e-6`, `grad err = 6.000e-4` / `8.801e-4`, boundary jump `4.530e-6` / `2.921e-6`). For `x > 20` (`25`, `100`), clamping `_save_exp(x)` at `20.0` without clamping `x` yields linear growth `x / (exp(20) - 1)` (`2.061e-7` at `x=100` vs. true `3.720e-42`) with a positive derivative `+2.061e-9` instead of negative exponential decay.
4. **`L4` Downstream Closures (`XFER-08` & `XFER-10`, `JaxFNE@a61e8b0c`, `JNWB@a67aa6df`):**
   - **`XFER-08` (`L4` Closed):** `JaxFNE@a61e8b0c` (`jaxfne/jnwb_view.py`) declares `V_m_unit="mV"`, `V_d_unit="mV"`, `I_ax_*_unit="pA"`, `I_reset_unit="pA"`, `sources_unit="pA"` (axial modes), `q_unit="dimensionless"`; `JNWB@a67aa6df` (`jnwb/jaxfne.py`) persists all 6 channels losslessly, enforces `UndeclaredUnitError`, refuses unknown non-`None` fields (`ValueError`), and verifies NWB read-back (`rtol=1e-12`). Verified by `JNWB` (`16 passed`, `6.54 s`; `22/22` harness gates; `12/12` docs checks), live `JaxFNE -> JNWB` round-trip (`LIVE_ROUNDTRIP_OK`), and independent reviewer `a4ccb9f8` (`ACCEPT`).
   - **`XFER-10` (`L4` Closed):** `JaxFNE@a61e8b0c` (`jaxfne/emitters_hh.py`) qualifies `_x_over_expm1` (`jnp.expm1`, 6th-order Bernoulli Taylor `|x| < 1e-2`, clamped asymptotic `x_pos * exp(-x_pos)` avoiding AD `NaN` at `x=-100`). Verified on GPU (`81 passed`, `72.63 s`), CPU (`60 passed`, `14.89 s`), `float64` (`1 passed`, `1.57 s`), and independent reviewer `8030141e` (`ACCEPT`).

---

## 6. Independent Read-Only Scientific Audits (`2026-12-08`, `Jomission@77e7e97f` & `JaxFNE@3d766453`)

1. **`Jomission@77e7e97f` (`dev`) Closed-Loop Theory, `T4-A/B`, & Atlas Firewall (`L2_VERIFIED`, Read-Only):**
   - **Theorem 4 (Delayed PD Stability):** Independent root-finding of $\omega^4 + (\beta^2 - K_d^2)\omega^2 - K_p^2 = 0$ at $(K_p, K_d, \beta) = (1.5, 1.2, 0.5)$ yields $\tau_{\max} = 0.8047794114098881\text{ s}$ (`nominal_spectral_radius = 0.9830055951010654`), matching `closed_loop_theory_and_qualification.json` to `< 1e-12`.
   - **`T4-A` Exact KKT Cone & `T4-B` 1D Dipole Sweep:** Independent enumeration of all 7 nonempty face subsets of $w \in \mathbb{R}_{\ge 0}^3 \setminus \{0\}$ across all 4 Stage 2B arms × 2 references reproduces `max_r_ab = 0.22825356687884515` (vs. unconstrained signed `0.8936197613597469`) to `< 1e-12`; `T4-B` records `26/66` passing configs.
   - **Theorem 6 (Eligibility-Trace Lag Matching, Precision Note):** `analyze_eligibility_credit_assignment(beta=0.5, tau_loop_s=0.06)` reports grid peak `0.3508519143351914 s` (`eff = 0.717026`, lag survival `4.98%` at `20 ms` vs. `88.69%` at `500 ms`) from a 40-point logspace grid; continuous analytical differentiation of $\exp(-\tau_{\mathrm{loop}}/\tau_e)/(1 + 0.5\tau_e)$ yields $\tau_e^* = 0.37770677301427413\text{ s}$ (`eff = 0.717600`, minor `40`-point grid discretization).
   - **Atlas & Allowlist Firewall (`scripts/export_atlas_data.py`, `manifests/public_pages_allowlist.json`):** `build_bundle` produced `124,229 B` (`n_artifacts = 9`, `n_references = 8`) with zero absolute filesystem path leaks and zero `Omission` empirical leakage (`seed 2026` & `H_CL1_T4` holds preserved).

2. **`JaxFNE@_temp_chen2023_anatomy_20261208@3d766453` Pre-Integration Numerical, AD, & Anatomy Audit (`L2_VERIFIED`, Read-Only):**
   - **`line_source_lfp` (`jaxfne/fields/head.py`):** Across $|L|/r_0 \in \{10^{-8}, 10^{-5}, 10^{-3}, 10^{-2}, 10^{-1}, 0.499, 0.501, 1.0\}$ (including the `0.5 r_0` Gauss-Legendre crossover) in `float64` against 128-point Gauss-Legendre quadrature: `max_val_err = 8.283e-14`, `max_grad_err = 1.090e-12` (AD vs. central FD), on-axis finite.
   - **`emitters_adex2comp` 2×2 Solve (`jaxfne/emitters_adex2comp.py`):** At `g_c = 0.0`, `Im_s + Im_d = -4.263e-14` (KCL exact); at stiff `g_c = 1e6`, `|V_s - V_d| = 0.002526 mV`; at `dt = 1e-4 ms`, `|Im_s + Im_d| = 9.948e-14`.
   - **`anatomy_chen2023` (`09f815ae`):** Root-reachable outside `jaxfne.__all__`; raises `ValueError` on `CONFLICT_7A` (`Opt`, `PF`, `PFG`, `PG`); `CHEN2023_PARTIAL_COVERAGE["V4"] = 0.40677429087371764`; `between_animal_status = "UNKNOWN_OPEN84"`; agranular `F1` `L4 = None`; all three truth-gate flags `False`.
   - **Canonical `XFER-11` Requalification Status:** `jaxfne@dev` remains at `a61e8b0c` (`_temp_chen2023_anatomy_20261208` at `3d766453` not yet integrated onto `jaxfne@dev`); canonical `JaxFNE@dev -> JNWB@cf60486c` `XFER-11` requalification stays `AWAITING_JAXFNE_DEV_INTEGRATION`.


---

## 7. Read-Only `L2` Audits of `JaxFNE@0106e926` (local `dev`) and `JNWB@7bb25189` (Wave 9, `2026-12-08`)

1. **`JaxFNE` Local `dev` (`0106e926`, 12 commits ahead of `origin/dev@a61e8b0c`, Read-Only):**
   - **High-Severity `_x_over_expm1` Regression (`33772212`, `jaxfne/emitters_hh.py:117,122`):** Reverted `exact = x / jnp.expm1(safe_x)` (`|x| < 1e-2`) back to `exact = x / (_save_exp(safe_x) - 1.0)` with `|x| < 2e-2` (and `jnp.minimum(safe_x, 20.0)` inside `exact`) to preserve `gsdr2026` serial-vs-batch float32 parity. In `float32`, subtracting `1.0` near `|x| = 2e-2^+` yields value cancellation/jump $\sim 1.5\text{--}5.9\times 10^{-6}$ (exceeding `1e-6`) and $O(\varepsilon_{32}/x^2)$ reverse-mode AD double cancellation ($\sim 7\times 10^{-5}$ to $3\times 10^{-4}$, $25\text{--}50\times$ worse than `a61e8b0c`), plus a `minimum(20.0, 20.0)` AD tie kink at `x = 20.0`. Stale test points in `tests/test_emitters_hh.py:442-455` (`±1.01e-2`, `±9.9e-3`) all fell inside `|x| < 2e-2`, making the boundary check vacuous.
   - **Portfolio & Cycle-2 Integration (`1a231f5e`, `a9b783e6`):** `replications.json` updated `lane.sha` (`8539adc0 -> 740323fc`) for `mejias2016`, `mazzoni2015`, and `lee2025` only (`24` entries unchanged). `XFER-11` (`JnwbTrials.batch_id`, `metadata`, `source_contract`, `jnwb_series_units`) is present on local `dev@0106e926` (not yet pushed to `origin/dev`). Broad suite (`9,040 passed`) last ran at `33772212`, prior to `a9b783e6`/`0106e926`.

2. **`JNWB@dev@7bb25189` Wave 9 & `ocma@b146f5fa` Transfer Audit (Read-Only):**
   - **Mathematical & Regression Verification:** All 10 modified Wave 9 modules (`_vflip2.py`, `_coupling.py`, `tfr.py`, `_psi.py`, `decoding.py`, `jrsa/_inference.py`, `spiking.py`, `artifact_repair.py`, `_bins.py`, `_information.py`) verified mathematically sound; `vflip2` receipts (`T = 22.8002`, `29/100` recovery, `24/100` null, `does_not`), `XFER-07a`, and `XFER-08`/`XFER-11` (`jnwb/jaxfne.py`) remain intact (`omega` shifted only by `<= 2e-15` ULP). Read-only `pytest` passed **`168 + 14 + 9 + 1 = 192 passed, 0 failed`** (`3` Metal tests skipped on Linux).
   - **Three Provenance & Test-Coverage Findings:** (a) `JNWB_WAVE8_9_RECEIPT_TRANSFER_2026-12-08.md` §2 cites `artifacts/evidence/0.2.20/performance_report_0.2.20.{md,json}`, which does not exist at `jnwb@7bb25189`; (b) `baseline_0.2.20.{md,json}` and `frozen_validated.json:148` stamp `b8c1f026` while reporting Wave 9 timings/AST hashes; (c) `tests/test_wave9_optimizations.py:120-133,207-211` does not assert `rtol=1e-12`/RNG parity against `_psi_from_spectra` or exercise GPU multi-tile `freq_tile < n_freqs` chunking.

---
## 8. Independent Canonical Requalification of `XFER-10` & `XFER-11` (`2026-12-08`, `JaxFNE@dev@0106e926` & `JNWB@dev@7bb25189`)

1. **`XFER-10` (`REGRESSED_AT_CANONICAL_DEV` / `L2_REGRESSION_CAUGHT` on `JaxFNE@dev@0106e926`):**
   - **Live CPU & CUDA GPU `float32` vs. `float64` `x / expm1(x)` & `a61e8b0c` `jnp.expm1` oracle:**
     - **Stale test points (`±9.9e-3`, `±1.01e-2`):** All lie inside `|x| < 2e-2` (`val_err <= 1.045e-7`, `grad_err <= 2.677e-8` on both CPU and GPU), so `tests/test_emitters_hh.py` + `tests/test_gsdr2026_fidelity.py` (`40 passed in 9.05 s`) pass blindly.
     - **Actual `2e-2` crossover (`|x| = 2e-2+`):** On CPU, `x=+0.020001` yields `val_err = 1.892e-6`, `grad_err = 9.214e-5` (`28.6×` worse than `a61e8b0c`'s `3.225e-6`); `x=-0.020001` yields `grad_err = 6.544e-5` (`20.3×` worse); `x=-0.0201` yields `grad_err = 6.801e-5` (`15.2×` worse); boundary jump at `+2e-2` is `2.861e-6` (`> 1e-6`). On CUDA GPU, `x=+0.020001` yields `grad_err = 8.833e-5` (`12.5×` worse); `x=-0.020001` yields `grad_err = 8.715e-5` (`27.0×` worse); `x=-0.0201` yields `grad_err = 6.801e-5` (`104.5×` worse than `a61e8b0c`'s `6.507e-7`); boundary jumps at `2e-2` are `2.742e-6` (`-`) and `2.861e-6` (`+`).
     - **Upper clamp tie at `x = 20.0`:** `jnp.minimum(safe_x, 20.0)` gives `grad_f32 = -1.855e-8` vs. reference `-3.916e-8` (`grad_err = 2.061e-8`, vs. `2.713e-15` in `a61e8b0c`).
2. **`XFER-11` (`VERIFIED_DOWNSTREAM_CONTRIBUTION` (`L4`) on Canonical `JaxFNE@dev@0106e926` <-> `JNWB@dev@7bb25189`):**
   - **Live End-to-End Round-Trip & Refusal Verification:** `AdEx2Comp` `Model.simulate` -> `to_jnwb` / `to_jnwb_trials` -> `write_simulation_view_nwb(verify=True)` passed for single run and 2-trial batch (`batch_id="ocma-xfer11-requal-batch"`, `trials_metadata={"campaign": "requalification", "seed": 7}`, `len(nwb.trials)==2`), persisting all 6 two-compartment channels + `sources` (`I_ax_active`, `I_ax_raw`, `I_ax_solved`, `I_reset`, `V_d`, `V_m`, `sources`) with exact physical units (`mV`, `pA`) at `rtol=1e-12`.
   - **Contract & Refusal Checks:** `source_contract` fallback (`sources_unit` omitted) -> `"pA"` passed; unknown non-`None` `trials_obj` attribute refused (`ValueError`); missing unit refused (`UndeclaredUnitError`); `JNWB` `tests/test_jaxfne_bridge.py` passed **`17 passed in 9.19 s`** against canonical `JaxFNE@0106e926`.
   - **Open Packaging Gap:** `JaxFNE` `pyproject.toml:68` still pins `jnwb>=0.2.9` rather than `>=0.2.19`.

---

## 9. Read-Only `L2` Verification of `Jomission@dev@70ab42e3` (`2026-12-08`)

- **Test Execution (Read-Only):** `pytest tests/test_fixation_boat_theory.py tests/test_lansa_hierarchy_and_t4_bounds.py -q` passed **`6 passed in 10.42s`** (`0` edits to `jomission`, `held_out_seed_2026_touched: false`, `seed_used: 2025`).
- **Fixation `FWER` & Noise Margins (`results/fixation_boat/fwer_and_noise_margins.json`):** Paired sign-flip permutation control (`400` MC draws, `7` contrasts, `n_starts=20`) reduces global-null `FWER` from `0.085` (percentile bootstrap) to **`0.0375 <= 0.05`** (with `MDE_80 = 0.1852` vs. `0.1632`); closed-loop noisy `rms_r_sim` stays `within_r_fix: true` across `sigma_u = 0.1..8.0`.
- **LANSA Multi-Area Hierarchy KKT Cone (`results/anatomy/lansa_hierarchy_and_t4_bounds.json`):** Across `12` macaque areas, **`0/12`** pass `r >= 0.60` under the non-negative KKT cone (`max r_ab = 0.4491`, `median = 0.2234`), extending the single-area `T4-A` (`0.2283`) negative bound across the cortical hierarchy.

---

## 10. Read-Only `L2`/`L4` Verification of `JaxFNE@dev@8e601272` & `Jomission@dev@2dd7d174` (`2026-12-08`)

1. **`JaxFNE@dev@8e601272` (`XFER-10` Restored to `L4` & `jnwb>=0.2.19` Floor):**
   - **Implementation (`jaxfne/emitters_hh.py:115-143`, `tests/test_emitters_hh.py:472-578`):** `_X_OVER_EXPM1_SMALL = 0.25`, `_X_OVER_EXPM1_LARGE = 38.0`, `x_small = jnp.where(small, x, 0.0)` 12th-order Horner Bernoulli Taylor, `x / jnp.expm1(safe_x)`, and `jnp.where(large, x, 38.0)` asymptote.
   - **Red-first -> Green & Multi-Precision/Multi-Device Receipts (`Verified(P | 8e601272, D_all, eps, M)`):**
     - Red-first on `0106e926`: failed at `x = -0.0201` (`1.422e-6 > 1e-6`).
     - Repaired on `8e601272`: CPU `float32` max val/grad rel err `1.450e-6` / `1.415e-6`, `±0.25` jumps `1.089e-7` / `8.237e-8`; GPU `float32` `1.450e-6` / `1.415e-6` (and `max_val_err = 1.045e-7`, `max_grad_err = 5.454e-8` at the `[-100, 20]` audit grid), jumps `1.028e-8` / `2.277e-8`; CPU & GPU `float64` `2.198e-16` / `2.855e-14`, jumps `<= 4.441e-16`; `0` AD `NaN` at `1e30`, `0` tie-kink at `20.0`/`38.0`, curing the `33772212` `20–105×` `float32` AD double-cancellation regression.
     - Suites: CPU `pytest tests/test_emitters_hh.py tests/test_gsdr2026_fidelity.py -q` **`41 passed in 11.29s`**; broader CPU `83 passed` (`test_emitters_hh`, `test_hh_batch`, `test_jnwb_view`, `test_fit_gsdr_batch`), `gsdr2026` lane `15 passed in 47.66 s`, `JNWB` `test_jaxfne_bridge.py` `17 passed in 9.15 s`, `ruff` clean, non-writer `pro` auditor `c1963371` `ACCEPT`. Device boundary preserved: `test_fit_gsdr_batch.py` chaotic `float32` `vmap`-vs.-serial diverges on CUDA GPU (`633 vs 637` spikes TF32; `7372 vs 7100` loss `highest`), matching `scripts/run_test_gate.py` CPU qualification.
   - **Distribution Compatibility (`pyproject.toml:68-71`):** Pinned `jnwb>=0.2.19; python_version >= '3.12'` (actual released PyPI floor providing `write_simulation_view_nwb`), separating released compatibility from unreleased `0.2.20` (`XFER-08`/`11`).
2. **`Jomission@dev@2dd7d174` (Confirmatory FWER, Stochastic Escape & Distributed-Return `T4`):**
   - `pytest tests/test_fixation_confirmatory_qualification.py tests/test_lansa_t4_analytical.py -q`: **`5 passed in 0.16s`** (`0` edits to `jomission`; `test_fixation_boat_theory.py tests/test_lansa_hierarchy_and_t4_bounds.py` also `6 passed in 10.39s`).
   - Verified `held_out_seed_2026_touched: false` in `confirmatory_inference_and_escape.json` and `kirchhoff_residual_pA: 0.0` (`deep_to_return_power_ratio = 1.384..7.560` across `L_ap = 0.2..1.0 mm`) in `lansa_t4_coherence_and_asymmetry.json`.


---

## 11. Read-Only `L2` Verification of `Jomission@dev@412d9a17` (`2026-12-09`)

- **Test Execution (Read-Only):** `pytest tests/test_fixation_learning_and_survival.py tests/test_lansa_heterogeneity_and_coherence.py -q` passed **`5 passed in 0.10s`** (`0` edits to `jomission`).
- **Hold & Theorem 8 Verification:** `held_out_seed_2026_touched: False` verified in `results/fixation_boat/learning_survival_and_inference.json`; independent evaluation of Theorem 8 (`2.0 / ln(1 + 2.0 / 0.06)`) yields `tau_e** = 0.565592 s` (`0.5656 s`), matching `JOMISSION_PLASTICITY_HETEROGENEITY_TRANSFER_2026-12-08.md`.

---

## 12. Independent Read-Only `L2` Audit: `Jomission@01052a8` (LANSA v2 & Fixation Stage 0, 2026-12-09)

- **Scope & Isolation:** Clean temporary shared clone of `HNXJ/jomission@01052a8505f0cceb583e101ddbd1249259ba9b47`; zero consumer files modified; zero `paper/ocma1_integrated/` edits.
- **Sealed Blob & Test Verification:**
  - `results/anatomy/lansa_noise_and_identifiability.json` (`git hash-object`): `731f074ff28965c6a9ed467eabe358a19aea05f3` (exact match).
  - `results/fixation_boat/dev_calibration_r1_r4_and_v1.json` (`git hash-object`): `769d7df00e6acc483fc429cce8e73c49ab944516` (exact match).
  - `pytest -q tests/test_lansa_noise_and_identifiability.py tests/test_fixation_dev_calibration.py` (`jomission_verify_r2` venv): **`2 passed in 0.05s`**.
- **Verified Scientific Quantities:**
  - **LANSA v2 (`OPEN-81`):** `A_LFP_matched` (`21x20`, `rank=20`, `nullspace_dim=0`, `kappa=535.819`), `A_LFP_underdetermined` (`21x40`, `rank=21`, `nullspace_dim=19`, `||I||_2=1.0`, `|1^T I|=4.996e-16`, `||K_LFP I||_2=1.541e-15`), `A_CSD_interior` (`19x20`, `rank=19`, `nullspace_dim=1`, `boundary_linear_null_norm=1.020e-13`, `kappa_19d_range=14.859`), propagated LFP noise crossover `crossover_corr_length_mm = 0.20055 mm`.
  - **Fixation Stage 0 (`seed_used=2025`, `held_out_seed_2026_touched=False`, `jaxfne@8e601272`):** `calibrated_g_d = 2.0`, `R1..R4 all_pass = True` (`R1=0.0 Hz`, `R2=41.6875 Hz`, `R3 diff=46.0 Hz`, `R4 max=55.5833 Hz`), `P1` acquisition `1.0` (`mean_min_r=0.3251`, `42.7886 s/ep`, `1126.90 s` for `20` starts, `6846.18 s` projected `8x20` stage) vs. `N1` zero-action `0.0` (`mean_final_r=5.000`).
- **Verdict:** **`L2_VERIFIED`** (all holds `OPEN-81..85`, `seed 2026`, `H_CL1_T4` preserved).

---

## 13. Independent Read-Only `L2` Audit: `JNWB@8a802dd4` (`0.2.20` Fixpoint & `XFER-13` Status, 2026-12-09)

- **Scope & Isolation:** Clean temporary clone of `HNXJ/jnwb@dev@8a802dd49cbc6a6c5e051f694c888ce4b56217de`; zero consumer files modified.
- **Test & Fixpoint Verification:**
  - `pytest -q tests/test_jaxfne_bridge.py tests/test_jaxfne_ground_truth.py tests/test_vflip2_receipt_currency.py tests/test_computational_contract_gate.py` (`jnwb` venv): **`50 passed in 51.52s`**.
  - Verified `0.2.20` performance & audit receipts at `bc92c1ba` / `43b08705` / `8a802dd4` under `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`: `import jnwb` `629.83 -> 8.271 ms` (`76.15x` warm), `complex_tfr` `174.88 ms`, `compute_multitaper_psd` `30.67 ms`, `xflip` `650.63 ms`, and `neon_audit_r3.md` **`ACCEPT` (`97/100`)** with `3` bounded minor polish notes (`R3-01..03`).
  - **`XFER-13` Status:** `XFER-13` remains `L1_PROPOSED` (not yet formally logged in `jnwb` `artifacts/`; `DANDI:001838` / `000253` already exist in `artifacts/showcases/openscope_glo`).
- **Verdict:** **`L2_VERIFIED`** (`v0.2.20` tag/PyPI release remains owner-held).

---

## 14. Independent Read-Only `L2` Audit: `Jomission@c8df6906` (Fixation Stage 1 & LANSA v2 Final, 2026-12-09)

- **Scope & Isolation:** Clean temporary read-only clone of `HNXJ/jomission@dev@c8df6906` (`1e4cca5 -> c8df690`); zero consumer files modified; zero `paper/ocma1/` or `paper/ocma1_integrated/` edits.
- **Test & Receipt Verification:**
  - `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -B -m pytest tests/test_fixation_stage1_dev_qualification.py -q`: **`1 passed in 0.03s`**.
  - `git hash-object results/fixation_boat/stage1_dev_qualification_2025.json`: `afed01d8fa54d61cca5023d88873634a8ccf2579` (exact match to `manifests/sealed_artifacts.json`); `sha256sum`: `9c08b52bd69992a2b259b09a9115868488346fbda383aa2090e60ba3ce29c81b`.
  - `git hash-object results/anatomy/lansa_noise_and_identifiability.json`: `731f074ff28965c6a9ed467eabe358a19aea05f3` (unchanged from `01052a85`).
- **Verified Scientific Quantities & Preserved Negatives (`stage1_dev_qualification_2025.json`):**
  - **Hold & Provenance:** `seed_used = 2025`, `held_out_seed_2026_touched = False`, `jaxfne_git_sha = 8e6012720073b700a9f697c5c89d126b5f0157a3`, `jaxfne_version = 0.5.13`.
  - **JIT Equivalence:** `jit_equivalence_check.bit_identical = True`, `max_spike_diff = 0`, `total_spikes_jit = 425`.
  - **GPU Wall Time & Negative/Mixed Falsifiers:** `total_stage1_gpu_wall_s = 854.135574425`, `stage1a_undamped_diagnostic.observed_wall_s = 783.0`; `falsifiers`: `F-FIX-LEARN-1_S2_drift = False`, `F-FIX-LEARN-2_S4_positive = True`, `F-FIX-LEARN-3_S5_lag_mismatch = True`, `F-FIX-LEARN-4_S6_S7_null = False`.
- **Verdict:** **`L2_VERIFIED`** (all holds `OPEN-81..85`, `seed 2026`, `H_CL1_T4` preserved).
