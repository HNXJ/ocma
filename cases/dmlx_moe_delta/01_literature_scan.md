# Deliverable 1 — Literature Scan: MoE Task Vectors, Sparse vs. Low-Rank Deltas, and Retention Bounds

**Package:** `dmlx-moe-delta` (`delta-mlx/v0.1`)
**Attribution:** HN
**Scope:** Verified literature grounding and derived analytical envelopes for specializing a pinned sparse MoE base model (`Qwen4-35B-A3B` `[assumed target]`; open-weight fallback `Qwen3-30B-A3B` / `Qwen3.5-35B-A3B`) via minimal, composable weight deltas $\Delta = \theta_{\text{spec}} - \theta_0$.

---

## 1. MoE Task Vectors and Composable Weight Deltas

A **task vector** (Ilharco et al., ICLR 2023, `arXiv:2212.04089`) defines a behavioral edit directly in parameter space as:

$$\tau = \theta_{\text{ft}} - \theta_0, \qquad \theta(\alpha) = \theta_0 + \alpha \tau.$$

Linear arithmetic across multiple independently extracted task vectors ($\theta_0 + \sum_i \alpha_i \tau_i$) succeeds when the underlying model operates in an approximately linear tangent regime around $\theta_0$ (*Task Arithmetic in the Tangent Space*, Ortiz-Jimenez et al., NeurIPS 2023, `arXiv:2305.12827`). Outside that regime, nonlinear interactions and **weight interference** degrade both base retention and target transfer.

Three mechanisms dominate practical task-vector merging and sparsification:

| Method | Mechanism | Key Citation | Implication for `delta-mlx/v0.1` |
|---|---|---|---|
| **Task Arithmetic** | Linear scaling $\theta_0 + \alpha \sum_i \tau_i$ | Ilharco et al., ICLR 2023 (`arXiv:2212.04089`) | Defines the baseline linear composition interface in `.dmlx` manifests. |
| **TIES-Merging** | Trim small magnitudes, elect dominant sign per coordinate, average agreeing updates | Yadav et al., NeurIPS 2023 (`arXiv:2306.01708`) | Primary fallback resolver in Stage 4 if $\Delta_{\text{tool}}$ and $\Delta_{\text{verify}}$ overlap exceeds 5% coordinate support. |
| **DARE** | Randomly drop fraction $p$ of delta entries and rescale survivors by $(1 - p)^{-1}$ | Yu et al., ICML 2024 (`arXiv:2311.03099`) | Included as a sparsification baseline against magnitude and Fisher/activation-weighted `sparse_mask`. |
| **Task Vector Bases** | Factor localized task vectors into reusable low-rank/sparse bases | `arXiv:2504.02668` | Supports comparing shared-basis low-rank encoding against coordinate-sparse deltas. |
| **Provable Task Vector Editing** | Theoretical guarantees on when sparse/low-rank task vectors preserve task editing | `arXiv:2505.21045` | Motivates reporting spectral and support statistics alongside downstream eval metrics. |

---

## 2. Sparse (`sparse_mask`) vs. Low-Rank (`low_rank_svd`) Expert Deltas

Empirical work distinguishes **forgetting-resistance**, **learning capacity**, and **intrinsic update geometry** across sparse and low-rank parameterizations:

