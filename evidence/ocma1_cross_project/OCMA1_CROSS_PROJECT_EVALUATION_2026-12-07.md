# OCMA-1 — Cross-Project Adoption, Evaluation & Publication Design (2026-12-07)

**Authoritative Baseline:** `HNXJ/ocma@dev@7041be62`, `Jarness (private, dev@e697098a / main@fe12d3eb)`, `Jynx (private, dev@f333323e / main@50bfe7e5)`, `HNXJ/jaxfne@dev@1e0b092f` (`main@688268b6`), `HNXJ/jnwb@dev@dedc1c6d` (`main@40612106`), `HNXJ/jaxfne-research@dev@73feba25` (`main@6aab7f4e`).  
**Scope & Boundaries:** Depersonalized public evaluation (zero host paths, zero private `omission` held outcomes). Preserves all frozen OCMA-0 / OCMA-1 (`paper/ocma1/` at `e76664b`) / OCMA-2 (`build_b5_seal.py`) / J24.1 records and active consumer holds (`jaxfne` release-cycle stop; `jnwb` `0.2.20` hold; `jomission` `PVE-KIN-2`, `Auth C`, `EPH-2`, `D8`, omission firewall).

---

## 1. Grounding & Verified Cross-Project Adoption Audit (Deliverable 1)

### 1.1 Portfolio State & Actual OCMA Adoption vs Non-Adoption

| Repo | `dev` / `main` SHA | Actually Adopted from OCMA | Explicitly NOT Adopted / Missing |
| --- | --- | --- | --- |
| **`jarness`** | `e697098a` / `fe12d3eb` | References `ocma/formations/WORK_SCROLL.md` (`rules/reference/adaptive-harness.md`); `H = B + A_l + A_s <= 1` alignment. | Does not depend on OCMA `cases/` or `W8` scoring. |
| **`jynx`** | `f333323e` / `50bfe7e5` | Stores `20` cross-project work scrolls (`knowledge/scrolls/portfolio_scrolls.jsonl`); hosts OCMA collaboration packages (`knowledge/collaborations/`). | Consumer-native scroll emission on `2026-12-07` (`jnwb` `0.2.19` release, `jaxfne` Track 2, `jomission` `CL1`/`CL1-T2`) not yet ingested. |
| **`jaxfne`** | `1e0b092f` / `688268b6` | `artifacts/AGENTS.md` mandates `PREE+GDSS` adaptive blocks referencing `ocma/formations/`; `v0.5.13` 5-block operational case study (`evidence/jaxfne_0513_operational_case_study_2026-12-06.md`) + `scroll-jaxfne-64531e431037-e48571bbb8`. | `ocma-xpree-xgdss` hydrogen swarm, `OCMA-2` `R_comp`, `OCMA-3` `E_cond_v2`, and token/USD telemetry (`costs: null`). |
| **`jnwb`** | `dedc1c6d` / `40612106` | `PREE+GDSS` block log (`artifacts/evidence/0.2.18/blocks.md`, `0.2.19/blocks.md`) + `W8` rubric ruling (`artifacts/rulings/2026-11-09.md`, `configs/ocma-jnwb.json`) + `scroll-jnwb-fe8ee8abff27-efaa635a29`. | `cases/jnwb` (`OCMA-N24`) council never started (`artifacts/state.md`); `0.2.19` RC2–RC5 debugged via hosted CI, not OCMA `E_cond_v2`. |
| **`jomission`** | `73feba25` / `6aab7f4e` | `AGENTS.md` recommends `PREE+GDSS` (`jomission-pree-gdss`); `CL1-T2` (`SEAL_CL1_TIER2_2COMP_2026-12-07.md`) freezes OCMA `k=6 SD` burst duty cycle (`I_burst_duty`) among `m=4` primary contrasts; `6` LANSA/CL-1 scrolls in `jynx`. | `ocma-xpree-xgdss`, `OCMA-2`/`OCMA-3`, and `CL-1` v2 single-compartment spec (superseded by Tier 1 + Tier 2 `AdEx2Comp` design). |

