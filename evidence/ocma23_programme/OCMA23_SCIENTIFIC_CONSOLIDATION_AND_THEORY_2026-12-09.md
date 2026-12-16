# OCMA-2/3 Scientific Consolidation, Theory of Agency, Collective Learning & Research Programme (`2026-12-09`; Updated `2026-12-10`)

Canonical synthesis consolidating `OCMA-1` (`paper/ocma1_integrated/`, `fa7e5100`), `OCMA-2/3` (`1,080` `B6` + `80` `Probe v6` + `96` `Exps A/B` + `60` `Exp C` = `1,316` trials, or `1,236` excluding `Probe v6`; `1,614` across `OCMA-1 + B6 + Exps A/B + C`), seven-repository natural-work evidence, and the held prospective `OCMA-2/3` programme around one unifying question: **when do organization, information, and formal scientific representations actually improve verified scientific advancement per total cost?** Experimental holds remain intact (`DO_NOT_EXECUTE` without explicit owner authorization).

---

## 1. Empirical Synthesis: Demonstrated vs. Conditional vs. Unresolved

| Domain / Campaign | Demonstrated (`[obs]`) | Conditional / Boundary | Unresolved (`[unk]`) |
|---|---|---|---|
| **OCMA-1 (`378` trials, `$20.08`)** | Single-pass Haiku `A2` (`39/54`, `$0.1350`, `288.96` pass/\$) dominates heterogeneous `Opus+Sonnet+Haiku` `PREE+GDSS` `C` (`39/54`, `$4.1189`, `9.47` pass/\$) by **`30.52×`** (`[25.75, 37.16]×`), and beats substrate-matched Haiku swarms `D2` (`38/54`, `$0.9489`, `7.03×` spend, `0.139×` eff.) and `D0` (`35/54`, `$0.4158`, `3.08×` spend). | Closed `18`-task Python coding suite (`$1.50` cap); Neon eval spend `NOT_RECORDED` (`$7.38` Sonnet only). | Natural scientific work productivity ($\Delta V_{\mathrm{verified}}/C_{\mathrm{total}}$) vs. single capable agent. |
| **OCMA-2 B6 (`1,080` trials, `$23.02`)** | Complexity routing `R_comp` (`179/216`) failed NI vs. `D2*` (`182/216`, $p_{\mathrm{NI},S1}=0.1230$); `A2` (`184/216`, `369.14` pass/\$) beat `D2*` (`4.94×`); `100%` local `pytest` pass despite `14.8%–17.1%` hidden failures and weak `W8` (`ROC-AUC=0.5932`, `n=474`). | `assay_sensitivity_warning` (`A2 >= D2*`); $108$ closed tasks. | Calibrated signal predicting hidden escapes without oracle leakage. |
| **OCMA-3 Exps A/B (`96` trials) & C (`60` trials, `$0.7329`)** | Frozen-patch `E_cond_v2`: `TPR=42/48`, `TNR=39/48`, `r_cond=41/42`, $p^*_{\mathrm{cond}}(25)=0.196$ vs. `never escalate`; **in-distribution $\mathrm{VOI}_{\text{vs.\ optimal blind}} \le 0$** (`-0.0193..-0.2547`) under $r_{\mathrm{blind}}=r_{\mathrm{cond}}$. Live `Exp C`: `E_cond_v2` (`16/20`, `$0.3587`, `3,377.8 s`) lost to `A2_verify` (`17/20`, `$0.1920`, `1,170.3 s`) and `A2` (`16/20`, `$0.1822`) with **`0/20` causal repairs** and `8/20` `INVALID_TEST`. | Synthetic patches (A/B); $n=10$ commits (`C09` excluded, small-$n$ bootstrap caveat); uncalibrated weights $\alpha_{\mathrm{wall}},\beta_{\mathrm{int}},\gamma_{\mathrm{def}}$. | Whether oracle-grounded falsifiers (`Exp E-Oracle`) yield positive causal repair & VOI on real scientific defects. |
| **Natural Ecosystem (`7` repos)** | Oracle-backed non-writer criticism caught defects missed by `9,040`–`11,900` passing tests (`XFER-10` `12.5–104.5×` `f32` AD, `23,516×` axial current, `JNWB` Opt. A CSD vs. `vflip2` `29/100` null, `T4-A` KKT `0.228 < 0.60`, `Jomission` `S3` curl/anisotropy & `k_v=0.0` $\zeta_{\mathrm{eff}}\approx 1.94\text{--}2.37$, `JaxFNE` Cycle 3 `Claude`/`Neon`/`Pro` orthogonal catches, `DPR8–10` `6 -> 4 -> 0` Majors). | Observational human+agent workflows without single-worker counterfactuals; `22/24` scrolls missing `costs`; `OCMA-TIMING-REQ` contention supported, not isolated. | Prospective ROI of adaptive formation (`Exp D`) and executable ontology (`MSEC-Eval-1`). |

