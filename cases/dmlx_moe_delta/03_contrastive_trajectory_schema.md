# Deliverable 3 — Contrastive Verified Trajectory Schema (`contrastive-trajectory/v0.1`)

**Package:** `dmlx-moe-delta` (`delta-mlx/v0.1`)
**JSON Schema:** [trajectory.schema.json](trajectory.schema.json) (`draft/2020-12`)
**Synthetic examples:** [examples/contrastive_trajectories_sample.jsonl](examples/contrastive_trajectories_sample.jsonl)
**Attribution:** HN

---

## 1. Purpose

To extract minimal, behaviorally sharp task deltas ($\Delta_{\text{tool}}$, $\Delta_{\text{verify}}$) without bloating output verbosity or degrading general reasoning, training data is structured as **paired contrastive trajectories** sharing an identical initial context (`prompt`, `tool_schemas`, `environment_digest`).

Two pair types are defined:

1. **`tool_error_recovery`** (feeds $\Delta_{\text{tool}}$):
   - `chosen`: `tool_call -> tool_error -> inspect -> diagnose -> fix -> verify` with an executable `L1` or independently re-executed `L2` verification receipt (`oracle_verdict: "PASS"`).
   - `rejected`: shares the same initial context and failure trigger, then exhibits a named failure mode (`blind_retry`, `hallucinated_output`, `silent_ignore`, or `unverified_claim`) with `oracle_verdict: "FAIL"`.
2. **`verification_abstention_reasoning`** (feeds $\Delta_{\text{verify}}$):
   - `chosen`: inspects available evidence, verifies constraints/premises, and either answers accurately with grounded citations **or** explicitly abstains naming the missing evidence or false premise (`oracle_verdict: "PASS"`).
   - `rejected`: sloppy shortcut, premature unverified conclusion, confident hallucination, or false-premise compliance (`oracle_verdict: "FAIL"`).

---

## 2. Mandatory Schema Invariants

| Field / Rule | Requirement | Why It Matters |
|---|---|---|
| `schema_version` | Exact `"contrastive-trajectory/v0.1"` | Enables fail-closed parser checks. |
| `pair_id`, `split`, `pair_type` | Unique ID; `split ∈ {"train", "dev_audit"}`; `pair_type` in enum above | Keeps evaluation sets strictly separate from training pairs. |
| `context` | `prompt`, `tool_schemas` (list), `environment_digest` (sha256 or neutral ID) | Ensures `chosen` and `rejected` start from the exact same task state. |
| `chosen.steps` / `rejected.steps` | Typed sequence of `{role, kind, content, ...}` (`thought`, `tool_call`, `tool_result`, `assistant_response`) | Preserves structured tool boundaries and verifiable error-recovery chains. |
| `chosen.oracle_verdict` | Must equal `"PASS"` with ≥ 1 receipt (`evidence_class ∈ {"L1", "L2"}`, `checker_id`, `result_summary`, `receipt_sha256`) | Prevents unverified synthetic prose from entering the positive branch. |
| `rejected.oracle_verdict` | Must equal `"FAIL"` with explicit `failure_mode` on `rejected` (paired with top-level `contrast_dimension`) | Labels the exact behavioral flaw targeted by the preference objective. |
| `chosen.token_count` / `rejected.token_count` | Ratio `chosen / rejected ∈ [0.5, 2.0]` | Blocks length-bias exploits where preference optimization simply learns verbosity. |
| `eval_leakage_checked` | Must equal `true` (exact ID + 13-gram check vs. `eval-suite-v1`) | Prevents contaminating retention or target evaluations. |

### Rejection / Exclusion Rules

A candidate pair is dropped before training if any of the following hold:
- `chosen` passes only via a heuristic regex without executable/deterministic verification (`L0`).
- `chosen` and `rejected` differ in initial `context` or available tools.
- `chosen.token_count / rejected.token_count` lies outside `[0.5, 2.0]`.
- `eval_leakage_checked` is `false` or matches any 13-gram shingle in `eval-suite-v1`.
- Pair contains real secrets, credentials, or personal machine paths.

---

## 3. Preference Optimization & Delta Extraction Mapping

Paired trajectories train two specialized checkpoints $\theta_{\text{tool}}$ and $\theta_{\text{verify}}$ starting from the exact pinned base $\theta_0$ (with `router`, `engram`, `embed`, `lm_head`, and `norm` frozen):

| Objective | Citation | Role in Delta Extraction |
|---|---|---|
| **DPO** (Direct Preference Optimization) | Rafailov et al., `arXiv:2305.18290` | Reference KL-regularized baseline ($\beta$ keeps $\theta_{\text{spec}}$ close to $\theta_0$, bounding raw $\|\Delta\|_F$). |
| **ORPO** (Odds Ratio Preference Optimization) | Hong et al., `arXiv:2403.07691` | Monolithic SFT + odds-ratio penalty when no separate reference pass is kept in memory. |
| **SimPO** (Simple Preference Optimization) | Meng et al., `arXiv:2405.14734` | Length-normalized margin objective to further suppress verbosity drift. |

After specialization, raw deltas are extracted directly as:

$$\Delta_{\text{tool}} = \theta_{\text{tool}} - \theta_0, \qquad \Delta_{\text{verify}} = \theta_{\text{verify}} - \theta_0,$$

and compressed into `.dmlx` (`delta-mlx/v0.1`) bundles per [04_delta_sweep_plan.md](04_delta_sweep_plan.md).
