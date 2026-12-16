# OCMA-3 Experiments A & B — Mechanism Qualification Report (2026-12-05)

- **Receipts:** `96` valid (`48` instances, uniform `claude-haiku-5-5`; excluded `api_error` rows=0, deduplicated=0), total cost `$0.7429`, `budget_exhausted=0`, `timed_out=0`.
- **Mean Costs:** falsifier $\bar c_Y = \$0.0051$/trial; conditional repair $\bar c_{\text{rep}} = \$0.0050$/escalation (`n=51`).

## Experiment A — Frozen Defective Implementations (`N_A=24` instances, `n=48` trials)

| Metric | Trial Level (`n=48` unless noted) | Exact 95% Clopper-Pearson CI |
|---|---|---|
| Falsifier Sensitivity ($\mathrm{TPR}$) | 42/48 (0.8750) | [0.7475, 0.9527] |
| Causal Sensitivity ($\mathrm{TPR}_{\text{causal}}$) | 39/48 (0.8125) | [0.6737, 0.9105] |
| Bogus Counterexample Rate | 3/48 (0.0625) | [0.0131, 0.172] |
| Invalid-Test Filter Rate | 0/48 (0.0000) | [0.0, 0.074] |
| Module Localization Rate | 43/48 (0.8958) | [0.7734, 0.9653] |
| Valid Counterexample on Single-Defect Instance | 20/26 (0.7692) | [0.5635, 0.9103] |
| Conditional Repair Rate ($r_{\text{cond}}$) | 41/42 (0.9762) | [0.8743, 0.9994] |
| Unconditional Rescue Rate ($r_{\text{uncond}}$) | 41/48 (0.8542) | [0.7224, 0.9393] |
| S1 Critical Defect Elimination | 35/36 (0.9722) | [0.8547, 0.9993] |
| Instance-Level Any-Escalated (`n=24`) | 21/24 (0.8750) | [0.6764, 0.9734] |
| Instance-Level Any-Rescued (`n=24`) | 21/24 (0.8750) | [0.6764, 0.9734] |

## Experiment B — Frozen Correct Implementations (`N_B=24` instances, `n=48` trials)

| Metric | Trial Level (`n=48` unless noted) | Exact 95% Clopper-Pearson CI |
|---|---|---|
| Falsifier Specificity ($1 - \mathrm{FPR}$) | 39/48 (0.8125) | [0.6737, 0.9105] |
| False Escalation Rate ($\mathrm{FPR}$) | 9/48 (0.1875) | [0.0895, 0.3263] |
| Bogus Counterexample Rate | 9/48 (0.1875) | [0.0895, 0.3263] |
| Invalid-Test Filter Rate | 0/48 (0.0000) | [0.0, 0.074] |
| Conditional Regression Rate ($h_{\text{cond}}$) | 0/9 (0.0) | [0.0, 0.3363] |
| Unconditional Regression Rate ($h_{\text{uncond}}$) | 0/48 (0.0000) | [0.0, 0.074] |
| Instance-Level Any-Escalated (`n=24`) | 6/24 (0.2500) | [0.0977, 0.4671] |

*Note: Trial-level CIs treat 2 seeds per instance as independent; instance-level cluster summaries are reported alongside. For `reference_patch` instances in Experiment B (`16/24`), any counterexample fails reference validation and is classified bogus.*

## Decision-Theoretic Plug-In Thresholds & Value of Information

| $\lambda$ | $p^*_{\text{cond}}(\lambda)$ | $p^*(Y=1,\lambda)$ | $\Delta U_{\text{cond}}(p_0=0)$ | $\Delta U_{\text{cond}}(p_0=1)$ |
|---|---|---|---|---|
| 0 | 0.0 | 0.0 | -0.0000 | +0.8542 |
| 10 | 0.0735 | 0.051 | -0.0603 | +0.7597 |
| 25 | 0.196 | 0.1275 | -0.1507 | +0.6179 |
| 50 | 0.4412 | 0.2549 | -0.3014 | +0.3817 |

### Empirical VOI Grid (vs `never_escalate` baseline; `derived` blind comparator shown separately)

| $\lambda$ | $p_0$ | $P(Y=1)$ | $P(\text{def}\mid Y=1)$ | $\Delta U_{\text{cond}}$ | $\mathrm{VOI}$ (vs never) | $\mathrm{VOI}$ (vs blind) |
|---|---|---|---|---|---|---|
| 0 | 0.05 | 0.2219 | 0.1972 | +0.0427 | +0.0488 | +0.0000 |
| 0 | 0.15 | 0.2906 | 0.4516 | +0.1281 | +0.1464 | +0.0000 |
| 0 | 0.30 | 0.3937 | 0.6667 | +0.2562 | +0.2929 | +0.0000 |
| 0 | 0.50 | 0.5312 | 0.8235 | +0.4271 | +0.4881 | +0.0000 |
| 25 | 0.05 | 0.2219 | 0.1972 | -0.1122 | -0.1122 | -0.1122 |
| 25 | 0.15 | 0.2906 | 0.4516 | -0.0354 | -0.0354 | -0.0574 |
| 25 | 0.30 | 0.3937 | 0.6667 | +0.0799 | +0.0799 | -0.0885 |
| 25 | 0.50 | 0.5312 | 0.8235 | +0.2336 | +0.2363 | -0.1273 |
| 50 | 0.05 | 0.2219 | 0.1972 | -0.2672 | -0.2547 | -0.2547 |
| 50 | 0.15 | 0.2906 | 0.4516 | -0.1989 | -0.1989 | -0.1989 |
| 50 | 0.30 | 0.3937 | 0.6667 | -0.0964 | -0.0964 | -0.1404 |
| 50 | 0.50 | 0.5312 | 0.8235 | +0.0402 | +0.0402 | -0.1990 |

## Scientific Disposition

- **Falsifier sensitivity & causal localization (Exp A):** Observed $\mathrm{TPR} = 42/48$ (`0.8750`), causal $\mathrm{TPR} = 39/48$ (`0.8125`), conditional repair $r_{\text{cond}} = 41/42$, unconditional rescue $r_{\text{uncond}} = 41/48$ (`0.8542`).
- **Falsifier specificity & safety (Exp B):** Observed specificity = `39/48` (`0.8125`), unconditional regression $h_{\text{uncond}} = 0/48$ (`0.0000`).
- **Decision-theoretic regime ($\lambda=25$):** Break-even defect prior $p^*_{\text{cond}}(25) = 0.196$; positive $\mathrm{VOI}$ vs `never_escalate` observed at $p_0 \in [0.2, 0.3, 0.5]$.
- **Confirmatory status:** **BLOCKED**. Experiments A & B characterize the mechanism on frozen synthetic patches; generalization to authentic repositories requires **Experiment C**.