- **Low-rank updates (`low_rank_svd` / LoRA):** Biderman et al. (*LoRA Learns Less and Forgets Less*, TMLR 2024, `arXiv:2405.09673`) show that low-rank adaptation regularizes forgetting on out-of-domain tasks because full fine-tuning produces perturbations with 10–100× higher effective rank, while underperforming full fine-tuning on heavy new-domain acquisition. Orthogonal subspace constraints (e.g., O-LoRA, Wang et al., `arXiv:2310.14152`) explicitly restrict new updates to directions orthogonal to previously learned subspaces to reduce cross-task interference.
- **Sparse updates (`sparse_mask`):** *Continual Learning via Sparse Memory Finetuning* (Lin et al., `arXiv:2510.15103`) shows that updating only a small, input-activated subset of key-value memory parameters sharply reduces catastrophic forgetting relative to dense full fine-tuning and standard LoRA. Complementary evidence from RL post-training (`arXiv:2507.17107`) indicates that RL updates naturally concentrate in a sparse subnetwork (~5–30% of weights) sufficient to recover target gains.
- **Optimization sensitivity:** Retention depends not only on parameterization but also on optimization hyperparameters (e.g., learning rate and batch size; `arXiv:2611.34579`), so delta extraction (`Stage 0`) must log exact training hyperparameters and seeds alongside the raw $\Delta$.
- **MoE-specific adapter allocation:**
  - **LoRAMoE** (Dou et al., `arXiv:2312.09979`): plugs multiple low-rank experts behind a gating network over a frozen backbone to alleviate world-knowledge forgetting.
  - **MoLA** (Gao et al., `arXiv:2402.08562`): allocates variable numbers of LoRA experts across transformer layers, showing depth-dependent capacity needs (higher/later layers often benefit from more adapter capacity).
  - **MoE-Sieve** (`arXiv:2603.24044`): profiles expert routing on a calibration set before placing LoRA modules, concentrating adaptation on routed pathways actually exercised by the target distribution.

### Structural Comparison (`sparse_mask` vs. `low_rank_svd`)

| Dimension | `sparse_mask` (COO/CSR or bitmask + values) | `low_rank_svd` ($A = U_r \Sigma_r,\; B = V_r^\top$) |
|---|---|---|
| **Storage at matched params** | Extra index overhead (uint16/uint32 or bitmask + FP16/BF16 values) | Contiguous dense factors $(m + n) r$ FP16/BF16 values; zero index overhead |
| **Effective rank** | Can remain high-rank even at $s = 0.5\%$–$1\%$ density | Hard-capped at $r$ per matrix |
| **Linear composition** | Low interference when supports are approximately disjoint; sign conflicts handled by TIES | Cleanly additive when column/row subspaces are approximately orthogonal; cross-terms grow when principal angles shrink |
| **Quantized MLX runtime** | Requires fp16/bf16 merge before re-quantizing or sparse scatter-add kernel | Fast additive runtime branch $y = \text{QLinear}(x) + \alpha A (B x)$ without touching packed base weights |
| **Primary failure mode** | Dropping critical dense/low-magnitude synergistic coordinates; high DARE variance at extreme sparsity | Underfitting high-rank behavioral edits (e.g., strict tool-schema formatting + multi-step recovery) |

---

## 3. Freezing `router`, `engram`, and `embed`

The `delta-mlx/v0.1` contract freezes three parameter families by default (`nnz == 0` verified at pack and load time):

1. **MoE Router (`router` / `gate` weights):** Discrete Top-$k$ gating over softmax logits is discontinuous with respect to small perturbations. Model merging and naive fine-tuning induce **routing breakdown**, misrouting tokens across experts and degrading base capabilities (*When Model Merging Breaks Routing: Training-Free Calibration for MoE*, `arXiv:2606.01255`, which addresses breakdown via Hessian-Aware Router Calibration). Freezing the router keeps the base routing partition intact on unchanged hidden states and eliminates expert-collapse risk during small-delta specialization.
   - *Caveat:* Freezing router weights does **not** guarantee zero routing drift, because upstream layer deltas alter the hidden state $h_\ell$ fed into router $\ell$. Therefore `Stage 2` explicitly monitors routing Jensen-Shannon divergence (JSD) against the $\alpha = 0$ base.
2. **Conditional Memory / Lookup Tables (`engram` / N-gram tables):** DeepSeek's *Engram* (*Conditional Memory via Scalable Lookup: A New Axis of Sparsity for Large Language Models*, Cheng et al., `arXiv:2601.07372`) introduces $O(1)$ deterministic N-gram embedding lookup tables alongside sparse MoE compute, reporting a U-shaped allocation trade-off (~20–25% of sparse capacity in static memory, ~75–80% in MoE experts). Because Engram tables serve as deterministic factual memory and rely on token-addressable prefetching (often offloaded to host memory), mutating them risks corrupting static factual recall and breaking system prefetch assumptions.
3. **Token Embeddings, Output Head, and Layer Norms (`embed`, `lm_head`, `norm`):** Freezing `embed`/`lm_head` preserves base vocabulary geometry, output calibration, and logit scale, reducing unnecessary drift on abstention probabilities and out-of-domain reasoning benchmarks.

