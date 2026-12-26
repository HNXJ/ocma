# `dmlx-moe-delta` (`delta-mlx/v0.1`)

Research specification for minimal, composable Mixture-of-Experts (MoE) weight deltas (`.dmlx`, format `delta-mlx/v0.1`) specializing a pinned MoE base model (primary target: `Qwen4-35B-A3B` `[assumed target]`; open-weight fallback: `Qwen3-30B-A3B` / `Qwen3.5-35B-A3B`) for:

1. **Tool awareness and multi-turn workflow execution** (including `tool_error -> inspect -> diagnose -> fix -> verify`), and
2. **Verification and calibrated abstention** (refusing unanswerable/false-premise queries and citing missing evidence rather than fabricating answers),

while remaining non-regressive (`>= base` within declared statistical margins) on general reasoning and coding.

> **Status:** Preregistered design and schema package (`L0` specification, zero model runs executed yet). Every dataset snapshot hash awaiting pinning before the first run is marked `pin_required_before_run`. Derived analytical bounds and unmeasured resource estimates are tagged `[derived analytical envelope]` or `[estimated]`.

## File Index

| File | Deliverable | Role |
|---|---|---|
| [01_literature_scan.md](01_literature_scan.md) | (1) Literature scan | MoE task vectors, sparse vs. low-rank deltas, router/engram/embed freezing, analytical retention bounds, hypotheses `H1`–`H5` |
| [02_pinned_eval_suite.md](02_pinned_eval_suite.md) | (2) Pinned eval suite | Four-pillar benchmark design, splits, statistical non-regression & promotion gates, leakage controls |
| [eval_suite_v1.json](eval_suite_v1.json) | (2) Machine-readable manifest | Exact eval configuration, benchmark IDs, thresholds, bootstrap and decoding parameters |
| [03_contrastive_trajectory_schema.md](03_contrastive_trajectory_schema.md) | (3) Trajectory schema | Contrastive verified trajectory specification, oracle gates, length-bias control, objective mapping |
| [trajectory.schema.json](trajectory.schema.json) | (3) JSON Schema (`draft/2020-12`) | Formal schema for `contrastive-trajectory/v0.1` |
| [examples/contrastive_trajectories_sample.jsonl](examples/contrastive_trajectories_sample.jsonl) | (3) Sample pairs | Two synthetic schema-valid pairs (`tool_error_recovery`, `verification_abstention_reasoning`) |
| [04_delta_sweep_plan.md](04_delta_sweep_plan.md) | (4) `.dmlx` & sweep plan | `delta-mlx/v0.1` bundle contract, MLX quantization interaction, 6-stage (Stages 0–5) preregistered sweep, controls & kill rules |
| [dmlx_format_v0.1.schema.json](dmlx_format_v0.1.schema.json) | (4) JSON Schema (`draft/2020-12`) | Formal schema for `.dmlx` `manifest.json` |
| [sweep_plan_v1.json](sweep_plan_v1.json) | (4) Machine-readable sweep | Budget-matched grids, frozen-module regexes, null/ablation controls, composability grid, stop rules |
| [test_dmlx_package.py](test_dmlx_package.py) | Verification suite | Schema/manifest validation, positive & negative trajectory checks, frozen-module regex tests, public-boundary scan |

## Validation

From the repository root:

```sh
python3 -B -m pytest -p no:cacheprovider -q cases/dmlx_moe_delta/
```
