# OCMA-Tournament-PREE-GDSS v1: Circular Deep Review, Simplification & Improvement Sweep

- **Formation:** `ocma-tournament-preegdss`, version 1
- **Owner:** OCMA
- **Status:** Canonical macro-formation, v1 (established 2026-12-14 from observed repository sweeps). Composes existing [OCMA-PREE](../ocma-aux-pree/README.md) and [OCMA-GDSS](../ocma-aux-gdss/README.md) blocks under [formations/README.md](../README.md); creates no third primitive formation, no new permanent roles, no voting infrastructure, and no parallel tracking stack.
- **Epistemic status:** **unvalidated until empirically measured** (observational precedent only; no controlled comparative superiority claimed over single-pass `NO_FORMATION` or individual `PREE`/`GDSS` blocks).

## Purpose

Grab an entire project at state $S_0$ and deliver a strictly better verified state $S^*$ subject to persistent goals, via a **circular multi-agent deep review, assessment, evaluation, simplification, and improvement task complex** composed of bounded `PREE` and `GDSS` blocks. The unit may also be a paper, a sub-project, or one module. In each component one side attacks and the other defends: attackers try to show that it violates a goal, a rule, or logic, or that something simpler or better exists; a defender must show that it earns its place. Every simplification or refactoring must preserve or strengthen capability **without losing functionality**; an already clean, well-aligned project receives very few or zero edits, proportional to its actual quality.

Direct single-pass execution (`NO_FORMATION`) remains authorized for small or routine tasks whenever mandatory invariants and acceptance checks hold.

## Five-Stage Tournament Cycle

1. **Identify & Ground (`GDSS: Ground`):**
   Read repository `README.md`/`AGENTS.md` (and optional harness authority), persistent goals (`goal_stack.md`), live state (`state.md`), open/todo stacks, recent commits, `posture` (`active | maintenance_only | frozen`), and owner-reserved holds (`owner-reserved boundaries`: `main`, releases, tags, goal/fact meaning, scientific thresholds).
2. **Dependency-Ordered Knowledge Map (`root` to `leaves`):**
   Build an explicit dependency map of the project from canonical **root** sources (authority, schemas, core math/models, data manifests, ground-truth tests) through intermediate modules and control stacks out to derived **leaves** (summaries, handouts, figures, manuscripts, public indices). Traverse strictly from `root` to `leaves` so upstream fixes propagate cleanly instead of being overwritten by stale roots.
3. **Component Simplification, Focus & Enhancement (`GDSS: Diagnose -> Simplify -> Strengthen`):**
   Inspect each component (file by file, section by section) with independent non-writer diagnosis/criticism (cross-family CLI or separate critic role), asking:
   - *Placement & alignment:* Is this file/section in the right place and consistent with live verified state?
   - *Staleness & redundancy:* Is it stale, duplicated, misplaced, or contradictory?
   - *Simplification & enhancement:* Can it be simplified, focused, or strengthened (within scope and without losing functionality)?

   Run each question as an attack ([ontology_core.md](../../method/ontology_core.md), "Violations, attack, and defence"): the attacker names the rule and the locator; the component's author, or an agent assigned to defend it, concedes or rebuts; a third agent rules. Two rival versions of one component may attack each other; the ruling picks on evidence, never by vote. Rotate the sides across components, so that no agent is a standing critic or a standing defender. A component whose attacks are all dismissed is left alone.
4. **Three-Layer Ordering (`backend -> midend -> frontend`) & Frontend Purity:**
   Respect the three project layers and their distinct optimization targets; evidence flows `backend -> midend -> frontend`, and the human-facing `frontend` is refined last once backend/midend state is sound:
   - **`backend`** (raw experiments, logs, receipts, validation runs, scratch work): optimize correctness, reproducibility, and freedom for authorized investigation.
   - **`midend`** (maintained code, tests, schemas, skills, control stacks, technical reports): optimize correctness, completeness, compactness, and one canonical home per fact.
   - **`frontend`** (human-facing manuscripts, figures, slides, supplements, public READMEs, interfaces): prioritize **compact, smooth, highly readable human exposition**, cleanly separated from internal backend/midend machinery.
5. **Full-Sweep Task Construction, Execution & Independent Evaluation (`PREE: Plan -> Review -> Execute -> Evaluate`):**
   Once the project is fully mapped, construct a bounded, dependency-ordered sweep of reversible tasks (red-first failing tests for defects; pass before/after for refactors; zero functionality loss). Execute in bounded `PREE` and `GDSS` blocks using standard agent roles (`orchestrator`, `keeper`, `reviewer`, `worker`, `checker`, `critic`, `helper`), verify with local gates plus independent non-writer `VERDICT: ACCEPT` (which includes the re-check of every repaired attack), reconcile `artifacts/`, and iterate circularly until convergence.

## Quality-Calibrated Convergence (`No-op stop rule`)

- **No-op stop rule:** Stop immediately when the remaining candidate set contains only `NO_OP`, `OWNER_HELD`, or negative-net-value edits ($\mathbb{E}[\Delta U_g \mid a, E_t] - C(a) \le 0$).
- **Proportionality to quality:** An already great project yields very few edits (or zero edits); never manufacture churn to justify a tournament cycle.

## Receipts & Interoperability

Each block emits the standard 11-field transition receipt ([formations/README.md](../README.md)) and appends to the shared work-scroll schema ([ocma-aux-work-scroll](../ocma-aux-work-scroll/README.md)) without creating a parallel tracker.

## Observational Precedents (Not Controlled Proof)

- **`JaxFNE` (`v0.5.15` comprehensive completion & Cycle 3):** Full-repo root-to-leaves scientific, numerical, and architectural sweep ([OCMA1_NATURAL_CASE_PORTFOLIO_AND_METHODOLOGY_2026-12-08.md](../../evidence/ocma1_cross_project/OCMA1_NATURAL_CASE_PORTFOLIO_AND_METHODOLOGY_2026-12-08.md)).
- **`JNWB` (`p4.x–p5.2` closure):** End-to-end referee and provenance closure at `jnwb@dev@c2267e4b` ([JNWB_P52_TOURNAMENT_TRAJECTORY_2026-12-14.md](../../evidence/ocma1_cross_project/JNWB_P52_TOURNAMENT_TRAJECTORY_2026-12-14.md) and [JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md](../../evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md)).
- **Multi-zone research repository sweep (`2026-12-14`):** Cross-zone file-by-file `PREE+GDSS` sweep across scripts, knowledge index/handouts, proposal deliverables, fail-closed `push_gate`/`secret_scan` fixes, and `artifacts/` (`367 + 86` passed).

## Failure Modes & Guardrails

- **Churn on already-clean projects:** Mitigated by the `No-op stop rule`, quality proportionality, and the defender's right to have an attack dismissed.
- **Attack for its own sake:** Mitigated by requiring a rule and a locator, and by reporting the share of attacks dismissed.
- **Leaf-before-root rework:** Mitigated by Stage 2 (`root` to `leaves` traversal).
- **Frontend pollution:** Mitigated by Stage 4 (`backend -> midend -> frontend` separation).
- **Silent capability loss:** Mitigated by Stage 5 red/green checks and non-writer `reviewer` verification.
- **Authority leakage:** Mitigated by flagging owner-held acts (`owner-reserved boundaries`: `main` pushes, releases, goal/fact edits, scientific holds) as `OWNER_HELD` without auto-applying them.