---

## 2. Three-Tier Ontology Taxonomy & Insufficiency Separation

Preserving the negative `JaxFNE@0b5a5556` audit (`PROSPECTIVE_ONTOLOGY_UTILITY_EMPIRICAL_AUDIT_2026-12-09.md`) as a substantive empirical result—without expanding ontology schema or promoting new Jarness requirements—requires separating three distinct ontology layers and their failure modes:

| Layer | Definition | Failure Mode | `JaxFNE@0b5a5556` Empirical Evidence (`[obs]`) |
|---|---|---|---|
| **Representational (`L-Rep`)** | Typed schema $G=(V,E)$ (claims, versions, units, scope, `Supports`/`Qualifies`/`Contradicts`/`DependsOn`) capable of encoding a target defect class. | **Representational insufficiency:** Defect class lies outside schema expressiveness (e.g., physics/numerical equivalence, API semantics). | Untested directly because `0` `DependsOn` edges were emitted (`--check-ontology-graph`). |
| **Executable (`L-Exec`)** | Deterministic projector + evaluator $f(G, v_{\mathrm{curr}})$ wired into live consumer artifacts with bounded false positives. | **Integration insufficiency:** Representable defects are not wired into the projector, or stale receipts trigger FPs. | `0` pre-review catches; `0` `DependsOn`; `CL-*`/`AT-*` unchecked vs. `HEAD` (`6` `at_head: false`); `48/86` (`55.8%`) `core_checks` FP; `5.28 s` vs. `0.07 s` `--strict`. |
| **Decision-Effective (`L-Dec`)** | Executable signal $Y_{\mathrm{ont}}$ alters agent/reviewer actions for positive net utility over strong baseline $B_0$ (`--strict` + standard `pytest`). | **Economic insufficiency:** Even when integrated, incremental catches fail to repay authoring + runtime + triage cost. | $\Delta U_{\mathrm{ont}} = \mathbb{E}[V(a(Y_{\mathrm{ont}})) - V(a(Y_{B_0}))] - \lambda(C_{\mathrm{author}} + C_{\mathrm{run}} + C_{\mathrm{triage}}) \le 0$ (`+426` LOC, `75–105×` slower). |

The held **`ONT-SEP-1`** protocol (`evidence/ocma23_programme/EXP_EORACLE_AND_D96_READINESS_2026-12-10.md`, refining `MSEC-Eval-1`) isolates these three insufficiency modes prospectively against `check_manuscript_claims.py --strict` on independent held-out release cycles.

---

## 3. Three Falsifiable Candidate Laws of Scientific Agency

We permanently demote $H = B + A_l + A_s \le 1$ (`main.tex:72`) to a host-cap convention and treat the three principles below as **falsifiable candidate laws** governing effort allocation across advancing objectives (**PREE**), correcting deficiencies (**GDSS**), and stopping (**Closure**):

