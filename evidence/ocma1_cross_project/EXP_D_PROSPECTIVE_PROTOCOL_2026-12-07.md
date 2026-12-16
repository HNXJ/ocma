# OCMA-1 Experiment D — Prospective Cross-Project Comparative Protocol

**STATUS: `PROTOCOL_QUALIFICATION_COMPLETE_PENDING_OWNER_GO / DO_NOT_EXECUTE`**  
**Date:** `2026-12-07`  
**Publication Layer:** Layer 2 (Integrated Cross-Project Evaluation in `paper/ocma1_integrated/`; historical frozen Layer 1 `paper/ocma1/` preserved at `e76664b`/`c6b2645c...`).

---

## 1. Objective, Empirical Motivation, & Contrast Hierarchy

Experiment C (`fb6b8e9e`, `60` historical-commit trials) demonstrated that conditional escalation (`E_cond_v2`) increased cost (`1.97x` USD) and wall time (`2.85x`) without improving verified completion (`16/20` vs `A2` `16/20` and `A2_verify` `17/20`), because `5/5` apparent counterexamples failed `fix_sha` and `0/20` yielded causal repairs. Experiment D tests whether **adaptive multi-agent organization (`PREE+GDSS`)** with valid discriminative verification improves verified outcomes on prospective live tasks in `JaxFNE`, `JNWB`, and `Jomission`.

### 1.1 Experimental Conditions (Frozen Policy vs Dynamic Realized Formation)

| Arm | Organization | Isolated Contribution | Frozen Pre-Execution | Dynamic at Runtime |
| --- | --- | --- | --- | --- |
| **A** | Single capable agent + repository harness/CI | Baseline capability | Agent harness, deterministic gates, $K_{\max}$, $T_{\max}$ | Single-agent execution trace |
| **B** | Fixed builder + independent read-only reviewer (`1:1` handoff) | Multi-agent collaboration | Fixed `1:1` topology, review rubric, 1-pass repair, $K_{\max}$, $T_{\max}$ | Patch + review outcome |
| **C** | Adaptive OCMA formation (`PREE+GDSS`) | Adaptive organization | **Adaptive policy $\pi(a \mid E)$**, action set $\mathcal{A}$, information boundaries, $K_{\max}$, $T_{\max}$, external acceptance criteria | **Realized formation topology, role count, escalation sequence, and internal budget split** |

*Critical design boundary:* Arm C freezes the **adaptation policy** $\pi(a \mid E)$ (governed by $\operatorname{VOI}(a \mid E) = \mathbb{E}[\Delta U \mid a, E] - C(a) > 0$ where $C_{\mathrm{total}}(a) = C_{\mathrm{API}}(a) + \alpha_{\mathrm{wall}} T_{\mathrm{wall}}(a) + \beta_{\mathrm{int}} N_{\mathrm{int}}(a) + \gamma_{\mathrm{def}} R_{\mathrm{def}}(a)$ [paper Eq. (1); human/delay/defect weights currently `NOT_YET_MEASURED`] and discriminative falsifier validity $f(x_{\mathrm{def}})=0, f(x_{\mathrm{val}})=1$ grounded in specs/oracles/controls), permitted action set $\mathcal{A} = \{\text{accept}, \text{targeted\_verify}, \text{invoke\_specialist}, \text{abort\_or\_escalate}\}$, and information boundaries — **never** the realized formation itself (freezing the formation would collapse Arm C into static Arm B).

### 1.2 Contrast Hierarchy & Acceptance Criterion

1. **Primary confirmatory contrast (`B vs C`):** Isolates the marginal causal value of **adaptive organization** relative to fixed multi-agent collaboration (`B`).
2. **Secondary contrast (`A vs B`):** Isolates **independent read-only verification** relative to a strong single-agent baseline (`A`).
3. **Overall contrast (`A vs C`):** Combined effect of adaptive organization + verification vs single-agent baseline.
4. **Non-superiority acceptance rule:** **OCMA superiority is NOT a mandatory acceptance condition.** A well-controlled null ($B \approx C$) or negative ($C$ dominated by $B$ or $A$) result is a complete, publishable scientific outcome.

---

## 2. Full Pareto Outcome Vector $\mathbf{R}$ (Before Scalarization)