### 1.2 Causal Attribution Boundary
- **Attributable to OCMA:** `PREE+GDSS` block discipline with non-writer independent review, `W8` work rubric (`jnwb`), `WORK_SCROLL.md` schema (`ocma`/`jynx`), and specific scientific diagnostics (LANSA `k=6 SD` burst duty cycle in `CL1-T2`, passive targeting vs kinetics variance decomposition, recording-reference exclusion).
- **Not solely attributable to OCMA:** `JaxFNE` `G-0` rewrite quality (confounded with owner direction and `Pro` critique), `JNWB` `v0.2.19` wheel/floor defect detection (triggered by GitHub Actions hosted CI, not local `PREE+GDSS` or `A6`), and `jomission` `AdEx2Comp` `Q1–Q8` / `Phase A NetQual` engineering (executed by `jomission` after LANSA negative results).

---

## 2. Nine-Dimension Cross-Project Evaluation (P1)

### 2.1 Candidate Case Studies Audited Critically

| Candidate Case | Verdict | Evidence & Attribution |
| --- | --- | --- |
| **1. `JaxFNE -> Jomission` cable modal reduction (`M3_K3`)** | **`PROSPECTIVE` (not transferred)** | `JaxFNE` `740323fc` (`mazzoni2015`: exact Gram-matrix $H_2$ energy `97.81%`/`97.44%`, `M3_K3` $R^2=0.982$/`0.807–0.854`; `mejias2016`: damped $Q<0.5$ modes). **Not yet integrated** into `jomission`; represents an open high-leverage transfer opportunity (`C-1`). |
| **2. `Jomission -> JaxFNE` `AdEx2Comp` demand** | **`PARTIAL / OWNER-GATED`** | `jomission` Tier 1 null (`CL1_TIER1_NONZERO_INTERACTION_NO_RECOVERY`, `5c6d821e`) drove `AdEx2Comp` qualification (`6d80b0db`) and isolated `_temp_cl1_adex2comp@c572d5b7` (`emitters_adex2comp.py`, `Phase A NetQual` `all_ok=True`, `73feba25`). Upstream `JaxFNE` integration awaits owner spec/go (`jaxfne@740323fc`). |
| **3. `JNWB 0.2.19` release qualification (`RC2–RC5`)** | **`COUNTER-EVIDENCE` + `MIXED`** | Local `PREE+GDSS` + `A6` review passed RC1 (`e514598a`), yet GitHub Actions hosted CI caught **4 distinct defects** (`47722977441` PyYAML bootstrap, `47729889558` `umap-learn==0.5.7` floor, `47738784844` `OPTIONAL_SUBMODULES` without `plotly`, `47747859558` installed-wheel `JNWB_EXPECTED_PACKAGE_ROOT`), directly mirroring `OCMA-2` `C3` (local gates passing while environment/hidden checks fail). Iterative `PREE+GDSS` repair + `artifacts/memory.md` (`dedc1c6d`) resolved all 4 before `main@40612106`. |
| **4. `JNWB 0.2.20` MNE integration** | **`CORRECTION` (shipped in `0.2.19`)** | `jnwb/devour/_mne.py` (with `_arrays.py`, `_mat.py`) and `jnwb/jaxfne.py` **already shipped in `v0.2.19`** (`40612106`), alongside `12-21`/`S13` (`2026-12-06.md`). `0.2.20` instead defers `18-14`/`18-15` CSD/MUAe validation, `17-134`/`139`/`140` repo form, `19-35` eye-timed events, and `17-156` OCMA cards, and is held (`2026-12-07.md`). |
| **5. `LANSA Node 0–0c -> CL1 -> Tier 2`** | **`STRONGEST ATTRIBUTABLE`** | Negative passive results (`0/480` joint pass; targeting `93.5%` variance) and point-neuron Tier 1 null (`CL1_TIER1_NONZERO_INTERACTION_NO_RECOVERY`) redirected the program to `AdEx2Comp` (`73feba25`), integrating OCMA `I_burst_duty` (`k=6 SD`) and exact `Cov(g,V)` (`max_err=4.530e-16`). |
| **6. `JaxFNE G-0` manuscript revision** | **`CONFOUNDED`** | `4abf6ba0` (`Pro` `95/100 ACCEPT`, `16` pp, `0` overfull/Type 3) reflects joint owner direction, `Pro` review, and `PREE+GDSS` gates; causal attribution to OCMA alone is `INFERRED / CONFOUNDED`. |