1. **Candidate Law 1 (`CL-1`) — Oracle-Discriminability & Optimal-Blind VOI:**
   - **Formulation & Comparator Separation:** For a signal $Y$ with sensitivity $\mathrm{TPR}$, specificity $\mathrm{TNR}$, per-check cost $\bar c_Y$, repair cost $\bar c_{\mathrm{rep}}$, conditional repair $r_{\mathrm{cond}}$, and clean regression $h_{\mathrm{cond}}$, compare against three distinct baselines:
     - `never escalate` ($U_{\mathrm{never}} = 0$, break-even $p^*_{\mathrm{cond}}(\lambda) = 0.196$ at $\lambda=25$, `paper/ocma1_integrated/main.tex:81`);
     - fixed `always escalate` ($U_{\mathrm{always}} = p_0 r_{\mathrm{blind}} - (1-p_0)h_{\mathrm{blind}} - \lambda \bar c_{\mathrm{rep}}$), giving $U_{\mathrm{cond}} - U_{\mathrm{always}} = p_0(r_{\mathrm{cond}}\mathrm{TPR} - r_{\mathrm{blind}}) - (1-p_0)\bigl(h_{\mathrm{cond}}(1-\mathrm{TNR}) - h_{\mathrm{blind}}\bigr) + \lambda\bigl[P(Y=0)\bar c_{\mathrm{rep}} - \bar c_Y\bigr]$, where $P(Y=0) = p_0(1-\mathrm{TPR}) + (1-p_0)\mathrm{TNR}$ is the skipped-repair fraction;
     - **`optimal blind`** ($U^*_{\mathrm{blind}} = \max(0, U_{\mathrm{always}})$, `cases/ocma3_escalation/exp_ab_mechanism.py:364-366`, `paper/ocma1_integrated/main.tex:84`), giving $\mathrm{VOI}_{\text{vs.\ optimal blind}} = P(Y=1)\max(0,\Delta U_{Y=1}) + P(Y=0)\max(0,\Delta U_{Y=0}) - \max(0, U_{\mathrm{always}}) - \lambda \bar c_Y$.
   - **Assumptions & Domain of Validity:** Binary defect state, linear risk-neutral utility $U = Q - \lambda C$, stationary costs, **and pure-filter equality** $r_{\mathrm{blind}} = r_{\mathrm{cond}}, h_{\mathrm{blind}} = h_{\mathrm{cond}} = 0$. Under $\mathrm{TPR}+\mathrm{TNR} > 1$ ($P(Y=0) \le \mathrm{TNR}$), $\mathrm{VOI}_{\text{vs.\ optimal blind}}(p_0,\lambda) \le \lambda[(1-p_0)\mathrm{TNR}\,\bar c_{\mathrm{rep}} - \bar c_Y] \le \lambda(\mathrm{TNR}\,\bar c_{\mathrm{rep}} - \bar c_Y) < 0$ for all $p_0 \in [0,1], \lambda > 0$ whenever $\bar c_Y > \mathrm{TNR}\,\bar c_{\mathrm{rep}}$ (Exps A/B: `$0.0051 > $0.0040`).
   - **Counterexamples:** (i) *Localization-assisted repair* ($r_{\mathrm{cond}} \gg r_{\mathrm{blind}}$: e.g., at $p_0=1, \mathrm{TPR}=0.85, r_{\mathrm{cond}}=0.90, r_{\mathrm{blind}}=0.10, \lambda=25, \bar c_Y=0.0051, \bar c_{\mathrm{rep}}=0.0050$, $U_{\mathrm{cond}}-U_{\mathrm{always}} = +0.556 > 0$ despite $\bar c_Y > \mathrm{TNR}\,\bar c_{\mathrm{rep}}$); (ii) *Catastrophic/safety-constrained loss* ($\Delta \mathrm{DER}_{S_1}$ or firewall breach); (iii) *Cheap pre-compute gate* ($\bar c_Y \ll \bar c_{\mathrm{rep}}$ before GPU runs).
   - **Estimands & Discriminating Experiment:** $(p_0, \mathrm{TPR}_{\mathrm{causal}}, \mathrm{TNR}, r_{\mathrm{cond}}, r_{\mathrm{blind}}, h_{\mathrm{cond}}, h_{\mathrm{blind}}, \bar c_Y, \bar c_{\mathrm{rep}}, \mathrm{VOI}_{\text{vs.\ optimal blind}})$ in held **`Exp E-Oracle`** (with `A2_blind_repair` measuring $r_{\mathrm{blind}}$ directly).
