# OCMA-PREE v1: Standard Agent Formation

- **Formation:** `ocma-aux-pree`, version 1
- **Owner:** OCMA
- **Status:** Canonical formation, v1. Established 2026-11-28 by owner decision; cross-linked 2026-12-01 to the shared adaptive block contract ([formations/README.md](../README.md)) and complementary [OCMA-GDSS v1](../ocma-aux-gdss/README.md).
- **Scope:** Reusable across OCMA, jnwb, JaxFNE, JaxFNE-Research, and other authorized projects.

## Summary

Control stacks: Goal · Facts · State · Open · Todo · Checklist · Evidence.

Modes: **P** Plan (prioritize verified progress) · **R** Review (independent critic challenges the plan) · **E** Execute (bounded inexpensive workers) · **E** Evaluate (independent evidence criticism). Then reconcile the stacks and evaluate the next block transition per [formations/README.md](../README.md). Supports bounded inline **local `GDSS` micro-correction** and **bounded temporary complexity** (`Expand`) followed by `GDSS` consolidation (`Cut -> Clean`) under [formations/README.md](../README.md).

Each cycle reports: verified score delta · unresolved blockers · next ready work.

## Purpose

Maximize verified progress toward an explicit project objective per unit of agent cost.

A formation specifies how existing agents organize and execute work; shared transition, autonomy, and verification rules live in [formations/README.md](../README.md). Direct single-pass execution (`NO_FORMATION`) is authorized whenever mandatory invariants and acceptance checks hold.

## Ontology

The formation operates over two coordinated sets.

**Control stacks:** goal, fact, state, open, todo, checklist, evidence/receipts. Each fact has one canonical owner; no parallel tracking system.

**Execution modes:**

- **P, Plan:** Inspect authority, persistent objectives, and live state; perform proactive opportunity discovery (`A4–A5`) and adaptive goal elaboration when `todo_stack.md` empties before objective closure (anti-goal-tripping: elaborate remaining scientific, mathematical, visual, computational, reproducibility, and manuscript deficiencies), selecting ready tasks by expected verified progress, cost, dependencies, and acceptance gates (without manufacturing activity). Default to conservative exploitation of the current productive strategy; allocate a small, reversible fraction of resources to alternative directions only on evidenced genuine stagnation (AGSDR-inspired *prospective methodological hypothesis*, never on owner holds, unavailable resources, completed objectives, or ordinary waiting; [formations/README.md](../README.md#conservative-exploitation--bounded-adaptive-exploration-agsdr-inspired-principle)). Conditionally consider an optional EMS orientation ([../../method/epistemic_mindset_space.md](../../method/epistemic_mindset_space.md)) when planning or constructing packets that benefit from explicit constructive discovery, solution-space exploration, or criticism (zero mandatory ceremony).
- **R, Review:** Independent critic (configurable; frontier-tier reasoning model preferred when supported) challenges the plan, scientific assumptions, ordering, and resource allocation, naming the rule or objective each objection rests on; the planner concedes or rebuts with evidence ([../../method/ontology_core.md](../../method/ontology_core.md), "Violations, attack, and defence").
- **E, Execute:** Orchestrator delegates bounded tasks to inexpensive actors (configurable; Haiku 5.5 preferred when supported). Block-level reasoning effort is distinct from worker model/effort. Each actor has exact scope, SHA, acceptance, stop conditions, and an optional task-conditioned EMS orientation when constructive exploration or validation benefits.
- **E, Evaluate:** Consolidate results, then apply the block-boundary evaluation, stack reconciliation, and adaptive `PREE`/`GDSS` transition contract in [formations/README.md](../README.md).

## Cycle

1. Read repository authority and any optional harness rules.
2. Reconcile control stacks against Git and receipts.
3. Establish objective, frozen scoring criteria, baseline, and mandatory gates.
4. Plan the smallest effective set of ready tasks.
5. Obtain independent plan criticism; revise where justified.
6. Dispatch bounded work, respecting the three-concurrent-lane limit, including reviewers.
7. Verify implementation with positive, negative, null, and mutation controls as appropriate.
8. Produce an execution report with SHAs, receipts, failures, uncertainty, and score delta.
9. Obtain independent evaluation; repair or record findings.
10. Reconcile control stacks and repeat until completed or blocked.

## Scoring

The project's existing checklist defines weights and acceptance. The formation cannot invent or alter them.

Score only independently verified criteria. Preserve FAILED, UNKNOWN, DEFERRED, and NOT_APPLICABLE distinctly.

An agent's reported PASS is evidence to examine, not automatic acceptance.

## Agent organization

- Orchestrator: owns planning, dispatch, integration, reporting, and block-transition selection (`PREE` / `GDSS` / effort / focus or terminal state).
- Critic / Checker: independent non-writer challenge of plans, evidence, and consequential changes (frontier-tier critic when configured/supported).
- Actors: 1 to 2 bounded inexpensive workers under the default 3-concurrent-lane cap (including reviewers), or dynamically sized via [ocma-autofleet](../ocma-autofleet/README.md) where an owner cap applies (configurable; Haiku 5.5 preferred when supported).
- Keeper: reconciles control stacks and records the minimal block receipt.

Reuse existing project roles. Do not create unnecessary permanent agents, and never assume unconfigured provider capabilities.

## Versioning

`ocma-aux-pree` is the first standard formation; `ocma-aux-gdss` is its second-order corrective complement under [formations/README.md](../README.md). Future variants must declare their changes, compatibility, intended advantage, and comparative evidence.

Preserve historical results under the formation version that produced them.

## Output contract

Each block reports the minimal block receipt defined in [formations/README.md](../README.md) (baseline/result SHA, verified score or gate delta, cost if measured, evidence, failures/blockers, stack changes, and next transition or terminal state; cycle summary view: **Objective | Baseline SHA | Score before -> after | Verified gains | Failures | Blockers | Decisions | Next ready tasks**).

Detailed evidence remains in canonical repository records.

## Boundaries

Owner approval remains required for scientific acceptance changes, publication, release, tags, default-branch pushes, and other reserved decisions.

A formation never weakens project-specific verification gates.

Formations are kept distinct from OCMA's existing scientific scoring ontologies and case studies.
