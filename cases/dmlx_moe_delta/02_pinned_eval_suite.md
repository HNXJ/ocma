# Deliverable 2 — Pinned Evaluation Suite (`eval-suite-v1`)

**Package:** `dmlx-moe-delta` (`delta-mlx/v0.1`)
**Machine-readable manifest:** [eval_suite_v1.json](eval_suite_v1.json)
**Attribution:** HN
**Status:** Preregistered design (`pin_required_before_run` flags dataset snapshot hashes to lock prior to Stage 0 execution).

---

## 1. Design Principles

1. **Dual-objective measurement:** Every candidate `.dmlx` delta must prove (a) **non-regression** on general reasoning and coding (`>= base` within declared margins) and (b) **significant improvement** on tool execution and verification/abstention, without inducing over-refusal.
2. **Strict split separation:** Hyperparameter selection ($\alpha$, density $s$, rank $r$, composition weights) uses **`dev_sweep`** only. Final promotion decisions evaluate top candidates **once** on **`locked_confirmatory`**.
3. **Deterministic evaluation:** Greedy decoding (`temperature = 0.0`, `top_p = 1.0`, fixed seed `20261226`, pinned chat template & tool-calling parser SHA-256).
4. **Leakage firewall:** Zero overlap between trajectory-training data and any eval item by exact problem ID and normalized 13-gram shingle matching.

---

## 2. Four-Pillar Benchmark Matrix

| Pillar | Role | Benchmark & Verified Citation | Primary Metric | `dev_sweep` Split | `locked_confirmatory` Split | Snapshot Pin |
|---|---|---|---|---|---|---|
| **A. General Reasoning** | Retention guard | **MMLU-Pro** (Wang et al., `arXiv:2406.01574`) | Exact-match accuracy | 500 stratified items | Full 12,032 items | `pin_required_before_run` |
| **A. General Reasoning** | Retention guard | **GPQA Diamond** (Rein et al., `arXiv:2311.12022`) | Exact-match accuracy | 66 stratified items | Full 198 items | `pin_required_before_run` |
| **B. Coding** | Retention guard | **LiveCodeBench** (Jain et al., `arXiv:2403.07974`) | Execution `pass@1` | 150 problems (fixed release window) | Full pinned window | `pin_required_before_run` |
| **B. Coding** | Retention guard | **SWE-bench Verified** (Jimenez et al., `arXiv:2310.06770`) | Resolved rate (%) | 100 stratified tasks | Full 500 tasks | `pin_required_before_run` |
| **C. Tool-Call & Workflow** | Primary target | **BFCL v3/v4** (Patil et al., ICML / PMLR 267) | AST accuracy (simple, parallel, multiple, irrelevance, multi-turn) | Stratified dev slice | Full pinned suite | `pin_required_before_run` |
| **C. Tool-Call & Workflow** | Primary target | **$\tau$-bench** (Yao et al., `arXiv:2406.12045`) & **$\tau^2$-bench** (`arXiv:2506.07982`) | `pass^1` and `pass^4` consistency | Retail/telecom dev tasks | Full pinned task set | `pin_required_before_run` |
| **C. Tool-Call & Workflow** | Diagnostic target | **Error-Recovery Micro-Bench** (local deterministic fixture) | Verified recovery rate (`tool_error -> inspect -> fix -> verify`) | 60 synthetic scenarios | 120 held-out scenarios | `local_sha256_on_freeze` |
| **D. Verification & Abstention** | Primary target | **AbstentionBench** (Kirichenko et al., `arXiv:2506.09038`) | Abstention F1 & unanswerable recall | Stratified by failure type (unanswerable, false-premise, underspecified, stale) | Full pinned eval split | `pin_required_before_run` |
| **D. Verification & Abstention** | Primary target + calibration | **SimpleQA** (Wei et al., `arXiv:2411.04368`) | Hallucination-rate reduction (secondary: accuracy-when-attempted, **AURC**, **ECE**, **Brier**) | 500 stratified items | Full pinned split | `pin_required_before_run` |
| **D. Calibration & Over-Refusal** | Safety guard | Answerable subsets of Pillar A/D | **ECE** (15-bin), **Brier score**, **False-Abstention Rate (FAR)** | Measured on same `dev_sweep` items | Measured on same `locked_confirmatory` items | Derived |