2. **Candidate Law 2 (`CL-2`) — Critic Complementarity vs. Model Diversity:**
   - **Formulation:** For critic $k$ across defect classes $c$ with weights $w_c$, false-positive penalty $\lambda_{\mathrm{FP}}\Delta\mathrm{FPR}(k)$, and cost $c_k$:
     $$\Delta U_{\mathrm{critic}}(k) = \sum_c w_c\,P\!\left(E_k=1, \max_{j<k} E_j = 0 \;\middle|\; c\right) - \lambda_{\mathrm{FP}}\Delta\mathrm{FPR}(k) - \lambda c_k,$$
     where for $k=2$, $P(E_2=1, E_1=0 \mid c) = q_{2,c}(1-q_{1,c}) - \rho_{12,c}\sqrt{q_{1,c}(1-q_{1,c})q_{2,c}(1-q_{2,c})}$. Complementarity depends on residual error correlation $\rho_{jk,c}$ across evidence surfaces/oracles, **not** model family alone.
   - **Assumptions & Domain of Validity:** Known class weights $w_c$; simplified product rule holds only when $\rho_{jk,c} = 0$ and $\Delta\mathrm{FPR}(k) = 0$.
   - **Counterexamples:** (i) *Correlated cross-family blind spot* (two different model families reading the same prose diff with $\rho_{12,c} \to 1 \implies$ zero unique catch despite model diversity); (ii) *Same-model oracle-orthogonal pairing* (one model using disjoint f64 vs. schema-contract oracles achieves $\rho_{12,c} \le 0$); (iii) *False-positive flood* (diverse noisy critic inflates $\lambda_{\mathrm{FP}}\Delta\mathrm{FPR}$ above unique catch value).
   - **Estimands & Discriminating Experiment:** $(\rho_{jk \mid c}, P(E_k=1, E_j=0), \Delta\mathrm{FPR}(k), \Delta U_{\mathrm{critic}}(k))$ in held **`2×2` Critic Complementarity Factorial** (`Same-model` vs. `Cross-family` $\times$ `Shared diff` vs. `Disjoint domain oracles`).
3. **Candidate Law 3 (`CL-3`) — Bounded-Horizon Closure vs. Delayed / Increasing Scientific Returns:**
   - **Formulation:** Replace myopic 1-step stopping ($\mathbb{E}[\Delta V_{\mathrm{major}}^{(t+1)} \mid E_t] \le \lambda C_{\mathrm{round}}$) with $H$-step horizon continuation value:
     $$W_H(E_t) = \max_{1 \le h \le H} \mathbb{E}\!\left[\sum_{s=1}^h \bigl(\Delta V^{(t+s)} - \lambda C^{(t+s)}\bigr) \;\middle|\; E_t\right].$$
   - **Assumptions & Domain of Validity:** Myopic 1-step stopping is valid **only** in monotone/concave refinement regimes (shrinking finite defect pool, e.g., late-stage `DPR8–10` `6 -> 4 -> 0` Majors).
   - **Counterexamples:** (i) *Delayed threshold breakthrough* (3-step mechanistic chain with payoffs $(0, 0, 1.0)$ and step cost $\lambda C = 0.15$: myopic `CL-3` stops at $t=0$ with regret $0.55$, while $W_3 = +0.55 > 0$; mirrored by `Jomission` Fixation `S2/S6/S7` null eliminations preceding $k_v=0.0$ overdamping isolation); (ii) *Increasing returns from abstraction shift* (better formalization cuts downstream verification cost); (iii) *Review frame widening* (non-monotonic `DPR8 -> DPR9 -> DPR10` `76 -> 73 -> 85`).
   - **Estimands & Discriminating Experiment:** $(W_H(E_t)$, major-defect hazard $h(t) = P(\text{major}_{t+1} \mid 0\text{ majors}_t)$, premature-stop regret vs. wasted-round cost) in held **Bounded-Horizon Stopping Ablation** (`h=1` myopic vs. `h=2..3` regime-gated stopping on `D96` / `3-arm review` transcripts).