---

## 4. Analytical Retention and Composability Bounds

> **Epistemic tag:** `[derived analytical envelope]` — Elementary operator-norm and second-order Taylor bounds derived from first principles for the frozen-router regime. They motivate the sweep diagnostics; they are **not** tight PAC guarantees on autoregressive task accuracy.

### 4.1 Frozen-Router Single-Layer Output Perturbation

Consider a linear projection inside a sparse MoE layer with base expert matrices $\{W_{0,e}\}_{e=1}^E$, Top-$k$ routed set $S_k(x)$ with normalized gate weights $p_e(x) \ge 0$, $\sum_{e \in S_k(x)} p_e(x) = 1$, and frozen router parameters. (For gated SwiGLU expert blocks, the same bound holds per linear projection or for the full expert multiplied by the activation Lipschitz constant.) For an expert delta $\Delta W_e$ scaled by $\alpha \in \mathbb{R}$, holding the incoming hidden state $x \in \mathbb{R}^d$ fixed:

$$\|f_{\theta_0 + \alpha \Delta}(x) - f_{\theta_0}(x)\|_2 \le |\alpha| \sum_{e \in S_k(x)} p_e(x) \|\Delta W_e x\|_2 \le |\alpha| \max_{e \in S_k(x)} \|\Delta W_e\|_{\text{op}} \|x\|_2.$$

If $P_{\mathcal{B}}$ denotes the **spectral orthogonal projector** onto the top eigenvectors of the base-distribution input covariance $\Sigma_e = \mathbb{E}_{x \sim \mathcal{B}_e}[xx^\top]$ (so that the cross-term vanishes via $P_{\mathcal{B}} \Sigma_e (I - P_{\mathcal{B}}) = 0$), the expected squared output shift obeys:

$$\mathbb{E}_{x \sim \mathcal{B}_e}\!\left[\|\alpha \Delta W_e x\|_2^2\right] = \alpha^2 \operatorname{tr}\!\left(\Delta W_e \Sigma_e \Delta W_e^\top\right) \le \alpha^2 \|\Delta W_e P_{\mathcal{B}}\|_{\text{op}}^2 \operatorname{tr}\!\left(P_{\mathcal{B}} \Sigma_e P_{\mathcal{B}}\right) + \alpha^2 \|\Delta W_e (I - P_{\mathcal{B}})\|_{\text{op}}^2 \lambda_{\perp},$$

where $\lambda_{\perp} := \operatorname{tr}\!\left((I - P_{\mathcal{B}}) \Sigma_e (I - P_{\mathcal{B}})\right)$ is the residual trace energy outside the dominant base eigenspace. (For a general non-spectral orthogonal projector, the cross-term contributes up to an additional factor of $2$ by $(a+b)^2 \le 2a^2 + 2b^2$.) Hence a delta concentrated in low-variance directions of $\Sigma_e$ yields small functional drift on base inputs even when $\|\Delta W_e\|_F$ is non-trivial.

### 4.2 Second-Order Fisher Retention Envelope

Expanding the base-distribution loss $\mathcal{L}_{\text{base}}(\theta_0 + \alpha \Delta)$ around a well-trained base checkpoint $\theta_0$:

$$\Delta \mathcal{L}_{\text{base}}(\alpha) \approx \alpha \, g_{\text{base}}^\top \Delta + \frac{1}{2} \alpha^2 \, \Delta^\top F_{\text{base}} \Delta,$$

where $g_{\text{base}} = \nabla \mathcal{L}_{\text{base}}(\theta_0)$ and $F_{\text{base}}$ is the empirical Fisher / Gauss-Newton curvature matrix. When $\theta_0$ is near stationary on $\mathcal{B}$, the quadratic curvature term dominates, producing approximately parabolic retention loss in $\alpha$ until higher-order terms or upstream routing drift dominate.

### 4.3 Pairwise Composability Cross-Term

For two deltas $\Delta_1 = \Delta_{\text{tool}}$ and $\Delta_2 = \Delta_{\text{verify}}$ applied as $\theta(\alpha_1, \alpha_2) = \theta_0 + \alpha_1 \Delta_1 + \alpha_2 \Delta_2$, under routing invariance $S_k(x)$:

$$\Delta \mathcal{L}_{\text{base}}(\alpha_1, \alpha_2) \approx \Delta \mathcal{L}_{\text{base}}(\alpha_1, 0) + \Delta \mathcal{L}_{\text{base}}(0, \alpha_2) + \alpha_1 \alpha_2 \, \Delta_1^\top F_{\text{base}} \Delta_2.$$

The cross-term $\alpha_1 \alpha_2 \, \Delta_1^\top F_{\text{base}} \Delta_2$ vanishes (up to diagonal Fisher approximation) when:
- **Sparse regime (`sparse_mask`):** $\operatorname{supp}(\Delta_1) \cap \operatorname{supp}(\Delta_2) = \emptyset$, or
- **Low-rank regime (`low_rank_svd`):** $\Delta_1$ and $\Delta_2$ occupy mutually $F_{\text{base}}$-orthogonal subspaces.

When both deltas modify overlapping coordinates or aligned principal subspaces, **additivity error**

$$\varepsilon_{\text{comp}}(\alpha_1, \alpha_2) = \left| \bigl(M(\theta_0 + \alpha_1 \Delta_1 + \alpha_2 \Delta_2) - M(\theta_0)\bigr) - \bigl(M(\theta_0 + \alpha_1 \Delta_1) - M(\theta_0)\bigr) - \bigl(M(\theta_0 + \alpha_2 \Delta_2) - M(\theta_0)\bigr) \right|$$

becomes measurable on `dev_sweep`, triggering TIES sign-election testing in Stage 4.

---

## 5. Falsifiable Hypotheses (`H1`–`H5`)

| ID | Hypothesis | Discriminating Test | Falsifier |
|---|---|---|---|
| **H1 (Sparsity vs. Low-Rank Trade-off)** | At matched serialized byte budget (≤ 1% of routed expert bytes), Fisher/activation-weighted `sparse_mask` achieves better base retention per unit tool/abstention gain than `low_rank_svd` when updates require high effective rank, whereas `low_rank_svd` dominates on quantized additive runtime latency and ultra-low budgets ($r \le 8$). | Stage 1 & Stage 5 matched-budget comparison on `eval_suite_v1` | `low_rank_svd` strictly dominates both retention and target metrics at all tested budgets. |
| **H2 (Frozen-Router Stability)** | Freezing `router`, `engram`, and `embed` keeps base-distribution routing JSD lower and yields tighter retention CIs on MMLU-Pro/GPQA than an unfrozen-router control, at minor cost to target gain. | Stage 3b unfrozen-router ablation vs. Stage 2 frozen baseline | Unfrozen router matches or improves retention CIs **and** strictly beats target gains by $\ge 2\text{ pp}$. |
| **H3 (Non-Vacuity of Structured Delta)** | Extracted deltas $\Delta_{\text{tool}}$ and $\Delta_{\text{verify}}$ outperform norm- and support-matched random-sign / shuffled-index null deltas on all primary target metrics. | Stage 3a null control | Null delta achieves comparable target gain within 95% CI (would indicate generic perturbation/noise effect). |
| **H4 (Linear $\alpha$ Monotonicity & Crossover)** | Target gain rises with $\alpha \in [0, 1]$ while retention loss stays near zero for small $\alpha$, exhibiting an interior Pareto-optimal $\alpha^* \in (0, 1.25]$ before quadratic curvature / routing drift degrades retention. | Stage 2 $\alpha$-scaling sweep | No $\alpha > 0$ satisfies non-regression across Pillars A–B while achieving $\ge +3\text{ pp}$ on Pillars C–D. |
| **H5 (Pairwise Composability)** | Combining $\Delta_{\text{tool}}$ and $\Delta_{\text{verify}}$ linearly at $(\alpha_1^*, \alpha_2^*)$ retains $\ge 80\%$ of each individual delta's target gain with support overlap $\le 5\%$ (or bounded additivity error $\varepsilon_{\text{comp}}$). | Stage 4 $3 \times 3$ composition grid + TIES fallback | Linear composition loses $> 50\%$ of either single-delta gain or breaches the Pillar A/B non-regression gate. |