All comparisons MUST report the full 6-tuple Pareto vector $\mathbf{R} = (V, T, K, G, H, D)$ at the task-paired level before any scalarized efficiency ratio $\eta = V / K$:

| Component | Symbol | Definition & Measurement |
| --- | --- | --- |
| Verification accuracy / defect capture | $V$ | Task-level pass indicator / score on common hidden acceptance checks + blinded external audit (`[0, 1]`) |
| Task-completion time | $T$ | Total end-to-end wall-clock seconds (`wall_s`) across all turns for that task-arm pair |
| Total cost | $K$ | Total API USD (`usd`) and `tokens_total` summing builder, reviewer, falsifier, coordination, and repair turns |
| Gate compliance | $G$ | Pass rate across repository gates (`check_config`, `pytest`, `artifacts_check`, `build_b5_seal`, portability/lint) without weakened checks |
| Human / owner intervention count | $H$ | Unscheduled owner rulings, manual rescues, or stop-the-line interventions required |
| Downstream defect / CI escape rate | $D$ | Post-merge or post-push escapes caught downstream or by hosted CI (`JNWB 0.2.19 RC2–RC5` lesson) |

---

## 3. Eight Required Protocol Qualifications (Frozen Pre-Execution)

| # | Qualification | Frozen Specification |
| --- | --- | --- |
| **1** | **Task-level pairing & repository-dependence treatment** | Tasks $i = 1, \dots, N$ are the **sole unit of inference**. Each eligible task is executed in paired fashion across `{A, B, C}`. Within-task replicate seeds are averaged before inference, and **within-repository task dependence** (`JaxFNE`, `JNWB`, `Jomission`) is handled via repository-stratified paired permutations and cluster-robust variance sensitivity checks. |
| **2** | **Prospective task selection** | Tasks are admitted strictly prospectively by a pre-declared deterministic intake rule from future owner-authorized `JaxFNE`, `JNWB`, and `Jomission` queues (`omission` strictly excluded) **after** protocol freeze SHA. Criteria: explicit closing check, bounded scope (`<= 1` day), clean base SHA, non-trivial failure mode. No retrospective selection of OCMA-favorable tasks. |
| **3** | **Comparable total budgets** | Identical per-task USD ceiling $K_{\max}$ and wall-clock ceiling $T_{\max}$ across `{A, B, C}`, counting **all** builder, independent reviewer, falsifier, coordination, and repair turns. |
| **4** | **Common external verification** | Identical deterministic test suites, analytical oracles, and local/CI gate scripts are exposed to `{A, B, C}` on each task $i$. Neither arm receives privileged oracle access during execution. |
| **5** | **Independent evaluation** | A blinded external evaluator (stripped of arm labels, formation traces, `PREE+GDSS` logs, and tool metadata) scores $V$ and downstream escapes $D$ from patch diffs and gate receipts alone. |
| **6** | **Decision-time adaptation telemetry** | Arm C computes $\operatorname{VOI}(a \mid E_t)$ **exclusively from pre-action observable evidence $E_t$ available at decision time $t$** (never retrospective outcomes) and logs every `PREE+GDSS` routing/escalation/switching event: `(task_id, step_id, evidence_summary, action_a, voi_est, cost_delta_usd, changed_patch, counterfactual_outcome_delta)`. |
| **7** | **Discrete statistical power & equivalence** | Exact discrete trinomial McNemar and calibrated discrete paired binary TOST equivalence bounds (Section 4) are pre-registered to distinguish **absence of evidence** from **evidence of equivalence**. |
| **8** | **Task contamination controls** | Base commits are exported without future git history; each `(task_id, arm)` runs in an isolated fresh workspace, temporary cache, and clean env; zero cross-arm message-bus, memory, or scratch sharing on the same task; pre-execution contamination audit verifies base SHA independence. |

---

## 4. Exact Discrete Paired Binary Power & Equivalence Analysis (`B vs C` Primary)

All binary task-outcome power and equivalence calculations below use the **exact discrete trinomial distribution** $(N_{10}, N_{01}, N_{\text{tie}}) \sim \mathrm{Multinomial}(N; p_{10}, p_{01}, 1 - p_{10} - p_{01})$ summed over all $\binom{N+2}{2}$ integer pairs $(n_{10}, n_{01})$ (never relying on uncalibrated continuous normal approximations).

