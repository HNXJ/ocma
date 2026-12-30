# OCMA Formations & Shared Adaptive Block Transition Contract

Canonical agent formations for Ontology-Constrained Multi-Agent research (OCMA). A formation specifies how existing roles organize and execute bounded blocks of work; it creates no permanent roles, no voting infrastructure, and no parallel tracking stack, and it never supersedes project governance or owner-reserved boundaries.

## Unified Conceptual Hierarchy

OCMA organizes adaptive work into three strict layers without creating parallel trackers or permanent roles:

1. **Layer 0 — Complementary Primitives:**
   - **`NO_FORMATION`:** Lean direct single-pass default for routine, bounded, reversible tasks whenever mandatory invariants and checks remain satisfied.
   - **`PREE` (Yin):** First-order goal advancement — exploration, discovery, creation, and implementation (`Plan -> Review -> Execute -> Evaluate`).
   - **`GDSS` (Yang):** Second-order system correction — evidenced diagnosis, criticism, simplification, consolidation, and optimization (`Ground -> Diagnose -> Simplify -> Strengthen`).
2. **Layer 1 — Persistent Temporal Realization (`Automata` / Adaptive Execution Horizons):**
   - Continuous adaptive `PREE–GDSS` over extended horizons ([ocma-aux-adaptive-horizon](ocma-aux-adaptive-horizon/README.md), [ocma-aux-work-scroll](ocma-aux-work-scroll/README.md), and external automata drivers) providing persistent goal continuity, closing-check-driven adaptive goal elaboration, interruption recovery, remote resumability, and canonical stopping states (`COMPLETE` | `ALL_REMAINING_OWNER_BLOCKED` | `WAITING` | `RESOURCES_EXHAUSTED` | `NO_POSITIVE_VALUE_ACTION`).
3. **Layer 2 — Conditional Organizational Mechanisms (invoked only when marginal value exceeds `-C(π)`):**
   - `ocma-research-*`, `ocma-tournament-preegdss`, `ocma-autofleet`, `ocma-aux-workflows` (prospective), `ocma-xpree-xgdss` (archived/prospective), `ocma-evidence-escalation`, and orthogonal `EMS` ([../method/epistemic_mindset_space.md](../method/epistemic_mindset_space.md)). None replaces Layer 0 primitives or owner-reserved boundaries.

## Index

Formations fall into three categories:

| Category | Use |
|---|---|
| `ocma-research-*` | Peer-review-sensitive work: papers, repositories, packages, and projects whose results others must be able to check. A structured 10-step loop with held-out checks fixed before outcome-informed work, in which independent agents attack the result and its author defends it. |
| `ocma-tournament-*` | Creative but goal-directed expansion and progress on existing work: review sweeps, simplification, debugging. Attack and defence run component by component, and rival versions can meet. |
| `ocma-aux-*` | Everything else: the `PREE`/`GDSS` primitives, their swarm and experiment variants, and supporting contracts. |

### `ocma-research-*`

