# Deliverable 4 — `.dmlx` (`delta-mlx/v0.1`) Format & Preregistered Sweep Plan

**Package:** `dmlx-moe-delta` (`delta-mlx/v0.1`)
**Manifest schema:** [dmlx_format_v0.1.schema.json](dmlx_format_v0.1.schema.json) (`draft/2020-12`)
**Sweep configuration:** [sweep_plan_v1.json](sweep_plan_v1.json)
**Attribution:** HN
**Status:** Preregistered experimental protocol (no runs executed yet).

---

## 1. The `.dmlx` (`delta-mlx/v0.1`) Bundle Contract

A `.dmlx` bundle is a portable directory (or uncompressed archive) containing exactly:

- `manifest.json` — validated against [dmlx_format_v0.1.schema.json](dmlx_format_v0.1.schema.json)
- `delta.safetensors` — typed delta tensors referenced by `manifest.json`

### Required Safety & Reproducibility Guarantees

1. **Fail-closed base model pinning:** `manifest.json` records `base_model_id`, `config_sha256`, and `weights_manifest_sha256`. A loader **must abort** if any pin mismatches the target base checkpoint.
2. **Two supported encodings:**
   - **`sparse_mask`:** Coordinate-sparse tensor updates stored as flat indices + FP16/BF16 values (COO/CSR or packed bitmask + values), recording exact `density` and `nnz`.
   - **`low_rank_svd`:** Truncated SVD factors $A = U_r \Sigma_r \in \mathbb{R}^{m \times r}$, $B = V_r^\top \in \mathbb{R}^{r \times n}$ representing $\Delta W = A B$ at rank $r$.
3. **Frozen-module contract (`nnz == 0`):** Every tensor matching the frozen regex list (`router`, `gate` router projections, `engram`, `embed`, `lm_head`, `norm`) **must** have zero delta entries at both pack time and load time unless an explicit ablation flag (`allow_unfrozen_modules: true`) is set for Stage 3b.
4. **Linear scaling contract:**
   $$W(\alpha) = W_0 + \alpha \cdot \operatorname{decode}(\Delta), \qquad \alpha \in [0.0, 1.25].$$
5. **Quantization interaction rule (MLX):**
   - **Never** add decoded delta floats directly into packed 4-bit/8-bit quantized integer weights.
   - Use either **(a) merge-before-quantize** in FP16/BF16 (for static deployment) or **(b) additive runtime branch** $y = \operatorname{QLinear}(x) + \alpha \Delta(x)$ (strongly preferred during sweeps because it preserves $\alpha = 0$ bit-exact parity and avoids per-$\alpha$ re-quantization).

---

## 2. Six-Stage Preregistered Sweep (Stages 0–5)

Primary target model: `Qwen4-35B-A3B` `[assumed target; exact tensor names to be verified against the pinned checkpoint config prior to Stage 0]`. Open-weight fallback: `Qwen3-30B-A3B` or `Qwen3.5-35B-A3B` (standard MoE routed experts `experts.*.gate_proj|up_proj|down_proj`).

| Stage | Name | Grid / Manipulation | Split | Primary Diagnostics & Stop Rule |
|---|---|---|---|---|
| **Stage 0** | Parity & raw delta extraction | Check $\alpha = 0$ bit-exact greedy parity; extract raw $\Delta_{\text{tool}}$ and $\Delta_{\text{verify}}$ with frozen `router`/`engram`/`embed`/`lm_head`/`norm` | Smoke slice | **Gate:** 100% $\alpha = 0$ token match; `nnz == 0` on all frozen modules. |
| **Stage 1** | Representation compression (matched byte budget) | `sparse_mask` (magnitude, Fisher/activation-weighted, DARE baseline; $s \in \{0.001, 0.005, 0.01, 0.05\}$) vs. `low_rank_svd` ($r \in \{4, 8, 16, 32\}$) | `dev_sweep` | Report serialized byte size, reconstruction Frobenius error, and effective rank. Retain top-2 per family. |
| **Stage 2** | Linear $\alpha$-scaling sweep | $\alpha \in \{0.0, 0.25, 0.5, 0.75, 1.0, 1.25\}$ for retained candidates | `dev_sweep` | Track Pillar A–D scores + **routing JSD** vs. $\alpha = 0$. **Kill:** if no $\alpha > 0$ keeps Pillar A/B within tolerance while improving target $\ge +2\text{ pp}$, stop and re-diagnose data/extraction. |
| **Stage 3** | Mandatory controls & ablations | **(a) Null control:** norm- and support/spectrum-matched random-sign (preserves per-row/column sparsity) or shuffled-index (preserves global $\|\Delta\|_F$ and `nnz`) delta; **(b) Unfrozen-router ablation** (`allow_unfrozen_modules: true`); **(c) Module placement ablation** (routed experts only vs. shared expert only vs. routed + attention `v_proj`/`o_proj`) | `dev_sweep` | **Falsifier:** if null control matches target gain within 95% CI, halt promotion (`H3` falsified). |
| **Stage 4** | Pairwise composability sweep | $\theta_0 + \alpha_1 \Delta_{\text{tool}} + \alpha_2 \Delta_{\text{verify}}$ on $3 \times 3$ grid around $(\alpha_1^*, \alpha_2^*)$ | `dev_sweep` | Measure support overlap and additivity error $\varepsilon_{\text{comp}}$. If support overlap $> 5\%$ or $\varepsilon_{\text{comp}} > 0.02$, compare against TIES sign-election (`arXiv:2306.01708`). |
| **Stage 5** | Locked confirmatory gate | Single evaluation of top-1 `sparse_mask`, top-1 `low_rank_svd`, and top composed bundle vs. $\alpha = 0$ base | `locked_confirmatory` | Full `eval-suite-v1` promotion gate (Holm-Bonferroni, paired bootstrap $B = 10{,}000$, over-refusal guard). |

---

## 3. Compute & Memory Envelope (`[estimated]`)

Estimates for a 35B-total / 3B-active MoE base running locally via a 4-bit MLX runtime on Apple Silicon unified memory (e.g., 64–128 GB):

- **4-bit base model weights:** ~18–22 GB resident `[estimated]`.
- **`.dmlx` delta payload (≤ 1% of routed experts):** ~100–600 MB in FP16/BF16 `[estimated]`.
- **Runtime KV cache + additive low-rank branch overhead:** ~2–6 GB for evaluation batches `[estimated]`.
- **Wall-time dominance:** Autoregressive evaluation (`LiveCodeBench`, `SWE-bench Verified`, `tau2_bench`) dominates total wall time; `Stage 1`–`Stage 4` therefore stay strictly on `dev_sweep` before running `locked_confirmatory` once in `Stage 5`.

Exact throughput, memory peak, and runtime numbers will replace `[estimated]` placeholders once Stage 0 receipts are recorded.
