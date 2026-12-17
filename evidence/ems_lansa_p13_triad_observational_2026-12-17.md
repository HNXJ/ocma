# Observational Methodological Case: Tri-Orientation EMS Application in `LANSA-P13`

- **Date:** `2026-12-17`
- **Evidence Class:** `L1` single-case observational methodological record (evaluated through productive scientific work per `method/epistemic_mindset_space.md` §4)
- **Source Repository & Commits:** `HNXJ/jaxfne-research` (`dev @ aa6d6be` for `LANSA-P12` closure; `dev @ d481d9c` for `LANSA-P13` analytical triad)
- **Primary Receipt:** `results/lansa_divergence/lansa_p13_ocma_triad_v1.json` (verified by `tests/test_lansa_p13_ocma_triad.py`)

---

## 1. Context and Scope

Following the qualified negative reconstruction result of `LANSA-P12` (two-area `V1 <-> V4` delayed SST-mediated feedback increased interareal theta coherence `0.143 -> 0.434`, but produced `NO_THETA_RESONANCE` and `Delta_(th-ab) = -0.0068` vs. `PROTO +0.1018`), the next analytical step was conditioned on three complementary anchors from the nine-anchor Epistemic Mindset Space (`method/epistemic_mindset_space.md`):
- `(+1, −1)` **Pure Mathematics**
- `(+1, +1)` **Theoretical Physics**
- `(0, +1)` **Empirical Physics**

No new spiking simulations were executed and no protected empirical datasets were transferred.

---

## 2. Observed Artifacts Produced Under Each Orientation

| EMS Anchor | Epistemic Objective Applied | Concrete Artifact / Finding (`jaxfne-research @ d481d9c`) |
|---|---|---|
| `(+1, −1)` Pure Mathematics | Derive exact invariants and necessary conditions from self/cross covariance decompositions | Proved **Theorem P13-M1** ($\Delta_{\theta-\alpha\beta} = \Delta_0 + \Delta_{\mathrm{coh},S} - \Delta_{\mathrm{coh},D}$), verified to `max_abs_closure_err = 1.39e-16` across all 15 `P12` realizations, plus band-uniform invariance (**Corollary P13-M2**) and cross-ratio bound (**Corollary P13-M3**, $\Gamma^\star = 1.163\text{–}1.190$). |
| `(+1, +1)` Theoretical Physics | Isolate physical mechanisms of deep amplification dominance and interareal filter leakage | Linearized 12-population column ablations showed `tau_PV,D: 8 -> 4 ms` had `< 0.2%` effect (`Var(D_E)/Var(S_E): 2.923 -> 2.920`), whereas matching assumed susceptibility (`chi_D = chi_S`) collapsed the ratio to `0.994`; quantified `+8.21 dB` $\theta/\alpha\beta$ selectivity advantage of `100% NMDA (100 ms)` over `A3`'s `50/50 AMPA+NMDA (50 ms)`. |
| `(0, +1)` Empirical Physics | Evaluate theoretical decomposition against existing `P11`/`P12` receipts | Revealed that deep coherence ALREADY contributed favorably (`-Delta_coh,D = +0.0994` in `A0`, `+0.1421` in `A3`), while **superficial alpha/beta covariance bias** (`Delta_coh,S = -0.0783` in `A0`, `-0.1752` in `A3`) was the dominant opposing term — overturning the prior assumption that deep theta excess was the sole bottleneck. |

Subsequent review caught two design-level refinements before execution: separating assumed linearized susceptibility from measured firing rate, and replacing a confounded single composite arm (`B2`) with a minimal 2×2 factorial (`Factor K × Factor R`) separating feedback-filter kinetics from `V1 S_SST` operating-point adjustment.

---

## 3. Methodological Qualifications (Strict Non-Overclaiming)

1. **Observational single-case evidence only:** This record documents one productive scientific episode in which tri-orientation EMS conditioning coincided with a sharp mechanistic reinterpretation and a cleaner factorial design.
2. **No comparative superiority claim:** No controlled baseline (e.g., unconditioned or alternative-orientation workflow on the same problem) was run; therefore, this case does **not** establish comparative superiority of EMS over unconditioned reasoning.
3. **No protected empirical transfer:** Only model-internal receipts (`lansa_p11_superficial_theta_v1.json`, `lansa_p12_interareal_theta_v1.json`, `lansa_p13_ocma_triad_v1.json`) and public analytical derivations are referenced.
