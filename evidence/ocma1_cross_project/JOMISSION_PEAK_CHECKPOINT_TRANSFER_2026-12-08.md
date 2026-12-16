# Jomission Peak Checkpoint Transfer: LANSA v2 & Fixation Boat v1 (2026-12-08)

**Source:** `HNXJ/jomission@dev` (`756425db` -> peak checkpoint)  
**Downstream Targets:** `HNXJ/jaxfne@dev` (`jaxfne/anatomy_chen2023.py`, `jaxfne/__init__.py`) and `HNXJ/ocma@dev` (`OCMA-1`)  
**Holds Preserved:** Zero new spiking simulations; frozen `paper/jomission_lansa/main.pdf` (`sha256 abb150e591655215baf69b32583e7332a62866cc5933d0305bbcc488a841d8f4`) untouched; held-out Fixation `seed 2026` untouched; `JaxFNE` generic defaults untouched.

---

## 1. LANSA Track: `T4-A/T4-B` Scope Audit, Tensor Uncertainty, and Morphological/Ephys Constraints

1. **Epistemic Separation (`jomission/anatomy/prospective_analysis.py`):**
   - **Mathematical Bound (`T4-A_fixed_profile_cone`):** Exact KKT global supremum of Pearson $r(Pw, y)$ over $w \in \mathbb{R}_{\ge 0}^3 \setminus \{0\}$ yields $\max r_{\alpha\beta} = 0.2283 < 0.60$ (vs.\ $0.8936$ for unconstrained signed linear combinations). Explicitly scoped to fixed Stage~2B profiles only; does not bound nonlinear network refitting.
   - **Finite Parameter Search (`T4-B_1d_dipole_grid` — not a theorem):** 66-point 1D point-dipole incoherent sweep finds `26` passing configs ($z_{\mathrm{snk}} \ge +0.20\text{ mm}$, $\gamma_{S\to D} \le 0.25$) alongside `11` exact analytical $\gamma_{\max}$ roots; coherent cross-terms shift $r_{\alpha\beta}$ across phase $\phi$ ($0.6031$ at $\phi = \pi/2$ vs.\ $0.4905$ at $\phi = \pi$).
   - **Biological Hypothesis (`H_CL1_T4`, Paper 2):** Synthesized independent macaque pyramidal morphometry (`Amatrudo2012` `10.1523/JNEUROSCI.2581-12.2012`; `Gilman2017` `10.1093/cercor/bhw062`), LFP spatial-reach dipole theory (`Pettersen2008` `10.1529/biophysj.107.111179`; `Linden2011` `10.1016/j.neuron.2011.11.006`), and macaque laminar CSD evidence (`Bollimunta2008` `10.1523/JNEUROSCI.2699-08.2008`; `Kajikawa2011` `10.1016/j.neuron.2011.09.029`).
2. **Tensor Uncertainty & Missingness (`quantify_tensor_uncertainty_and_missingness`):**
   - `18` canonical areas, `4` `CONFLICT_7A_QUARANTINED` (`Opt`, `PF`, `PFG`, `PG`), `3/18` agranular (`F1/F2/F7`, `L4 = None`), `V4` coverage `0.4068`, `257/264` spatially assigned types, `between_animal_status = "UNKNOWN_OPEN84"`.
   - Across `105` present 6-layer cells: Clopper–Pearson 95% counting CI median half-width `0.0665` (`max 0.5016`).
   - Empirical `n=1` (`monkey_f001`) vs.\ `n=3` (`mmc5.xlsx`) area-level `SST/PV` across all 18 canonical areas: $r = 0.9519$, $\mathrm{MAE} = 0.0381$, $\mathrm{RMSE} = 0.0512$. Under $\pm 20\%$ V1 inhibitory perturbations, `JaxFNE` JS divergence remains $> 0.1127$~bits (canonical) and $> 0.3566$~bits (Suite-2 V1).
3. **Manuscript (`paper/jomission_lansa_v2/main.pdf`):** Upgraded with Figure 1 (`fig_v2_architecture_and_field_equations.png`), numbered AdEx2Comp & conservation-closed forward-LFP equations, tensor uncertainty/missingness, and the `T4-A/T4-B` scope audit (`VERIFY_LANSA_V2_M3_PASS`).