### 2.2 Nine-Dimension Assessment Across Natural Work Blocks

1. **Scientific advancement:** `OBSERVED` across `JaxFNE` (`M3_K3` $H_2$, `mejias2016` $Q<0.5$, `lee2025` $\mathcal{C}_W$), `Jomission` (exact `Cov(g,V)` identity, `AdEx2Comp` `Q1–Q8` + `NetQual`), and `JNWB` (`S13` unwrapped-phase delay separation $r^2=0.9679$).
2. **Engineering advancement:** `OBSERVED` (`jaxfne==0.5.13` `9,509` CPU / `124` CUDA; `jnwb==0.2.19` green `3.12`/`3.15`/floors/wheel CI `47857345594`, `47872051342`; `jomission` `AdEx2Comp` `k=8` workers `23.25 GB` PSS).
3. **Formation effectiveness:** Stratified `PREE+GDSS` with non-writer review worked for bounded execution/repair; `ocma-xpree-xgdss` remained unused in production.
4. **Adaptation:** Strong in `LANSA` (passive $\to$ Tier 1 $\to$ Tier 2 pivot) and `JNWB` (`RC2–RC5` memory codification); **weak** on cross-repo scheduling (`85%` host `suite_lock.py` queue wait in `JNWB` Wave 4a: `~40.6m` wait / `6.9m` pytest exec).
5. **Collective learning:** Structural/governance lessons transfer via `jynx` (`20` scrolls) and `jarness` (`artifacts_check.py`), but cross-repo *scientific* transfers remain mostly `QUEUED` or `PROSPECTIVE`.
6. **Coordination & friction:** `44` queued/unacked `jchat` messages (`online_agents=[]`), `4` failed external CLI dispatches in `JaxFNE v0.5.13`, stalled `task-pbtransfer` (`11H`, queued `fa5a88af` since `2026-12-01`), and held `Herrera` (`4dd1d101`).
7. **Autonomy:** `JaxFNE v0.5.13` executed `5` blocks (`0 -> 100`) with `1` mid-campaign owner checkpoint + Stage B GO; `JNWB` `0.2.19` required `R1–R4` + exact-SHA `main` GO.
8. **Economy:** **`UNKNOWN` in natural blocks.** All operational case studies report `costs: null` (only controlled `OCMA-1/2/3` experiments log exact USD: `$20.08`, `$23.02`, `$0.74`).
9. **Epistemic reliability:** High internal rigor (negative results preserved in `P-056`, `CL1` Tier 1, `OCMA-2`), yet **local gates alone missed 4 real `JNWB` distribution/floor bugs** caught only by external hosted CI.

---

## 3. Cross-Project Capability & Dependency Map (Deliverable 2)

| Project | Key Capabilities Exposed | Upstream Dependencies & Pins | Active Holds / Firewalls |
| --- | --- | --- | --- |
| **`JaxFNE`** (`v0.5.13`) | `M3_K3` cable modal reduction, `mejias2016` eigenmodes, `lee2025` $\mathcal{C}_W$, `P-056` 4-class column, `kernel_lfp` | `JAX 0.10.2`, Python `3.11–3.15` | Release cycle stopped (`v0.5.13`); no `AdEx2Comp` merge without owner spec; `O-FIG05`, `task-pbtransfer` (`11H`) |
| **`Jomission`** (`73feba25`) | `CL1-T2` `AdEx2Comp` `2×2` campaign (`64` runs), `Cov(g,V)` accounting, `Z_sd(omega)` impedance, `I_burst_duty` | `jaxfne>=0.5.8`/`0.5.9`; isolated `_temp_cl1_adex2comp@c572d5b7` | `PVE-KIN-2`, `Auth C`, `EPH-2`, `D8`, **omission firewall** |
| **`JNWB`** (`v0.2.19`) | `jnwb.devour` (`_mne`, `_arrays`, `_mat`), `jnwb.jaxfne`, `S13` delay separation, `vFLIP2` | `pynwb`, `umap-learn>=0.5.7`, optional `plotly` (`_lazy_exports`) | `0.2.20` held (`2026-12-07.md`); `18-14`/`18-15`, `19-35` await rulings |
| **`OCMA`** (`7041be62`) | `PREE+GDSS`, `ADAPTIVE_HORIZON.md`, `WORK_SCROLL.md`, `E_cond_v2`, `W8`, `ocma1` & `ocma23` | optional harness (`artifacts_check.py`), knowledge store (`scrolls`) | Frozen OCMA-0/1/2/J24.1; confirmatory `OCMA-3` `BLOCKED` |