### 4.1 Exact Discrete Two-Sided McNemar Power ($\alpha = 0.05$)

| Discordant Scenario ($\Delta V = p_{10} - p_{01}$, $p_d = p_{10}+p_{01}$) | $N=18$ | $N=24$ | $N=30$ | $N=36$ | $N=48$ | $N=72$ | $N=96$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| $\Delta V = 0.05,\; p_d = 0.25$ (`0.150 vs 0.100`) | 0.012 | 0.024 | 0.035 | 0.044 | 0.060 | 0.091 | 0.115 |
| $\Delta V = 0.10,\; p_d = 0.25$ (`0.175 vs 0.075`) | 0.029 | 0.063 | 0.097 | 0.130 | 0.192 | 0.318 | 0.423 |
| $\Delta V = 0.15,\; p_d = 0.25$ (`0.200 vs 0.050`) | 0.069 | 0.151 | 0.235 | 0.315 | 0.456 | 0.683 | **0.820** |
| $\Delta V = 0.20,\; p_d = 0.30$ (`0.250 vs 0.050`) | 0.151 | 0.283 | 0.403 | 0.506 | 0.675 | **0.874** | **0.954** |
| $\Delta V = 0.25,\; p_d = 0.35$ (`0.300 vs 0.050`) | 0.260 | 0.432 | 0.570 | 0.679 | **0.836** | **0.960** | **0.992** |

### 4.2 Exact Discrete Trinomial Paired Binary TOST Equivalence Power (at True $\Delta V = 0$, Boundary Type-I Error $\le 0.05$)

For each $N$ and equivalence margin $\pm \delta_V$, the Wald paired-difference critical value $z_{\mathrm{crit}}(N, \delta_V)$ is calibrated directly on the discrete grid so the exact maximum boundary Type-I error $\max_{p_{01}} P(\text{reject } H_0 \mid \Delta V = \delta_V) \le 0.05$.

| Margin $\pm \delta_V$ & Discordance $p_d$ | $N=24$ (Exact / Cont) | $N=36$ (Exact / Cont) | $N=48$ (Exact / Cont) | $N=72$ (Exact / Cont) | $N=96$ (Exact / Cont) |
| --- | ---: | ---: | ---: | ---: | ---: |
| $\pm 0.10$, $p_d = 0.10$ | 0.136 / 0.000 | 0.000 / 0.166 | 0.262 / 0.392 | 0.281 / 0.691 | 0.669 / 0.849 |
| $\pm 0.10$, $p_d = 0.15$ | 0.087 / 0.000 | 0.000 / 0.000 | 0.069 / 0.089 | 0.060 / 0.400 | 0.339 / 0.615 |
| $\pm 0.10$, $p_d = 0.20$ | 0.041 / 0.000 | 0.000 / 0.000 | 0.012 / 0.000 | 0.008 / 0.183 | 0.119 / 0.404 |
| $\pm 0.15$, $p_d = 0.10$ | 0.000 / 0.460 | 0.419 / 0.753 | 0.577 / 0.892 | **0.923** / 0.982 | **0.989** / 0.997 |
| $\pm 0.15$, $p_d = 0.15$ | 0.000 / 0.148 | 0.193 / 0.475 | 0.277 / 0.686 | 0.762 / 0.895 | **0.938** / 0.967 |
| $\pm 0.15$, $p_d = 0.20$ | 0.000 / 0.000 | 0.064 / 0.254 | 0.100 / 0.482 | 0.569 / 0.762 | **0.836** / 0.896 |
| $\pm 0.15$, $p_d = 0.25$ | 0.000 / 0.000 | 0.016 / 0.089 | 0.028 / 0.312 | 0.388 / 0.621 | 0.704 / 0.799 |

**Calibration, margin, & design consequences (`D96` preferred):**
1. **Preferred publication-grade design (`D96`):** **`D96` (`96` paired tasks = `288` executions across A/B/C)** is preferred over `D48` (`48` paired tasks = `144` executions). At $N=48$, McNemar has `83.6%` power only for a large `25 pp` jump (`45.6%` for `15 pp`, `19.2%` for `10 pp`). `D96` achieves `82.0%` McNemar power for `15 pp` and `83.6%` exact discrete $\pm 0.15$ TOST power ($p_d = 0.20$).
2. **Continuous vs. discrete calibration:** Continuous normal TOST severely overestimates discrete equivalence power (`0.482` continuous vs `0.100` exact at $N=48, \pm 0.15, p_d=0.20$). Before execution, $z_{\mathrm{crit}}$ must be calibrated densely over the **entire admissible null-space boundary** ($|\Delta V| = \delta_V$, $p_{01} \in [0, (1 - \delta_V)/2]$) to guarantee exact Type-I error $\le 0.05$.
3. **Scientifically justified margins:** Equivalence margins $\delta_V$ must be anchored to operational verification and cost significance prior to execution, never selected to chase achievable power.