| Formation | Role | Status |
|---|---|---|
| [ocma-research/README.md](ocma-research/README.md) | **OCMA Research (v3.1):** shared 10-step closed loop (track Steps 1–4 $\to S_0 \to \text{L1/L2/L3 } R_t \to P_t \to \text{attack/defence } E_t \to \text{human gate} \to \text{Step 10 feedback}$) and track selection | Canonical workflow family, v3.1 (prospective) |
| [ocma-research-science/README.md](ocma-research-science/README.md) | **Science track:** new empirical findings from data ($D, M, L \to \text{NWB/invariants} \to D_{\mathrm{explore}}/D_{\mathrm{confirm}}$) | Track, v3 (v2 Steps 1–4; unvalidated; `OCMA-P3` Phase 1 complete, [no benefit shown](ocma-research/README.md#cross-project-evidence-behind-the-loop)) |
| [ocma-research-mathcode/README.md](ocma-research-mathcode/README.md) | **Mathcode track:** verified mathematics and scientific code; repository/package expansion and optimization ($P, K, L, T \to T_{\mathrm{dev}}/T_{\mathrm{held}}$) | Track, v3 (prospective, unvalidated) |
| [ocma-research-literature/README.md](ocma-research-literature/README.md) | **Literature track:** reviews, meta-analyses, and meta-studies; synthesis and interpretation without an experiment of its own ($Q, \Pi, L \to$ frozen protocol) | Track, v3 (prospective, unvalidated) |

### `ocma-tournament-*`

| Formation | Role | Status |
|---|---|---|
| [ocma-tournament-preegdss/README.md](ocma-tournament-preegdss/README.md) | **Tournament PREE–GDSS:** Circular `root -> leaves` deep review, simplification, 3-layer ordering (`backend`/`midend`/`frontend`), & improvement sweep | Canonical macro-formation, v1 |

### `ocma-aux-*`

| Formation | Role | Status |
|---|---|---|
| [ocma-aux-pree/README.md](ocma-aux-pree/README.md) | **PREE (Yin):** `Plan -> Review -> Execute -> Evaluate` (first-order goal advancement) | Canonical, v1 |
| [ocma-aux-gdss/README.md](ocma-aux-gdss/README.md) | **GDSS (Yang):** `Ground -> Diagnose -> Simplify -> Strengthen` (second-order system correction) | Canonical, v1 |
| [ocma-aux-adaptive-horizon/README.md](ocma-aux-adaptive-horizon/README.md) | **Adaptive Execution Horizons:** Temporal extension of `PREE+GDSS` ($\mathcal{H}_t = \operatorname{Reachable}(G_t \mid \mathcal{A}_t, R_t)$) for continuous authorized execution | Canonical extension, v1 (standalone prototype) |
| [ocma-aux-work-scroll/README.md](ocma-aux-work-scroll/README.md) | **Interoperable Work Scroll:** Minimal append-only JSONL contract (`tools/work_scroll.py`) reusing existing block receipts without a parallel tracker | Canonical contract, v1 |
| [ocma-aux-workflows/README.md](ocma-aux-workflows/README.md) | **Dynamic Ontology-Constrained Workflows:** 7 conditional workflows (`analyzer`, `simulator`, `writer`, `reviewer`, `peer-reviewer-minor`, `peer-reviewer-major`, `blind-peer-reviewer`) with hard `>= 90/100` transition gates (`tools/workflow_router.py`) and paired calibration protocol | Prospective, unvalidated (`PROSPECTIVE / NOT_RUN`) |
| [ocma-autofleet/README.md](ocma-autofleet/README.md) | **Autofleet:** A fleet for software and creative projects whose number of agents follows ready work, free host resources, model quota, review capacity and the owner's cap | Canonical fleet formation, v1 (unvalidated) |
| [ocma-xpree-xgdss/README.md](ocma-xpree-xgdss/README.md) | **xPREE–xGDSS:** Uniform-substrate ("hydrogen") swarm realization of `PREE`/`GDSS` via Role × Mindset + `W8` (`OCMA-1` basis) | Canonical variant, v1 |
| [ocma-adaptive-routing/README.md](ocma-adaptive-routing/README.md) | **OCMA-2 Adaptive Routing:** Calibrated canonical `W8` + prospective complexity routing (`R_adapt` vs `A2`, `D0`, `D2*`, `OCMA-2` basis) | Completed B6 (non-inferiority on escaped severe defects not shown, sealed label `FALSIFIED_QUALITY`; archived; separate `OCMA-2 v2` completed `SUPPORTED` in separate archive) |
| [ocma-evidence-escalation/README.md](ocma-evidence-escalation/README.md) | **OCMA-3 Evidence-Conditioned Escalation:** `A2` default + deterministic verification + targeted `Critique -> repair -> verify` vs `A2` and `A2_retry_k` | `PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE` (`Probe v6`, `Exp A/B`, `Exp C` completed; `Exp D` held) |

`ocma-autofleet` carries the name the owner gave it. The last three keep their original folder names: they were the formations under test in `OCMA-1`, `OCMA-2`, and `OCMA-3`, and sealed protocols and archived evidence cite those paths; the `ocma-xpree-xgdss` README received name and link updates only. `ocma-aux-pree`, `ocma-aux-gdss`, `ocma-aux-adaptive-horizon`, and `ocma-aux-work-scroll` were `ocma-pree`, `ocma-gdss`, `ADAPTIVE_HORIZON.md`, and `WORK_SCROLL.md` before 2026-12-21; archived records use the earlier names.

### Reference

| File | Role | Status |
|---|---|---|
| [../method/ontology_core.md](../method/ontology_core.md) | **Violations, attack, and defence:** the rules of objection every category shares; run by [../method/review.js](../method/review.js), checked by `tools/review_record.py`, scored by [../method/review_rubric.md](../method/review_rubric.md) | Canonical spec (prospective) |
| [../method/epistemic_mindset_space.md](../method/epistemic_mindset_space.md) | **Epistemic Mindset Space (EMS):** Nine-anchor `(stance, substrate)` task-conditioned epistemic orientation orthogonal to role, model, effort, and formation | Canonical spec, v1 (prospective hypotheses) |
| [EXAMPLES.md](EXAMPLES.md) | Acceptance examples (nominations/endorsements, transitions, terminal states, no-op GDSS, `ocma-xpree-xgdss` swarm receipt, `ocma-tournament-preegdss` sweep, `ocma-research` loop) | Reference, v1 |

## Shared Adaptive Block Transition Contract

### Adaptive execution horizons

`PREE+GDSS` blocks execute continuously across the reachable authorized horizon $\mathcal{H}_t = \operatorname{Reachable}(G_t \mid \mathcal{A}_t, R_t)$ ([ocma-aux-adaptive-horizon](ocma-aux-adaptive-horizon/README.md)): advance directly on verified completion, bypass owner-blocked branches, admit only in-authority subtasks, and stop only at `COMPLETE`, `ALL_REMAINING_OWNER_BLOCKED`, `WAITING`, `RESOURCES_EXHAUSTED`, or `NO_POSITIVE_VALUE_ACTION`. Mandatory gates and owner-reserved approvals are never bypassed.

### Control stacks as shared state
All blocks operate over the existing canonical control stacks (`Goal`, `Fact`, `State`, `Open`, `Todo`, `Checklist`, `Evidence`). Each fact has one canonical owner; record work, nominations, and receipts in existing stacks rather than a separate tracker.

### Bounded block specification
Each adaptive block is specified by `(formation, effort, focus)`:
- **Formation:** `NO_FORMATION` for routine direct bypass, or structured `PREE` / `GDSS` only (no fixed alternation, no third structured formation), executed either in default model-stratified mode ([ocma-aux-pree](ocma-aux-pree/README.md), [ocma-aux-gdss](ocma-aux-gdss/README.md)), uniform-substrate swarm mode ([ocma-xpree-xgdss](ocma-xpree-xgdss/README.md), binding all hydrogen-class agents to the `extended` context tier), or circular full-project sweep mode ([ocma-tournament-preegdss](ocma-tournament-preegdss/README.md), composing `PREE`/`GDSS` blocks root-to-leaves without creating a third primitive formation).
- **Block reasoning effort:** Lowest sufficient effort; escalate for consequential uncertainty and de-escalate for bounded work. Block-level reasoning effort is distinct from **worker model/effort**. Keep model/agent mappings configurable and supported; never assume provider capabilities.
- **Focus:** Explicit bounded objective, baseline SHA, and closing checks. Planning and worker-packet construction may conditionally attach an optional EMS orientation ([../method/epistemic_mindset_space.md](../method/epistemic_mindset_space.md)) to guide constructive discovery, solution-space exploration, criticism, and validation, shifting orientation across blocks with no mandatory ceremony.

### Transition objective and cadence
Maximize verified goal advancement per total cost ($C_{\mathrm{total}} = C_{\mathrm{compute}} + C_{\mathrm{human}} + C_{\mathrm{delay}} + C_{\mathrm{rework}}$), treating owner attention and elapsed time as first-class scarce resources and distinguishing necessary from avoidable owner interventions, subject to mandatory gates. **Local task closure is not global objective closure:** goals are persistent while todos are transient and agent-generated; after completing a task or rejecting a hypothesis, reassess the broader authorized objective (`A4–A5`), perform **adaptive goal elaboration** across remaining scientific, mathematical, visual, computational, reproducibility, and manuscript deficiencies when todos empty before objective closure and repository `posture` is `active` (pausing proactive elaboration under `maintenance_only` or `frozen`; avoiding **yes trapping**, **goal tripping**, and **early stopping**), and continue under **self-authorization** / standing chain authorization ($\mathcal{A}_{\mathrm{chain}}$) while $\max_{a \in \mathcal{A}_{\mathrm{auth}}} [\mathbb{E}[\Delta U_g \mid a, E_t] - C(a)] > 0$ (a reasoning principle, not mandatory numerical `VOI` arithmetic). **Two-sided autonomy balance:** neither under-act nor over-act past scope, holds, or evidence; attach brief premise receipts when escalating owner questions. Continue until reaching a **peak checkpoint** ($\mathcal{T}_t = \varnothing$: no remaining authorized actionable work after reasonable goal elaboration and opportunity discovery, with genuine unresolved decisions accumulated in `open_stack.md`), or until budget is exhausted, a material owner decision blocks all remaining branches, or a required resource is unavailable; never manufacture activity or repeat completed verification. **OCMA-1 natural evidence:** record verified contributions from natural consumer work without manufacturing experiments, distinguishing demonstrated natural capability from controlled comparative superiority. **Direct execution (`NO_FORMATION` / single-pass)** is explicitly authorized for routine authorized tasks without requiring formal `PREE`/`GDSS` ceremony or explicit `VOI` arithmetic whenever mandatory verification and scientific invariants remain satisfied. For non-routine organization choices, evaluate $H^*(m, x) = \arg\max_{H \in \mathcal{H}_{\mathrm{valid}}} \mathbb{E}[U \mid m, x, H]$ and decision-time $\operatorname{VOI}(a \mid E_t) = \mathbb{E}[\Delta U \mid a, E_t] - C(a)$ using evidence $E_t$ available at decision time. Prospective autonomy-first arm `AG-ODR` (`ocma-aux-adaptive-horizon` §7) remains `PROSPECTIVE / NOT_RUN`. Transition policy is part of block-boundary evaluation, not a separate formation or permanent agent; stop `GDSS` when no material defensible correction remains (no-op `GDSS`).

### Recursive Adaptive Execution (4 Scales & Nested Modes)

`PREE` and `GDSS` operate recursively across four nested scales with strict authority and budget narrowing ($\mathcal{A}_{\text{child}} \subseteq \mathcal{A}_{\text{parent}}$, $R_{\text{child}} \subseteq R_{\text{parent}}$):

| Scale | Primary Focus | Typical Realization |
|---|---|---|
| **Strategic** | Persistent goals, scientific/artistic direction, acceptance criteria | Owner-controlled (`goal_stack.md`, `fact_stack.md`) |
| **Project / Horizon** | Dependency graph reachable under active authority and budget | Adaptive horizon / Automata (Layer 1) |
| **Work-Package / Block** | Immediate bounded `(formation, effort, focus)` unit | `NO_FORMATION`, `PREE`, `GDSS`, or conditional Layer 2 mechanism |
| **Local** | In-block micro-correction, micro-prototype, or diagnostic check | Inline inside one agent (leaf writers spawn no nested subagent trees) |

- **Local `GDSS` inside `PREE`:** During exploration or execution, a failing check, friction, or surprising residual triggers a bounded inline `GDSS` micro-loop (diagnose root cause, simplify, repair, re-verify) and returns directly to the outer `PREE` block.
- **Local `PREE` inside `GDSS`:** During `Simplify` or `Strengthen`, building a minimal control, regression test, or replacement prototype runs as a bounded inline `PREE` micro-loop with isolated rollback and matched before/after parent baseline checks.
- **Anti-patterns to avoid:** fixed `PREE`/`GDSS` alternation, premature optimization, indefinite expansion without consolidation, unnecessary review cycles on routine `NO_FORMATION` work, and early stopping (`goal tripping` or `yes-trapping`).

### Conservative Exploitation & Bounded Adaptive Exploration (AGSDR-Inspired Principle)

> **Epistemic status:** *Prospective methodological hypothesis* (not an established superiority claim). Natural observational evidence is recorded separately from controlled comparative evidence, and `OCMA-P4`'s current experimental scope remains unchanged.

Inspired by the *Adaptive Genetic Stochastic Delta Rule* (`AGSDR`), adaptive `PREE–GDSS` preserves **conservative exploitation** as the core during productive progress and allocates **bounded adaptive exploration** only during evidenced genuine stagnation — introducing **no** new formation, permanent role, tracking system, or mandatory numerical scoring mechanism:

- **Conservative exploitation core:** Keep the current productive strategy, architecture, hypothesis, or creative voice intact while verified progress continues.
- **Stagnation-triggered bounded exploration:** Allocate a small, reversible fraction of resources to alternative hypotheses, implementations, or creative directions only on **evidenced stagnation** (stalled verified progress, repeated failed repairs/regressions, or evidenced structural/identifiability limits).
- **Gradual escalation, decay, and `GDSS` consolidation:** Increase exploration gradually and only while expected marginal value justifies its cost (`-C(π)`); reduce/decay exploration back to conservative exploitation once productive progress resumes. Reject inferior alternatives, retain informative negative results verbatim, and consolidate superior discoveries through `GDSS`.
- **Mandatory stagnation discrimination:** Never treat non-stagnation states as stagnation:
  1. *Owner holds* (`ALL_REMAINING_OWNER_BLOCKED`, `posture: frozen`),
  2. *Unavailable resources* (`RESOURCES_EXHAUSTED`, host queue or quota reserve),
  3. *Completed objectives* (`COMPLETE`, `NO_POSITIVE_VALUE_ACTION` peak standby), and
  4. *Ordinary computational waiting* (`WAITING`, detached long run, external dependency).
- **Hard invariants:** Exploration never bypasses owner authority, scientific controls (frozen splits, negative/null controls, declared estimands), or resource constraints.

| Domain | Productive Exploitation Core | Bounded Stagnation Exploration | Consolidation & Retention |
|---|---|---|---|
| **Scientific research** | Primary hypothesis, estimand, and frozen split | Small rival-mechanism or sensitivity probe on structural residual/control failure | Consolidate supported shift via `GDSS`; retain informative nulls verbatim |
| **Mathematics** | Primary proof or derivation line | Alternate lemma, representation, or counterexample search when a branch stalls | Keep cleanest valid proof; retain dead-end counterexamples as notes |
| **Engineering** | Passing baseline implementation | Reversible, time-boxed spike or alternate algorithm/solver on repeated failures/plateaus | Merge winner via `GDSS`; remove scaffolding; record benchmark delta |
| **Creative production** | Established voice, style, and narrative core | Small reversible trial (e.g., trial-of-2) when perceptual/critique feedback plateaus | Keep stronger draft via `GDSS`; drop weaker variants cleanly |

### Creative-Engineering & Dual-Plane Quality Evaluation

Creative-engineering work (software engines, interactive systems, visual/audio/narrative artifacts) instantiates `PREE -> GDSS -> Seal` as **`Expand -> Cut -> Clean -> Seal`**:

- **Demand-driven bidirectional interplay:** Artistic and experiential objectives expose concrete engineering requirements, while engineering pipelines feed reusable tools and assets back across creative domains (avoiding rigid one-way `backend -> frontend` gating when experiential feedback should shape the design).
- **Bounded temporary complexity -> consolidation:** Exploratory spikes, grey-box prototypes, trial-of-2 creative variants, and temporary scaffolding may be admitted under explicit budget and debt ceilings during `PREE` (`Expand`), followed by an explicit `GDSS` consolidation pass (`Cut -> Clean`) that keeps winners, deletes scaffolding, and enforces resource/footprint limits.
- **Dual-plane evaluation:**
  1. *Objective functional floor (noncompensatory):* automated tests, parity/multi-seed checks, resource/performance budgets, privacy/reveal firewalls, and rendered-artifact QA.
  2. *Subjective / perceptual evaluation:* **unanchored blind critics** (receiving ONLY artifact and rubric — never prior scores, deltas, or target scores), **blind pairwise comparisons** logging compute/latency cost alongside preference, **newcomer `helper` agents** inspecting rendered outputs only without reading internals, and **owner taste/artistic authority**. Model-critic `/100` scores never substitute for human reader, player, or viewer evidence.
- **Source-grounded repair & end-to-end thread tracing:** Verify every repair line against its primary source rather than patching blindly from critique prose, and trace cross-component dependencies from open to payoff before inserting or modifying shared elements.

### Block-boundary role separation
For non-trivial blocks (routine `NO_FORMATION` tasks run inline with mandatory deterministic and verification checks), standard agent roles carry distinct responsibilities:
1. **`reviewer` (non-writer):** Independently checks verified progress, failures, leftovers, and evidence against acceptance checks.
2. **`keeper`:** Reconciles control stacks (merges duplicates, closes verified items, preserves history) and records the minimal block receipt in `artifacts/state.md` or `evidence/`.
3. **`orchestrator` (evaluation checkpoint):** Selects the next formation (`NO_FORMATION`, `PREE`, or `GDSS`), lowest sufficient block reasoning effort, and next focus + rationale, or declares a terminal state (`COMPLETE` | `BLOCKED` | `DEFERRED_TO_OWNER`).

Canonical horizon stopping states map cleanly to block receipts: `COMPLETE` → `COMPLETE`; `ALL_REMAINING_OWNER_BLOCKED` → `DEFERRED_TO_OWNER`; `WAITING` / `RESOURCES_EXHAUSTED` → `BLOCKED`; `NO_POSITIVE_VALUE_ACTION` → peak checkpoint standby (`DEFERRED_TO_OWNER` if owner items remain, else `COMPLETE` standby noted in receipt).

### 4-Tier Role & Context-Weight Alignment
Configurable alignment of standard roles to context-weight profiles and model/effort tiers (keeps model mappings configurable and adds no permanent governance authority). Harness weight (`light` / `normal` / `heavy`), task-specific knowledge context, and reasoning effort are **independently adaptive quantities**; external model benchmarks and default model/effort rows below are **routing priors, not established task-specific capability equivalence** (verify on actual task checks; escalate or switch on observed failure):

| Role | Context-Weight Profile | Responsibility | Default Model / Effort Tier |
|---|---|---|---|
| `orchestrator` | `light` (`compact`) | Strategic planning, block-boundary evaluation, arbitration | Frontier reasoning (high effort) |
| `conductor` (alias `keeper`) | `normal` (`standard`) | Manages team/swarm, stack reconciliation, receipts | Mid-to-high reasoning tier |
| `performer` | `normal` (optional `heavy`) | Concise, focused high worker | Mid-tier reasoning (focused execution) |
| `worker` | `heavy` (`extended`) | Iterative heavy execution, audits, tests, and checks | Fast / lightweight execution tier (strict `Accept:` gates for lowest tier) |

### Evidenced GDSS nominations and endorsements
- Any agent may nominate or endorse a `GDSS` candidate tied to its canonical `artifacts/open_stack.md` or `artifacts/todo_stack.md` item with concrete evidence.
- Roles without stack write scope report nominations/endorsements to the `keeper` or dispatcher for canonical recording.
- Candidate triggers include contradictions, overly broad or drifted goals/specs, repeated gate or test failures, excessive questioning, computational or token waste, and missing verification coverage.
- Deduplicate issues and endorsements on the canonical item. Endorsements prioritize inspection, not truth; no voting infrastructure or parallel stack is created.

### Minimal block receipt
Record one concise receipt per block in `artifacts/state.md` or `evidence/` containing these fields (`unknown` stays `unknown`):
- `block ID`
- `formation` (`NO_FORMATION` | `PREE` | `GDSS`)
- `effort` (block reasoning effort, distinct from worker model/effort)
- `focus`
- `baseline / result SHA`
- `verified delta`
- `cost if measured`
- `evidence`
- `failures / blockers`
- `stack changes`
- `next formation / effort / focus and reason, or terminal state` (`COMPLETE` | `BLOCKED` | `DEFERRED_TO_OWNER`)

### Boundaries and non-claims
- Reuse standard agent roles and context tiers, risk-proportional verification (`S_code` full independent non-writer review for code/rules/skills/science/security/release; `S_docs`/`S_state` deterministic gates + non-writer diff read for docs/state-only changes), global 3-concurrent-lane cap (including reviewers; a software or creative project whose owner has set another cap uses [ocma-autofleet](ocma-autofleet/README.md); the `rate` mode of [../method/council.js](../method/council.js) is exempt, because its raters only read and write no file: HN, 2026-12-22), isolated branch/clone hygiene, and independent non-writer checks.
- Owner authorization remains mandatory for goal or scientific acceptance changes, publications, releases, tags, and default-branch pushes (`owner-reserved boundaries`).
- Never weaken tests, assertions, or verification gates for speed or token savings.
- Comparative superiority over single-formation workflows or single-agent baselines and runtime performance remain unvalidated until empirically measured under matched gates.

### Adaptive Governance Constraints (Complexity, Epistemic Separation, and Legitimacy)
- **Epistemic vs. decision separation:** Revising beliefs about reality (evidence, falsification, competing hypotheses) is distinct from selecting workflow or policy actions; neither loop should be monopolized by a single model family.
- **Explicit complexity penalty (`-C(π)`):** Extra roles, rounds, and ceremony carry real token, latency, and error-injection costs (`OCMA-P3` Phase 1 measured `3.2×` cost with no demonstrated benefit over a lone writer); lean direct execution (`NO_FORMATION`) remains the default unless marginal value exceeds complexity cost.
- **Robust noncompensatory constraints & owner legitimacy:** Hard safety, validity, and privacy floors cannot be traded away by high average scores; goals, acceptance, releases, and publication remain owner-reserved.