---

## 4. Prioritized Collaboration Opportunities & Transfer Ledger (Deliverable 3 + P2)

### 4.1 Prioritized Non-Duplicative Opportunities
1. **`C-1` (`P1` Science): `JaxFNE M3_K3` & $Z_{sd}(\omega)$ → `Jomission CL1-T2` post-seal interpretation.** Map `CL1-T2`'s realized passive transfer impedance $Z_{sd}(\omega)$ and `P_D/P_S` shifts onto `JaxFNE`'s `M3_K3` cable modal reduction (`97.81%` $H_2$) once `CL1-T2` Phase B completes (zero interference with sealed `73feba25`).
2. **`C-2` (`P1` Engineering): `Jomission AdEx2Comp` (`c572d5b7`) → `JaxFNE` upstream contract.** When `CL1-T2` finishes and owner authorizes, contribute adversarial `emitters_adex2comp.py` conservation/stiffness/API review so `JaxFNE` adopts a clean minimal contract.
3. **`C-3` (`P2` Deferred): `JaxFNE` forward-LFP/CSD oracles → `JNWB 18-14/18-15`.** Supply analytical CSD/MUAe ground-truth controls when `0.2.20` opens (`do not initiate 0.2.20` now).
4. **`C-4` (`P1` Telemetry): Token/USD logging in `WORK_SCROLL.md`.** Populate `costs` in existing block receipts (`JaxFNE`/`JNWB`/`Jomission`) without adding parallel trackers.
5. **`C-5` (`P2` Hygiene): Reconcile stalled handoffs.** Track `task-pbtransfer` (`11H`) and `Herrera` (`4dd1d101`) closure receipts without duplicating owner decisions.

### 4.2 Transfer State Discipline (`queued != transferred`)
Every cross-project proposal tracks `PROPOSED -> QUEUED -> ACKNOWLEDGED -> INTEGRATED -> INDEPENDENTLY_QUALIFIED` in the coordination log (archived in private knowledge store). Live message-bus dispatches are recorded as `QUEUED (unacknowledged)` until the recipient session explicitly acknowledges and acts.

---

## 5. OCMA-1 Evidence Inventory & Epistemic Classifications (Deliverable 4)