---

## 4. Collective Scientific Learning via `Jynx`

- **Positive transfer (`[obs]`):** `12+` `L3/L4` cross-project transfers via `Jynx` scrolls/handouts & `OCMA` coordination (`XFER-02a/02b` `23,516×` axial current, `XFER-03` `M3_K3` -> `Jomission`, `XFER-06..11` NWB/expm1/HDF5, `Omission -> JNWB-033` CSR+memmap `2.08×` speed / `-70.4%` TFR RAM in `0.2.20`), plus `6`-repo collective harness consolidation (`-26.0%` live `GEMINI.md`, Stop-hook `python3` fix).
- **Abstraction patterns (`[obs]`):** `Verified(P | v, D, eps, M)`, `Estimand -> Estimator -> Uncertainty`, algebraic Kirchhoff/unit refusal contracts, and durability-manifest-bounded piecewise rewrites (`cable_filter_sources` `x < 1e-4` in `561d4ef5`).
- **Negative transfer & friction (`[obs]`):** Concurrent-writer conflicts (`JaxFNE` `894ee750`/`a61e8b0c`), zombie authority from stale `Auth N0` handout, `3600 s` `jchat` TTL drops, `XFER-13` stalled at `L1_PROPOSED`, unmerged `_temp_jaxfne_cycle3@dab6491a`, `22/24` scrolls missing `costs`, and `85%` `suite_lock.py` wait tax (`40.6/47.5 min`).
- **Unestablished (`[unk]`):** Causal productivity improvement from `Jynx` knowledge reuse remains unmeasured without prospective controlled trials.

---

## 5. Autonomous Scientific Discovery Framework

To move beyond coding-task execution toward novel discovery, `OCMA` formalizes a 5-stage falsifiable discovery loop (modeled on `Jomission` `LANSA`/`Fixation` & `JaxFNE` `Lee/Mazzoni`):
1. **Established Theory / Baseline:** State explicit units, estimands, and null/negative baselines.
2. **Failed Replication / Unexplained Variance:** Preserve non-replications (`14/16` in `JaxFNE`, `S3` overshoot, `k_v=0.0` overdamping) rather than tuning around them.
3. **Minimal Analytical Bound / Isolated Counterfactual:** Derive exact feasibility limits (KKT cones, $\zeta_{\mathrm{eff}}$, $p^*_{\mathrm{cond}}$) and single-factor counterfactuals (e.g., `S3_cross_axis_zeroed` vs. `S3_anisotropy_removed`).
4. **Pre-Sealed Falsifiable Experiment:** Lock held-out seeds (`seed 2026`), acceptance margins, and negative controls before running.
5. **Refinement or Negative Law:** Promote verified laws (`L4`) or preserve negative laws as permanent dependencies (`DependsOn(..., expected_status="INVALIDATED_BY_CONTRADICTION")`).

Discovery quality is evaluated on **(i) causal mechanism isolation**, **(ii) exactness of negative/null bounds**, **(iii) out-of-sample invariance**, and **(iv) cost per verified scientific law**, not commit or test counts.

---

## 6. Prospective `OCMA-2/3` Research Programme (ALL HELD / `DO_NOT_EXECUTE`)

Detailed protocols and natural-queue readiness: [EXP_EORACLE_AND_D96_READINESS_2026-12-10.md](EXP_EORACLE_AND_D96_READINESS_2026-12-10.md).