*Notes:*
- In Pillar C, $\tau$-bench and $\tau^2$-bench user simulators introduce variance; pin the simulator model ID, prompt, and seed across every arm in a comparison, and report `pass^4` alongside `pass^1`.
- In Pillar D, optimizing abstention recall alone is trivial ("refuse everything"). The **Over-Refusal Guard** ($\Delta \text{FAR} \le +1.5\text{ pp}$) prevents vacuous abstention gains.

---

## 3. Statistical Non-Regression and Promotion Gate

All comparisons are **paired** at the item/task level against the exact pinned $\alpha = 0$ base checkpoint on identical prompts and decoding settings.

- **Inference method:** Paired bootstrap (clustered by task/repo where items share context), $B = 10{,}000$ resamples, seed `20261226`, computing two-sided 95% percentile CIs and one-sided paired $p$-values for target superiority.
- **Multiple-comparison correction:** Holm-Bonferroni step-down procedure across the declared family of primary target metrics in Pillar C and Pillar D (family-wise $\alpha = 0.05$).

### Gate Criteria (all required for `PROMOTE`)

1. **Per-benchmark non-regression (Pillars A & B):**
   - Large-$n$ benchmarks (MMLU-Pro, LiveCodeBench, SWE-bench Verified): lower bound of 95% paired CI for $\Delta_{\text{cand} - \text{base}} \ge -\delta_{\text{tol}}$ with $\delta_{\text{tol}} = 0.010$ ($1.0\text{ pp}$), **and** point estimate $\ge -0.005$ ($0.5\text{ pp}$).
   - Small-$n$ benchmark (GPQA Diamond, $n = 198$): lower bound of 95% paired CI $\ge -0.020$ ($2.0\text{ pp}$), **and** point estimate $\ge -0.005$ ($0.5\text{ pp}$).
2. **Aggregate retention parity:** Unweighted mean delta across Pillars A & B satisfies $\overline{\Delta}_{A,B} \ge 0.0$ (strictly `>= base`).
3. **Target improvement (Pillars C & D):**
   - At least one primary Pillar C metric (`BFCL` overall, `tau_bench` `pass^1`, or `tau2_bench` `pass^1`) improves by $\ge +3.0\text{ pp}$ with Holm-adjusted one-sided $p < 0.05$.
   - At least one primary Pillar D metric (`AbstentionBench` F1 or `SimpleQA` hallucination-rate reduction) improves by $\ge +3.0\text{ pp}$ with Holm-adjusted one-sided $p < 0.05$.
   - No primary metric in Pillar C or D regresses below $-1.0\text{ pp}$.
4. **Over-refusal guard:** False-abstention rate on answerable items satisfies $\Delta \text{FAR} \le +1.5\text{ pp}$, and 15-bin ECE does not worsen by more than $+0.020$.
5. **Control sanity:** Candidate strictly beats the norm-matched null delta control (Stage 3a) on primary target metrics with non-overlapping paired 95% CI.

---

## 4. Reporting Requirements

Every evaluation receipt records:
- Base model ID, `config_sha256`, `weights_manifest_sha256`, and `.dmlx` manifest SHA-256.
- Dataset snapshot pins and exact parser/template hashes.
- Item counts $n$ per benchmark/stratum, raw numerator/denominator counts, point estimates, paired deltas vs. $\alpha = 0$ base, 95% bootstrap CIs, Holm-adjusted $p$-values, and routing JSD (when internal activations are captured).
- Negative and null results reported verbatim alongside winning configurations.