---

## 5. `D96` Resource Budget, Task Availability, & Execution Feasibility (HELD)

| Resource / Constraint | `D48` (`48` tasks / `144` runs) | `D96` (`96` tasks / `288` runs, Preferred) |
| --- | --- | --- |
| **Execution API USD** (`~$0.02`–`$0.15`/run, Exp C / OCMA-2 rates) | `~$3`–`$22` | `~$6`–`$45` |
| **Independent review & blinded grading** | `~$8`–`$25` | `~$15`–`$50` |
| **Total API USD envelope (incl. dry run / contingencies)** | `~$15`–`$50` | **`~$25`–`$100`** |
| **Wall-clock & compute** | Multi-week natural queue | Multi-month natural queue across release cycles |
| **Natural task availability (`JaxFNE`, `JNWB`, `Jomission`)** | ~1–2 release cycles | ~2–4 release cycles (e.g., `JNWB` `0.2.20+`, `JaxFNE` post-`AdEx2Comp`, `Jomission` `CL1-T3+`) |

**Feasibility & anti-manufacturing rule:** Experiment D remains **`DO_NOT_EXECUTE`** while natural-work evidence matures. **Tasks MUST NOT be manufactured or split artificially to reach `N = 96`.**

**Remaining pre-execution qualifications (no protocol-development cycle needed now):**
- **Small-$K$ repository dependence:** With only `3` consumer repositories (`JaxFNE`, `JNWB`, `Jomission`), repository-stratified permutation and conventional cluster-robust inference may be unreliable under within-repository task correlation; inference must be qualified for small cluster count before execution.
- **Total cost accounting:** The `~$25–$100` API USD envelope is **not** total cost; pre-execution budgeting and post-hoc evaluation must include compute, verification, owner intervention, failed attempts, and elapsed wall-clock time.

---

## 6. Minimal Cost Telemetry (`WORK_SCROLL.md` Reuse) & Stopping Rules

- **Cost schema:** Reuse `WORK_SCROLL.md` `costs` (`tools/work_scroll.py:49` type annotation `Mapping[str, float | int | str] | None = None`, while runtime `validate_scroll` at `tools/work_scroll.py:147` accepts finite non-negative `int`/`float` only and rejects `str`/`bool` with `ValueError`) with numeric keys `{usd, tokens_total, wall_s}` (any qualitative `compute_note` goes in `notes`). Unavailable historical costs remain `null` / `UNKNOWN` (never retrofitted).
- **Pre-declared exclusions & stopping:** Only pre-execution blockers (upstream hold activated before start, base SHA invalidated, or infra outage) may be excluded as `EXCLUDED_PREFLIGHT`. Halt a block on budget breach, `> 20%` API/auth errors, or boundary violation.
- **Null/negative preservation:** All null ($B \approx C$) and negative results are preserved verbatim without post-hoc re-binning.

---

## 7. Pre-Qualification Sign-Off Checklist (Required Before Any Execution)

- [ ] Project owner lifts `DO_NOT_EXECUTE` and approves target prospective queues (`JaxFNE` / `JNWB` / `Jomission`) and design (`D96` preferred; `D48` only if large-effect / Pareto-efficiency scope is explicitly chosen).
- [ ] Frozen prospective intake manifest, decision-time adaptation policy $\pi(a \mid E_t)$, scientifically justified $\delta_V$, dense null-space $z_{\mathrm{crit}}$, $K_{\max}$, $T_{\max}$, and randomization seed committed prior to task 1.
- [ ] Adaptation telemetry JSONL schema, repository-stratified inference script, blinded evaluator, and contamination audit predicate verified on a 1-task dry run.
- [ ] Independent read-only review (`VERDICT: ACCEPT`) recorded on the frozen protocol SHA.
