# OCMA-GDSS v1: Second-Order Corrective Formation

- **Formation:** `ocma-aux-gdss` v1 (canonical, 2026-12-01) · **Shared contract:** [formations/README.md](../README.md) · **Complement:** [ocma-aux-pree](../ocma-aux-pree/README.md)

## Modes & Cycle
Complements `PREE` (Yin) with second-order optimization (Yang) over the seven canonical control stacks:
- **G — Ground:** Pin baseline SHA, live gates, active scope, and measured cost/latency drivers.
- **D — Diagnose:** Proactively discover evidenced structural defects (including goal tripping on empty `todo_stack.md`) as rebuttable rule/logic violations across four classes:
  - *Overflow:* excess compute, redundant checks, excessive questioning, premature abstraction.
  - *Underflow:* missing evidence, coverage, guards, or pinned baselines.
  - *Drift:* divergence between goals, specs, rules, code, or receipts.
  - *Friction:* avoidable delay, duplicate policy/files, brittle paths, broken dependencies.
- **S — Simplify:** Cut verified excess complexity, duplication, and stale tasks without losing protected meaning. When closing a stagnation-triggered exploratory branch ([formations/README.md](../README.md#conservative-exploitation--bounded-adaptive-exploration-agsdr-inspired-principle)), keep non-stagnation states excluded, drop weaker variants, retain informative negatives, and consolidate winners.
- **S — Strengthen:** Repair weak assumptions, missing positive/negative/mutation controls, and inefficient formulations (inline local `PREE` allowed with matched baseline checks).

**Steps:** read authority/triggers -> Ground -> Diagnose (apply **No-op stop rule** if no material correction exists) -> plan & critique -> Simplify/Strengthen within lane cap with matched before/after checks -> block-boundary evaluation.

## Optimization Evidence, No-Op Stop & Receipt Delta
- Every optimization claim requires a matched baseline and passing correctness checks; never weaken gates for speed.
- **No-op stop rule:** Stop cleanly when no material defensible correction remains; log `none — no-op` and transition out.
- In the shared 11-field receipt ([formations/README.md](../README.md#minimal-block-receipt-11-fields-unknown-stays-unknown)), record `diagnosed inefficiencies`, `bounded corrections`, and `before/after cost and coverage` (`unknown` if unmeasured).
- Shared `owner-reserved boundaries`, lane caps, and non-claims (no comparative advantage claimed until measured) live in [formations/README.md](../README.md).
