# OCMA-GDSS v1: Corrective Second-Order Formation

- **Formation:** `ocma-aux-gdss`, version 1
- **Owner:** OCMA
- **Status:** Canonical formation, v1. Reconciled 2026-12-01 from proposal `dcdd6dba` and integration handoff `efcd61df`.
- **Scope:** Reusable complementary corrective formation alongside `ocma-aux-pree` under the shared contract in [formations/README.md](../README.md).

## Summary

Control stacks: Goal · Facts · State · Open · Todo · Checklist · Evidence.

Modes: **G** Ground (inspect goals, stacks, architecture, evidence, and resource consumption) · **D** Diagnose (identify overflow, underflow, drift, and friction) · **S** Simplify (remove unnecessary complexity, computation, instructions, tasks, and coordination) · **S** Strengthen (repair weak assumptions, missing controls, coverage gaps, and inefficient formulations).

`GDSS` (Yang) performs second-order optimization of how work is executed; [OCMA-PREE](../ocma-aux-pree/README.md) (Yin) performs first-order progress toward goals. Transition rules, role separation, nested local `PREE` micro-implementation inside `Simplify`/`Strengthen`, `Cut -> Clean` consolidation of bounded temporary complexity, source-grounded repair, nominations/endorsements, and the minimal block receipt live in [formations/README.md](../README.md).

## Purpose

Improve verified goal advancement per total resource cost while preserving correctness, scientific semantics, and mandatory verification guarantees. Shared autonomy, `NO_FORMATION`, and risk-proportional verification rules live in [formations/README.md](../README.md); comparative advantage over `PREE`-only or `NO_FORMATION` remains unvalidated until empirically measured.

## Execution modes

- **G, Ground:** Inspect active goals, roadmap/control stacks, repository architecture, existing evidence, and measured cost or latency drivers.
- **D, Diagnose:** Proactively discover and diagnose concrete, evidenced structural failures (without waiting for owner-reported defects and without manufacturing busywork; including goal tripping when an incomplete objective has an empty `todo_stack.md`), each stated as a violation of a named goal, rule, or step of logic that its owner may rebut, in four classes:
  - *Overflow:* excess computation, redundant testing, excessive questioning, premature abstraction, or unnecessary coordination.
  - *Underflow:* insufficient evidence, missing verification coverage, unimplemented guards, or unpinned baselines.
  - *Drift:* divergence between goals, specifications, governance rules, code, or receipts.
  - *Friction:* avoidable delay, duplicated policy/files, brittle paths, or broken dependencies.
- **S, Simplify:** Remove verified excess complexity, duplicate rules/files, redundant runs, stale tasks, and unnecessary coordination steps without altering protected meaning. When closing a stagnation-triggered exploratory branch ([formations/README.md](../README.md#conservative-exploitation--bounded-adaptive-exploration-agsdr-inspired-principle)), distinguish genuine stagnation from owner holds/resource limits/completed objectives/ordinary waiting, reject inferior alternatives, retain informative negative results, and consolidate winning discoveries into the productive core.
- **S, Strengthen:** Repair weak assumptions, missing positive/negative/mutation controls, missing coverage, and inefficient formulations.

## Cycle

1. Read repository authority (and optional harness rules), canonical stacks, and triggering nominations or measured inefficiencies.
2. **Ground** on the exact baseline SHA, live gates, and active scope.
3. **Diagnose** evidenced overflow, underflow, drift, or friction against canonical items; if no material defensible correction exists, execute the **No-op stop rule** below.
4. Plan bounded corrections (and any owner-escalation proposals if goal/acceptance text is affected); obtain independent criticism when consequential.
5. **Simplify** and **Strengthen** within the 3-concurrent-lane cap (configurable supported workers, distinct from block-level reasoning effort), measuring before/after cost and running matched baseline and correctness checks for every optimization claim.
6. Hand off to block-boundary evaluation (`reviewer`, `keeper`, `orchestrator` per [formations/README.md](../README.md)).

## Optimization evidence and no-op stop rule

- **Optimization evidence:** Every optimization claim requires a recorded baseline and matching correctness checks showing gates and scientific semantics stay intact; never weaken tests or gates to gain speed. Wording changes must preserve meaning unless explicitly approved by the owner.
- **No-op stop rule:** Stop `GDSS` cleanly when Ground/Diagnose finds no material defensible correction remaining (e.g., observed cost is inherent to mandatory checks). Do not invent edits to justify the block; record a no-op receipt and transition to `PREE` or a terminal state.

## Reciprocal handoff and receipt delta

All block transitions, evidenced nominations/endorsements, block-boundary role separation (`reviewer`, `keeper`, `orchestrator`), and minimal block receipt fields follow [formations/README.md](../README.md). Within that minimal block receipt, a `GDSS` block records its specific delta in `verified delta` / `evidence`:
- `diagnosed inefficiencies` (overflow / underflow / drift / friction with evidence)
- `bounded corrections` implemented (or `none — no-op`)
- `before/after cost and coverage` (recorded if measured; `unknown` if not measured)

## Boundaries

- Goal, scientific acceptance, publication, release, tag, and default-branch push authority remain strictly owner-reserved (`owner-reserved boundaries`).
- Reuse standard project roles and configurable, supported model/effort mappings; never introduce permanent roles or parallel trackers.
- Keep `GDSS` distinct from OCMA's scientific scoring ontologies and frozen case studies.
