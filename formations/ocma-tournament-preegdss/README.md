# OCMA-Tournament-PREE-GDSS v1: Circular Deep Review & Improvement Sweep

- **Formation:** `ocma-tournament-preegdss` v1 (canonical macro-formation, 2026-12-14) · **Shared contract:** [formations/README.md](../README.md) · **Epistemic status:** **unvalidated until empirically measured** (no third primitive formation, no new permanent roles, no voting infrastructure, no parallel tracker).

## Purpose & Five-Stage Cycle
Take a project, paper, or module from state $S_0$ to a strictly better verified state $S^*$ **without losing functionality** by composing bounded `PREE` and `GDSS` blocks under [ontology_core.md](../../method/ontology_core.md) ("Violations, attack, and defence"). Small/routine tasks use `NO_FORMATION`.

1. **Identify & Ground (`GDSS: Ground`):** Read authority, `goal_stack.md`, `state.md`, open/todo stacks, `posture`, and `owner-reserved boundaries`.
2. **Dependency Map (`root` -> `leaves`):** Map canonical roots (authority, schemas, core math/models, manifests, tests) through stacks to derived leaves (summaries, handouts, figures, manuscripts); fix upstream first.
3. **Component Attack & Defence (`GDSS: Diagnose -> Simplify -> Strengthen`):** Audit placement, staleness/redundancy, and simplification opportunities. Each finding names a rule and locator; author/defender concedes or rebuts; third party rules on evidence (never by vote; rival versions may attack each other). Rotate sides; leave clean components untouched.
4. **Three-Layer Ordering (`backend -> midend -> frontend`):** Optimize `backend` (experiments/logs/receipts) for correctness and reproducibility, `midend` (code/tests/schemas/stacks) for compactness and single-home ownership, and `frontend` (papers/figures/READMEs/UI) last for clarity and minimal internal jargon.
5. **Sweep & Verify (`PREE: Plan -> Review -> Execute -> Evaluate`):** Run dependency-ordered red/green tasks with independent non-writer `VERDICT: ACCEPT` (re-checking every repair), reconcile `artifacts/`, and iterate until convergence.

## Convergence, Receipts & Precedents
- **No-op stop rule:** Stop immediately when only `NO_OP`, `OWNER_HELD`, or negative-net-value edits remain ($\mathbb{E}[\Delta U_g \mid a, E_t] - C(a) \le 0$); clean projects get zero churn.
- **Receipts:** Standard 11-field receipt ([formations/README.md](../README.md#minimal-block-receipt-11-fields-unknown-stays-unknown)) + optional `ocma-aux-work-scroll` record.
- **Guards:** `No-op stop rule` + attack-dismissal rate (churn/frivolous attacks), `root`->`leaves` ordering (rework), layer ordering (frontend pollution), red/green + non-writer review (capability loss), `OWNER_HELD` flagging (authority leakage).
- **Observational precedents (not controlled proof):** `JaxFNE` `v0.5.15` sweep ([portfolio](../../evidence/ocma1_cross_project/OCMA1_NATURAL_CASE_PORTFOLIO_AND_METHODOLOGY_2026-12-08.md)), `JNWB` `p4.x–p5.2` closure ([trajectory](../../evidence/ocma1_cross_project/JNWB_P52_TOURNAMENT_TRAJECTORY_2026-12-14.md), [efficiency](../../evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md)), and the 2026-12-14 multi-zone sweep.
