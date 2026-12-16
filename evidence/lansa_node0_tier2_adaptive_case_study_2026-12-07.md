# LANSA Node 0 → CL1 Tier 2 Natural Adaptive-Investigation Case Study (2026-12-07)

> **NATURAL ADAPTIVE-INVESTIGATION CASE ONLY — NOT COMPARATIVE VALIDATION.**  
> This record transfers the `N = 1` adaptive scientific progression from `LANSA Node 0` through `CL1 Tier 2` (`jomission@dev@f446e33556caa5b8314a2cb1e107bf089fa1215a`) to `OCMA` as an empirical case of hypothesis adaptation, negative-result preservation, architecture reuse, owner gating, and verification cost. Comparative routing/formation efficiency remains untested. Under `OCMA` laws (`artifacts/agents.md`), LANSA data stay strictly out of `paper/ocma1/` (`local-only` rule), and no frozen `OCMA-0`, `OCMA-1`, `OCMA-2`, or `J24.1` record is altered.

---

## 1. Adaptive Scientific Progression & Preserved Negatives

| Stage | Scope / Runs | Outcome | Key Preserved Negative / Falsifier | `jomission` Receipt |
|---|---:|---|---|---|
| **Route A** | `24` replay cells | `QUALIFIED_DIAGNOSTIC` | Baseline passive `H_psi` gives `Stage2:Ref r_ab = -0.6661` | `results/lansa_nulls/forward_lfp_route_a/evidence_packet_data.json` |
| **Node 0** | `38` replay + `O38S` | `MIXED_OR_UNRESOLVED` | `r_ab = -0.6661`, `r_gm = +0.3768`; burst excision fails to lift `r_ab`; all brackets fail `ref_mode` | `results/lansa_nulls/node0_replay/summary.json` |
| **Node 0b** | `0` new sims | `MECHANISTIC_CONVERGENCE_NO_RECOVERY` | Uniform `L23E` morphology shifts `+0.7223` (`~+0.056 < 0.60`); kernel-norm eq `-0.0028` | `results/lansa_nulls/node0b_source_decomp/summary.json` |
| **Node 0c** | `468` passive configs | `SENSITIVE_NO_ADMISSIBLE_RECOVERY` | `4/468` pass `r_ab >= 0.60` (`pia` max `0.6850`); `0/468` pass joint + `A2` gamma ordering | `results/lansa_nulls/node0c_factorial/summary.json` |
| **CL1 Tier 1** | `20` `8 s` runs | `CL1_TIER1_NONZERO_INTERACTION_NO_RECOVERY` | `0` recovery cells; gamma interaction unreplicated; realized driving force shifts `P_D/P_S` (`-0.2267`/`-0.1651`) | `results/lansa_nulls/cl1_closed_loop_2x2/summary.json` |
| **CL1 Tier 2 Qual** | `Q1–Q8` unit suite | `QUALIFIED_SINGLE_CELL` | `Q1 = 0.0 mV`, `Q4 <= 7.56e-11 pA`, `Q5 cov err <= 5.30e-16`, `Q8 = 0.0 mV` | `results/lansa_nulls/cl1_tier2_qual/qual_summary.json` |
| **CL1 Tier 2 Phase A** | `k=8` + `1 s` NetQual | `PHASE_A_QUALIFIED` | Selected `g_c = 20.0 nS`; isopotential parity `1.85%/3.90%/0.72%`; `VmHWM <= 3.36 GB` | `results/lansa_nulls/cl1_tier2_netqual/netqual_summary.json` |
| **CL1 Tier 2 Phase B** | `64` `8 s` runs | **`CL1_T2_NULL_OR_UNREPLICATED`** | `0` recovery cells (`gt200 r_ab <= -0.0457`); `0/4` primary interactions Holm-replicated; `burst_duty = 0.0` (`6 SD` floor); secondary targeting main effect `r_ab +0.552` | `results/lansa_nulls/cl1_tier2_2comp/summary.json` |
| **Follow-up 1 (Decomp)** | `0` new sims | `SECONDARY_BOUNDED_COUNTERFACTUAL` | `|Delta_path|/|Delta_tot| = 0.933–0.937` (`D0` `r_gm`); `|Z_sd(10 Hz)|` shifts `2.25×–2.27×`; physically inseparable | `results/lansa_nulls/cl1_tier2_decomp/decomp_summary.json` |
| **Follow-up 2 (Parity)** | `0` bio sims | `NO_RERUN_NEEDED` | `0.0` bitwise parity (`20` spikes) between `c572d5b7` and `db690e40` at `ext_delay_steps = 20` | `results/lansa_nulls/cl1_tier2_parity/parity_summary.json` |

---

## 2. Architecture Reuse Across Repositories