| Layer | Item & Revision | Class | Epistemic Status | Preserved Limits / Counter-Evidence |
| --- | --- | --- | --- | --- |
| **L1: Natural Operational** | `JaxFNE v0.5.13` 5-block (`64531e43`, `2e3e73df`) | `L1` | `OBSERVED` (non-comparative) | `costs: null`, `4` CLI dispatch failures, `67` CPU skips, `P-056` `BOUNDED` |
| **L1: Natural Operational** | `JNWB 0.2.19` `RC2–RC5` (`40612106`, `dedc1c6d`) | `L1` | `OBSERVED` (**counter-evidence**) | Local `PREE+GDSS`+`A6` missed 4 CI/floor/wheel bugs; `85%` `suite_lock` wait |
| **L1: Natural Operational** | `Jomission` `CL1` Tier 1 + `CL1-T2` seal (`5c6d821e`, `73feba25`) | `L1` | `OBSERVED` (Tier 1) / `PROSPECTIVE` (Tier 2) | Tier 1 `n=5` directional only (`p_perm=0.0625`); Tier 2 `64` runs unexecuted |
| **L2: Cross-Project Transfer** | `OCMA` `I_burst_duty` (`k=6 SD`) → `CL1-T2` (`73feba25`) | `L1` | `OBSERVED` (`INTEGRATED`) | One component among `m=4` contrasts; outcome pending Phase B |
| **L2: Cross-Project Transfer** | `Jomission` `AdEx2Comp` → `JaxFNE` (`c572d5b7`) | `L1` | `OBSERVED` (`PARTIAL`) | Isolated branch only; upstream `JaxFNE` merge owner-gated |
| **L2: Cross-Project Transfer** | `JaxFNE M3_K3` → `Jomission` (`740323fc`) | `L0` | `PROSPECTIVE` (`QUEUED`) | Analytical match only; not yet integrated |
| **L3: Controlled Experiments** | `OCMA-1` council + `378`-trial ablation (`c4d6198`) | `L1/L3` | `OBSERVED` (mixed) | `C4` `4.2294x` (`D2/C`), `C1`/`C2` `FALSIFIED` (`A2` `288.96/USD`), `C3` `INCONCLUSIVE` |
| **L3: Controlled Experiments** | `OCMA-2` `1,080` trials (`bea1111`) | `L1` | `OBSERVED` (**falsified**) | `R_comp` `FALSIFIED_QUALITY`; `A2` `4.94x` `D2*`; `14.8–17.1%` hidden escapes; `W8` AUC `0.5932` |
| **L3: Controlled Experiments** | `OCMA-3` Probe v6 (`08489b39`) + Exp A/B (`96` trials) | `L1` | `OBSERVED` (synthetic) | Probe v6 assay `FAIL`; Exp A `r_cond=41/42`, Exp B `spec=39/48`, $p^*=0.196$ |

---

## 6. Revised Publication Architecture & Minimal Prospective Design (Deliverable 5 + P3)

### 6.1 Reconciling `paper/ocma1/` and `paper/ocma23/` (Owner Ruling Required)
- **Option A (Recommended — Preserves Frozen `paper/ocma1/`):** Keep `paper/ocma1/` (`e76664b`, `P-1`/`T-21`) frozen as **OCMA-1a** (methodology, ontology contract, `jnwb`/`jaxfne` initial checks, council reliability) for immediate arXiv submission, and structure **`paper/ocma23/`** around the three-layer architecture (Layer 1: natural operational histories incl. `JNWB RC2–RC5` failure analysis; Layer 2: cross-project transfers; Layer 3: controlled `OCMA-1/2/3` + `Exp C/D` experiments).
- **Option B:** Reopen and rewrite `paper/ocma1/` prior to arXiv upload to fold in `OCMA-2/3` and cross-project histories (requires reopening frozen `P-1`, `T-21`, and `claim_source_matrix.md`).

### 6.2 Smallest Prospective Comparative Experiments
1. **Exp C (Ready Design — `evidence/ocma3_escalation/exp_c_historical_corpus_design_2026-12-05.md`):** Authentic pre-fix historical repo snapshots (`11` commits across `5` repos, disjoint `dev` vs `held_out` repo+family split) comparing `A2`, `A2_retry`, and `E_cond_v2` under matched USD caps and hidden acceptance tests. Primary endpoint: defect escape rate per USD and net $\mathrm{VOI}$ vs $p^*(25)=0.196$.
2. **Exp D (Minimal Natural-Block Crossover — `PROPOSED`, Owner-Gated):** Paired matched-budget (`USD` + wall cap) randomized assignment across naturally arising bounded maintenance/analysis blocks (`>= 12` pairs across `JaxFNE`/`JNWB`/`Jomission` post-holds) comparing **Single-Agent `A2` + Mandatory Repo/CI Gates** vs **Stratified `PREE+GDSS`**, logging exact token/USD cost, wall time, CI/hidden-gate escape rate, and owner interventions. Predeclared null preservation: if `A2 + CI` matches `PREE+GDSS` quality at lower cost, report that boundary explicitly.
