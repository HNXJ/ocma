# Jomission Fixation v1 & LANSA v2 Scientific Advancement Transfer (2026-12-08)

**Source:** `HNXJ/jomission@dev` (`14d4d0f`, sealed on `dev`, `main` preserved at `ba541d0`)  
**Holds Preserved:** Zero new spiking simulations; held-out Fixation `seed 2026` untouched; frozen `paper/jomission_lansa/main.pdf` (`sha256 abb150e591655215baf69b32583e7332a62866cc5933d0305bbcc488a841d8f4`) untouched; `H_CL1_T4` execution held.

---

## 1. Fixation Track: Inference Assumptions, Stochastic Escape & Three-Regime Separation
1. **Sign-Flip Assumption Qualification (`jomission/fixation_boat/inference_qualification.py`, `confirmatory_inference_and_escape.json`, `n_mc=2000`, `B=1000`, `m=7`, `n=20`, `seed 2025`):**
   - `sign_flip_holm` controls $\alpha=0.05$ within Clopper–Pearson 95% CIs across all 3 assumption-valid null regimes: `symmetric_gaussian` (`0.0515 [0.0422, 0.0621]`), `symmetric_heavy_tail_t3` (`0.0505 [0.0413, 0.0610]`), and `exchangeable_bounded_occupancy` (`Beta(2,2)` quantized to `1/120`: `0.0460 [0.0372, 0.0561]`).
   - `bootstrap_holm` fails FWER control across all three (`0.1350 [0.1203, 0.1508]`, `0.1420 [0.1270, 0.1581]`, `0.1260 [0.1118, 0.1413]`).
   - **Negative Control (`asymmetric_weak_null_violation`):** When sign-symmetry is violated ($\mathrm{Exp}(1)-1$, mean 0, skewness $+2$), all methods inflate (`sign_flip_holm` `0.1690 [0.1528, 0.1862]`, `paired_t_holm` `0.1960`, `bootstrap_holm` `0.2385`), proving paired symmetry must be verified prior to confirmatory testing.
   - **Granularity Floor:** Phipson–Smyth $+1$ Holm adjustment (`min_p_holm = m / (B + 1) < alpha`) requires strict $B \ge 140$ (`B = 10,000` confirmatory floor `0.0007`).
2. **Stochastic Escape, First-Passage Latency & Theorem 7 (`stochastic_regimes.py`):**
   - Separates **linear stability**, **nonlinear boundedness** ($|v_j| \le u_{\max}/\beta = 12.0$, $|p_j| \le 10.0$), and **behavioral fixation success** across three regimes:
     - **Regime I** ($\tau=0.04\text{ s}, \sigma_u=0.5$): linearly stable, bounded, $P_{\mathrm{esc}}(10\text{ s})=0.0$, $\sigma_r = 0.0440$.
     - **Regime II** ($\tau=0.04\text{ s}, \sigma_u=6.0$): linearly stable ($\rho=0.9830$), $\sigma_r = 0.4914 \le 1.0$, nonlinearly bounded, **yet** behavioral hold fails ($P_{\mathrm{esc}}(10\text{ s})=0.2233$, uncensored mean FPT `5.67 s`; $\sigma_{u,\mathrm{behav}} = 4.0 < \sigma_{u,\mathrm{RMS}} = 12.0$).
     - **Regime III** ($\tau=1.05\text{ s} > \tau_{\max}=0.8048\text{ s}$, $p_0=(5,0)$, $\sigma_u=0.1$): unconstrained linear plant blows up to `349.55`, whereas the nonlinear plant stays bounded ($\max|v|=6.44 \le 12.0$, $\max|p|=5.76 \le 10.0$) while failing behaviorally (`89.79%` time outside).

---

## 2. LANSA Track: Exact Bounds vs. Finite Sweeps, Coherence & Distributed Apical Return
1. **Strict Epistemic Partition (`lansa_hierarchy_and_t4_bounds.py`, `lansa_t4_analytical.py`):**
   - **Exact Mathematical Bounds:**
     - **12-Target Hierarchy KKT Ceiling:** `0/12` empirical targets (`PROTO` + 11 areas) reach $r_{\alpha\beta} \ge 0.60$ under Stage 2B $w \ge 0$ (median `0.2234`, max `0.4491` in `V3`, vs. `0.5145–0.9090` unconstrained signed).
     - **Exact Grid-Free Coherence Envelope:** Setting $\frac{d}{d\xi} r(\xi) = 0$ over $\xi = |\rho_{SD}|\cos\phi \in [-1, 1]$ gives exact $[r_{\min}(\gamma), r_{\max}(\gamma)]$, verified to `< 1e-6` against a 2001-point grid.
     - **Kirchhoff-Exact (`0.0 pA`) $\mathrm{arsinh}$ Distributed-Return Asymmetry:** Extending distributed apical return $L_{\mathrm{ap}}$ from $0.20\text{ mm}$ to $1.00\text{ mm}$ suppresses the superficial return peak relative to the deep sink monotonically (`1.384x -> 7.560x`).
   - **Finite Parameter Sweep (`gamma = 0.20`) & Nuanced Negative/Trade-Off Result:** Moderate distributed return ($L_{\mathrm{ap}} = 0.30\text{ mm}, z_{\mathrm{snk}} = 0.30\text{ mm}$) reaches $r_{\mathrm{incoh}} = 0.5768$ ($r_{\max} = 0.6350$ at $\xi = -1.0$, passing $\ge 0.60$ in `4/11` areas), whereas overly long apical trunks ($L_{\mathrm{ap}} \ge 0.65\text{ mm}$) suppress the return peak at the cost of lowering correlation with $\mathrm{PROTO}_{\alpha\beta}$ (`0.3446`).

---

## 3. Independent Review–Revision Trajectory
- **LANSA Critic (`933171dd...`):** Returned `VERDICT: ACCEPT` on first pass (`8 passed in 0.71s`, `VERIFY_LANSA_V2_M3_PASS`, frozen baseline intact).
- **Fixation Critic (`2419333e...`):** Returned `VERDICT: REVISE` catching 4 real defects:
  1. `main.tex` line 131 cited `0.0433` (from `fwer_and_noise_margins.json`) alongside Fig. 3B (`confirmatory_inference_and_escape.json` `0.0440`) -> updated to `0.0440` + added `r1_rms` token check to `verify_fixation_v1.py`.
  2. Fig. 3C bar label `Lin. max r / 15` mixed nonlinear `max_r` for Regimes I–II with capped linear `349.6` for Regime III -> relabeled `\max r / 15 (NL I--II; Lin III=349.6)`.
  3. `min_B_required_for_holm_alpha_005 = 139` gave `7/(139+1) = 0.05` (not strictly `< 0.05`) -> fixed to `floor(m/alpha) = 140` in code, JSON, and `main.tex`.
  4. Test comment `P_esc(1s)` vs `P_esc(10s)` -> updated to `P_esc(10s)`.
- Re-verification passed (`VERIFY_FIXATION_V1_PASS`, `25 passed in 2.26s`), and Fixation Critic returned `VERDICT: ACCEPT`.