---

## 2. Fixation Track: Closed-Loop Theory, Statistical Qualification, and 4-Decision `OPEN-83`

1. **Closed-Loop Theory (`jomission/fixation_boat/theory.py`, `results/fixation_boat/closed_loop_theory_and_qualification.json`):**
   - **Delayed Stability & Bias Drift (Theorem 4):** Exact critical loop delay $\tau_{\max} = 0.8048\text{ s}$ at $(K_p, K_d, \beta) = (1.5, 1.2, 0.5)$ with discrete trapezoidal spectral radius $\rho = 0.9830 < 1$ (rollout verified: stable at 30 steps $r_{\max} = 5.00$, unstable at 51 steps $r_{\max} = 14.13$); baseline bias $a_0 = 0.25$ gives $\|p_\infty\| = 0.167$ under PD vs.\ unbounded velocity drift $0.500$ at $K_p=0, k=0$.
   - **Controllability & Case 3 Symmetry Breaking (Theorem 5):** Full Kalman controllability ($\mathrm{rank} = 4$ at $k=0$); minimal finite-memory `ActiveProbeCase3Controller` raises Case 3 acquisition on `dev_starts_2025` ($n=20$) from `0%` (memoryless) to `100%` (mean final $r = 1.035$).
   - **Eligibility-Trace Lag Matching (Theorem 6):** Closed-form lag survival $\exp(-\tau_{\mathrm{loop}}/\tau_e)$ peaks credit efficiency at $\tau_e^* = 0.351\text{ s}$ ($\tau_{\mathrm{loop}} = 0.06\text{ s}$: `88.69%` survival at `500 ms` vs.\ `4.98%` at `20 ms`).
   - **Statistical Qualification (`seed 2025` only):** `evaluate_paired_bootstrap_holm` ($n=20, m=7$ Holm, $\sigma_d = 0.20$) achieves $\mathrm{MDE}_{80} = 0.166$ ($96.3\%$ power at $\Delta = 0.20$), while flagging mild anti-conservatism of small-$n$ percentile bootstrap ($\mathrm{FWER} = 0.090$ under global null).
2. **Minimal `OPEN-83` Consolidation:** Reduced to 4 irreducible owner decisions (`D-FIX-1` Unified 2-stage scope, `D-FIX-2` Retire saturated `dev100` & pin `JaxFNE >= 0.5.13` + opponent mean decoder, `D-FIX-3` Freeze `K=0.0` & `active_duration_s=1.0 s`, `D-FIX-4` Two-gate `dev_starts_2025` -> single-shot `seed 2026` lock).
3. **Manuscript (`paper/jomission_fixation_v1/main.pdf`):** Upgraded to 5-page pre-execution theory & protocol candidate with canonical BibTeX DOIs (`FremauxGerstner2016` `10.3389/fncir.2015.00085`, `Brigande2026`, `Chen2023`, `Brette2005`, `Jomission`, `JaxFNE`), Figure 2 (`fig_fixation_v1_closed_loop_theory.png`), and `VERIFY_FIXATION_V1_PASS`.

---

## 3. Verified `JaxFNE` Adoption

- `jaxfne/anatomy_chen2023.py` is root-reachable as `jaxfne.anatomy_chen2023` (outside `jaxfne.__all__`), enforces `CONFLICT_7A` quarantine (`ValueError` on `Opt/PF/PFG/PG`), exposes `CHEN2023_PARTIAL_COVERAGE` (`V4: 0.4068`) and `CHEN2023_UNCERTAINTY_METADATA` (`UNKNOWN_OPEN84`), and preserves all generic defaults (`builders.py`, `_construct_population.py`, `artifacts/state.md` untouched).
- **Provenance note (`2026-12-08`):** Commit `09f815ae` currently resides on `jaxfne@_temp_chen2023_anatomy_20261208` (`3d766453`, merged with `origin/dev@a61e8b0c`), not yet promoted to `jaxfne@dev` (`a61e8b0c`).