1. **Forward-LFP operator reuse (`H_psi`):** The `Hagen 2016` (`merge=1`) Kirchhoff-conserving passive transfer pipeline built in `Node 0` (`max_kirchhoff_err = 4.848e-13 pA` in `Node 0`, `3.360e-13 pA` in `CL1 Tier 1/2`) was reused across `Node 0b`, `Node 0c`, `CL1 Tier 1`, `CL1 Tier 2`, and `Follow-up 1`.
2. **Solver reuse (`jomission` → `jaxfne`):** The cancellation-free `2×2` semi-implicit `AdEx2Comp` solver prototyped in an isolated worktree (`_temp_cl1_adex2comp@c572d5b7`) was promoted to canonical `jaxfne/emitters_adex2comp.py` (`_temp_adex2comp_phase_a@db690e40`) with `5` qualification upgrades (`AdEx2CompParams` constructors, `I_ax_solved`/`I_reset_pA` KCL accounting, `ext_delay_steps=0` fix, `1D/2D` `ext_lambda` + `edge_compartment`, `decay='euler'` guard; `129 passed`), while targeted parity verified `0.0` difference in the `CL1 Tier 2` regime (`NO_RERUN_NEEDED`).

---

## 3. Owner Interventions & Governance Gates

`6` explicit owner rulings/authorizations drove the adaptive transitions without post-hoc retuning:
1. **`Auth N0`** (`4aed7e60`): sealed `Node 0` forward-LFP + `O38S` replay.
2. **`Node 0` acceptance + `Auth N0b`**: pivoted from trajectory replay to source-resolved spectral decomposition.
3. **`Auth N0c`**: authorized `468`-cell passive factorial (`T × K × G × M × R`).
4. **`Auth CL1`**: closed passive forward-model search and authorized `Tier 1` closed-loop `2×2` (`20` `8 s` runs).
5. **`Auth CL1-T2` Option 1** (`53bd88a`): authorized minimal `AdEx2Comp` runtime + Phase A NetQual + Phase B `64`-run `2×2` factorial.
6. **Tier 2 closure acceptance** (`f446e33`): preserved `CL1_T2_NULL_OR_UNREPLICATED`, separated secondary targeting main effects, and authorized bounded zero-sim decomp, JaxFNE parity, and `OCMA` transfer.

---

## 4. Verification Costs & Remaining Limitations

- **Compute & memory:** `64` `8 s` Tier 2 runs (`VmHWM = 3237.14–3439.28 MB` per worker, `k = 8` workers); `1,620.12 MB` analyze `VmHWM`.
- **Gate & review volume:** `52` LANSA pytest (`40 min 33 s`) + `2` Herrera pytest + `355/355` `M3` trace + `157` checklist rows (`mean = 84.96`) + `129` JaxFNE Phase A pytest; dual independent reviews caught real pre-commit defects (e.g., Discovery `Q11` `V_d` transcription `-55.869` vs `-55.807 mV` in Tier 2).
- **Token / API cost:** `unknown` (not metered across `jomission`/`jaxfne` sessions).
- **Remaining limitations & active holds:** No tested configuration recovers `r_ab >= 0.60` + `r_gm >= 0.60` under `gt200` or `unipolar_inf`; `D1` (`±20 pA` on `SOM`) was sub-threshold relative to `T0_dend -> T1_soma`; `Auth C`, `PVE-KIN-2`, `EPH-2`, `D8`, omission firewall, `JaxFNE v0.5.13` release stop, and `G-0` freeze remain unchanged.

---

## 5. Closure & Cross-Project Adoption Addendum (`2026-12-07`)

- **Formal Closure (`jomission@dev@b0d02d31`, `ocma@dev@dc16d603`):** Node 0–Tier 2 is closed with all primary negative outcomes (`CL1_T2_NULL_OR_UNREPLICATED`) and the noncausal Shapley qualification (`physically_separable_causal_claim = false`) preserved verbatim.
- **Principal Case Limitation:** This remains an `N = 1` natural-work case without a comparative counterfactual; it establishes what the collective accomplished, not what an independent agent would have accomplished under comparable resources.
- **Verified Cross-Project Adoption (`XFER-03` & `XFER-02`):** `jomission` directly reused `JaxFNE`'s `mazzoni2015_api.py` (`M3_K3`) and `mejias2016_api.py` (pole–residue & `DAI`) to ground prospective `H_CL1_T3` (`DO_NOT_EXECUTE`), and qualified `JaxFNE` Phase B (`ddeca0a9`) consumer parity (`phase_b_consumer_parity.json`: `0.0` diff vs `c572d5b7`, OCMA stiff-coupling `9.75e-6 pA` at `20 nS`, `gL_exp_nS` prose reconciliation logged).