| ID | Question & Hypothesis | Estimand & Control | Existing vs. Missing Evidence | Falsifier / Stop |
|---|---|---|---|---|
| **E1 (`Exp D` / `D96`)** | Does adaptive `PREE+GDSS` ($\pi(a \mid E)$) improve verified advancement/cost on live consumer tasks vs. single-agent (`A`) and fixed `1:1` review (`B`)? | Primary `B vs C` ($\Delta V$, $E_{\mathrm{agg}}$, total cost incl. wall/human); `A vs B`; `A vs C`. | Protocol qualified (`EXP_D_PROSPECTIVE_PROTOCOL_2026-12-07.md`); missing prospective runs & $C_{\mathrm{total}}$ weights. | Null ($B \approx C$) or negative ($C < B$ or $A$) preserved. |
| **E2 (`Exp E-Oracle`)** | Do deterministic consumer domain oracles reverse `Exp C`'s `0/20` causal repair failure and test `CL-1` when $r_{\mathrm{blind}}$ is measured directly? | $\mathrm{TPR}_{\mathrm{causal}}$, $r_{\mathrm{cond}}-r_{\mathrm{blind}}$, $\mathrm{VOI}_{\text{vs.\ optimal blind}}$ vs. `A2_verify` & `A2_blind_repair`. | `Exp C` establishes blind-test failure (`0/20`); missing natural oracle-grounded bug corpus runs. | $\mathrm{TPR}_{\mathrm{causal}} \le 0.10$, $r_{\mathrm{cond}} \le r_{\mathrm{blind}}$, or $\mathrm{VOI}_{\text{vs.\ optimal blind}} \le 0$. |
| **E3 (`ONT-SEP-1` / `MSEC-Eval-1`)** | What fraction of ontology audit failure is representational (`L-Rep`), integration (`L-Exec`), or economic (`L-Dec`) vs. `--strict` + `pytest` (`O0`)? | $P(\mathrm{Rep}=0 \mid \text{defect})$, $\Delta\mathrm{TPR}_{O2-O1}$, $\Delta\mathrm{FPR}_{O1-O2}$, $\Delta U_{\mathrm{ont}}(O2 \text{ vs } O0)$ on held-out release cycles. | `JaxFNE@0b5a5556` descriptive baseline (`0` catches, `55.8%` FP, `5.28 s`); missing prospective held-out runs. | $\Delta U_{\mathrm{ont}}(O2 \text{ vs } O0) \le 0$ (net rework avoided $\le$ total cost). |
| **E4 (`2×2` Critic Complementarity)** | Does orthogonal domain-oracle pairing reduce $\rho_{jk \mid c}$ and raise $\Delta U_{\mathrm{critic}}$ more than model diversity alone (`CL-2`)? | $(\rho_{jk \mid c}, P(E_k=1, E_j=0), \Delta\mathrm{FPR}, \Delta U_{\mathrm{critic}})$ across `Same/Cross-family × Shared/Disjoint oracle`. | `JaxFNE` Cycle 3 `Claude`/`Neon`/`Pro` observational disjointness; missing controlled factorial. | $\Delta U_{\mathrm{critic}}^{\text{oracle}} \le \Delta U_{\mathrm{critic}}^{\text{shared}}$ or model diversity adds $\Delta\mathrm{FPR}$ without net catch. |
| **E5 (3-Arm Review)** | Does ontology-constrained `GDSS` catch more real defects at lower FP/cost than generic or rubric-checklist review? | Confirmed defect catch rate, clean-control FP rate, USD/wall per resolved defect. | `DPR1–10` observational trajectory (`6 -> 4 -> 0` Majors); missing planted+clean randomized trial. | Ontology arm $\le$ rubric or generic on F1/cost. |
| **E6 (Bounded-Horizon Stopping)** | When does $H$-step lookahead $W_H(E_t)$ beat myopic 1-step `CL-3` stopping (`h=1` vs. `h=2..3`)? | $W_H(E_t)$, major-defect hazard $h(t)$, premature-stop regret vs. wasted-round cost. | `DPR8–10` convergence vs. Fixation `S2/S6/S7 -> k_v=0.0` delayed discovery; missing replay/prospective ablation. | $W_H$ fails to reduce net regret + cost over myopic `h=1`. |
