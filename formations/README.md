# OCMA Formations & Adaptive Block Contract

Canonical agent formations for Ontology-Constrained Multi-Agent research (OCMA). Formations organize existing roles over bounded blocks; they add no permanent roles, no voting infrastructure, and no parallel tracking stack, and never supersede owner-reserved boundaries. Self-improvement triggers and persistent stream execution live in [method/stream_automata.md](../method/stream_automata.md) (`tools/automata.py`).

## Unified Conceptual Hierarchy

1. **Layer 0 — Complementary Primitives:**
   - **`NO_FORMATION`:** Lean direct single-pass default for routine, bounded, reversible tasks whenever mandatory gates hold.
   - **`PREE` (Yin):** First-order advancement — `Plan -> Review -> Execute -> Evaluate`.
   - **`GDSS` (Yang):** Second-order correction — `Ground -> Diagnose -> Simplify -> Strengthen`.
2. **Layer 1 — Persistent Temporal Realization (`Automata` / Adaptive Execution Horizons):**
   - Continuous adaptive `PREE–GDSS` over extended horizons ([ocma-aux-adaptive-horizon](ocma-aux-adaptive-horizon/README.md), [ocma-aux-work-scroll](ocma-aux-work-scroll/README.md), [method/stream_automata.md](../method/stream_automata.md)) with canonical stops: `COMPLETE` | `ALL_REMAINING_OWNER_BLOCKED` | `WAITING` | `RESOURCES_EXHAUSTED` | `NO_POSITIVE_VALUE_ACTION`.
3. **Layer 2 — Conditional Organizational Mechanisms (used only when marginal value exceeds `-C(π)`):**
   - `ocma-research-*`, `ocma-tournament-preegdss`, `ocma-autofleet`, `ocma-aux-workflows` (prospective), `ocma-xpree-xgdss`, `ocma-evidence-escalation`, and orthogonal `EMS` ([../method/epistemic_mindset_space.md](../method/epistemic_mindset_space.md)).

## Index

| Category | Use |
|---|---|
| `ocma-research-*` | Peer-review-sensitive work: 10-step loop, held-out checks, attack/defence. |
| `ocma-tournament-*` | Circular `root -> leaves` deep review, simplification, and enhancement sweep. |
| `ocma-aux-*` | Primitives, fleet/horizon/scroll contracts, dynamic workflows, and archived experiment variants. |

### `ocma-research-*`

| Formation | Role | Status |
|---|---|---|
| [ocma-research/README.md](ocma-research/README.md) | 10-step closed loop (v3.1) and track selection | Prospective, unvalidated |
| [ocma-research-science/README.md](ocma-research-science/README.md) | Empirical findings ($D, M, L \to D_{\mathrm{explore}}/D_{\mathrm{confirm}}$) | Track v3 (`OCMA-P3` Phase 1 null) |
| [ocma-research-mathcode/README.md](ocma-research-mathcode/README.md) | Verified math/code ($P, K, L, T \to T_{\mathrm{dev}}/T_{\mathrm{held}}$) | Track v3 (prospective) |
| [ocma-research-literature/README.md](ocma-research-literature/README.md) | Reviews/meta-analyses ($Q, \Pi, L \to$ frozen protocol) | Track v3 (prospective) |

### `ocma-tournament-*`

| Formation | Role | Status |
|---|---|---|
| [ocma-tournament-preegdss/README.md](ocma-tournament-preegdss/README.md) | Circular `root -> leaves` sweep, `backend -> midend -> frontend` ordering | Canonical macro-formation, v1 |

### `ocma-aux-*`

| Formation | Role | Status |
|---|---|---|
| [ocma-aux-pree/README.md](ocma-aux-pree/README.md) | **PREE (Yin):** first-order advancement | Canonical, v1 |
| [ocma-aux-gdss/README.md](ocma-aux-gdss/README.md) | **GDSS (Yang):** second-order correction | Canonical, v1 |
| [ocma-aux-adaptive-horizon/README.md](ocma-aux-adaptive-horizon/README.md) | Temporal extension ($\mathcal{H}_t = \operatorname{Reachable}(G_t \mid \mathcal{A}_t, R_t)$) | Canonical extension, v1 |
| [ocma-aux-work-scroll/README.md](ocma-aux-work-scroll/README.md) | Minimal append-only JSONL contract (`tools/work_scroll.py`) | Canonical contract, v1 |
| [ocma-aux-workflows/README.md](ocma-aux-workflows/README.md) | 7 conditional workflows + `tools/workflow_router.py` | Prospective / pilot evidence recorded |
| [ocma-autofleet/README.md](ocma-autofleet/README.md) | Resource-sized fleet (`n = max(0, min(...))`) | Canonical fleet, v1 (unvalidated) |
| [ocma-xpree-xgdss/README.md](ocma-xpree-xgdss/README.md) | Uniform-substrate ("hydrogen") swarm variant (`OCMA-1`) | Sealed/archived variant, v1 |
| [ocma-adaptive-routing/README.md](ocma-adaptive-routing/README.md) | `OCMA-2` complexity routing (`B5` sealed; `OCMA-2 v2` done in separate archive) | Archived (`B6` `FALSIFIED_QUALITY`; `OCMA-2 v2` `SUPPORTED`) |
| [ocma-evidence-escalation/README.md](ocma-evidence-escalation/README.md) | `OCMA-3` evidence-conditioned escalation | `PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE` |

### Archived / Sealed Experiments

`ocma-autofleet` keeps its owner-assigned name. `ocma-xpree-xgdss`, `ocma-adaptive-routing`, and `ocma-evidence-escalation` keep their folder paths because sealed manifests (`B5_SEAL_MANIFEST.json`, `V2_SEAL_MANIFEST.json`) and archived receipts hash/cite them; do not edit files inside them. Pre-2026-12-21 aliases: `ocma-pree`, `ocma-gdss`, `ADAPTIVE_HORIZON.md`, `WORK_SCROLL.md`.

### Reference

| File | Role | Status |
|---|---|---|
| [../method/ontology_core.md](../method/ontology_core.md) | Attack, defence, ruling, re-check, and scoring (`review.js`, `tools/review_record.py`, `review_rubric.md`) | Prospective |
| [../method/epistemic_mindset_space.md](../method/epistemic_mindset_space.md) | Nine-anchor `(stance, substrate)` orientation orthogonal to role/model/effort/formation | Prospective, v1 |
| [../method/stream_automata.md](../method/stream_automata.md) | Stream loop, unified terminal states, self-improvement proposal lifecycle | Active (`tools/automata.py`) |
| [EXAMPLES.md](EXAMPLES.md) | Acceptance examples across formations and work chains | Reference, v1 |

## Shared Adaptive Block Transition Contract

### Adaptive execution horizons & control stacks
Blocks run over existing control stacks (`Goal`, `Fact`, `State`, `Open`, `Todo`, `Checklist`, `Evidence`; one canonical owner per fact) across $\mathcal{H}_t = \operatorname{Reachable}(G_t \mid \mathcal{A}_t, R_t)$, advancing on verified completion, bypassing owner-blocked branches, admitting only in-authority subtasks, and stopping only at the 5 canonical stops above.

### Bounded block specification & transition objective
Each block specifies `(formation, effort, focus)`:
- **Formation:** `NO_FORMATION`, `PREE`, or `GDSS` (no fixed alternation, no third primitive formation). Routine authorized tasks run directly without requiring formal `PREE`/`GDSS` ceremony or explicit `VOI` arithmetic whenever mandatory gates hold.
- **Effort:** Lowest sufficient block reasoning effort (distinct from worker model/effort; keep provider mappings configurable).
- **Focus:** Bounded objective, baseline SHA, closing checks, and optional EMS orientation.

Maximize verified progress per total cost ($C_{\mathrm{total}} = C_{\mathrm{compute}} + C_{\mathrm{human}} + C_{\mathrm{delay}} + C_{\mathrm{rework}}$). **Local task closure is not global objective closure:** when todos empty before objective closure under `posture: active` (pausing proactive elaboration under `maintenance_only` or `frozen`), run **adaptive goal elaboration** (avoiding **yes trapping**, **goal tripping**, and **early stopping**) under **self-authorization** ($\mathcal{A}_{\mathrm{chain}}$) until a **peak checkpoint** ($\mathcal{T}_t = \varnothing$), exhaustion, or full owner block; never manufacture activity or run `GDSS` when no material correction remains (no-op `GDSS`). For non-routine organization choices, evaluate $H^*(m, x) = \arg\max_{H \in \mathcal{H}_{\mathrm{valid}}} \mathbb{E}[U \mid m, x, H]$ and $\operatorname{VOI}(a \mid E_t) = \mathbb{E}[\Delta U \mid a, E_t] - C(a)$. `AG-ODR` remains `PROSPECTIVE / NOT_RUN`.

### Recursive Adaptive Execution (4 Scales & Nested Modes)

Authority and budget narrow downward ($\mathcal{A}_{\text{child}} \subseteq \mathcal{A}_{\text{parent}}$, $R_{\text{child}} \subseteq R_{\text{parent}}$):

| Scale | Primary Focus | Typical Realization |
|---|---|---|
| **Strategic** | Persistent goals and acceptance criteria | Owner (`goal_stack.md`, `fact_stack.md`) |
| **Project / Horizon** | Reachable dependency graph under authority and budget | Adaptive horizon / Automata (Layer 1) |
| **Work-Package / Block** | Bounded `(formation, effort, focus)` unit | `NO_FORMATION`, `PREE`, `GDSS`, or Layer 2 |
| **Local** | In-block micro-correction or diagnostic prototype | Inline (leaf writers spawn no subagent trees) |

- **Local `GDSS` inside `PREE`:** Failing checks or surprising residuals trigger an inline diagnose/simplify/repair loop returning to `PREE`.
- **Local `PREE` inside `GDSS`:** Minimal controls, regression tests, or replacement prototypes run inline with matched before/after baseline checks.
- **Avoid:** fixed alternation, premature optimization, indefinite expansion, unnecessary review on routine `NO_FORMATION` work, and early stopping.

### Conservative Exploitation & Bounded Adaptive Exploration (AGSDR-Inspired Principle)

> **Status:** *Prospective methodological hypothesis* (not a superiority claim; natural and controlled evidence recorded separately).

Inspired by the *Adaptive Genetic Stochastic Delta Rule* (`AGSDR`), without adding formations, roles, trackers, or mandatory numeric scoring:
- **Conservative exploitation core:** Keep the productive strategy while verified progress continues.
- **Stagnation-triggered bounded exploration:** Allocate a small reversible fraction to alternatives only on evidenced stagnation (stalled progress, repeated failures, structural limits).
- **Gradual escalation, decay, and `GDSS` consolidation:** Escalate only while marginal value exceeds `-C(π)`, decay back on resumed progress, keep informative negatives verbatim, consolidate winners via `GDSS`.
- **Never treat as stagnation:** **Owner holds** (`ALL_REMAINING_OWNER_BLOCKED`, `frozen`), **Unavailable resources** (`RESOURCES_EXHAUSTED`, queue/quota), **Completed objectives** (`COMPLETE`, `NO_POSITIVE_VALUE_ACTION`), **Ordinary computational waiting** (`WAITING`). Never bypass authority, controls, or budgets.

| Domain | Exploitation Core | Bounded Exploration | Consolidation |
|---|---|---|---|
| **Scientific research** | Primary hypothesis, estimand, frozen split | Rival/sensitivity probe on structural residual | Consolidate via `GDSS`; retain nulls |
| **Mathematics** | Primary proof line | Alternate lemma/counterexample on stall | Cleanest proof; retain dead ends |
| **Engineering** | Passing baseline | Time-boxed alternate algorithm/spike | Merge winner; remove scaffolding |
| **Creative production** | Established voice/core | Small reversible trial (e.g., trial-of-2) | Keep stronger draft; drop weaker |

### Creative-Engineering & Dual-Plane Quality Evaluation

Creative-engineering work instantiates `PREE -> GDSS -> Seal` as **`Expand -> Cut -> Clean -> Seal`**: bidirectional artistic/engineering feedback, bounded temporary complexity consolidated by `GDSS`, and two evaluation planes:
1. *Objective floor (noncompensatory):* tests, parity/multi-seed checks, resource budgets, firewalls, rendered-artifact QA.
2. *Subjective / perceptual plane:* **unanchored blind critics** (artifact + rubric only), blind pairwise preference with cost/latency, newcomer `helper` agents on rendered outputs only, and owner taste authority. Model-critic `/100` scores never substitute for human reader, player, or viewer evidence.
- **Source-grounded repair & thread tracing:** Verify repairs against primary sources and trace cross-component dependencies end-to-end.

### Role Separation, 4-Tier Context Alignment & Nominations

Non-trivial blocks separate `reviewer` (non-writer check), `keeper` (stack reconciliation + receipt), and `orchestrator` (next formation/effort/focus or terminal stop: `COMPLETE` → `COMPLETE`; `ALL_REMAINING_OWNER_BLOCKED` → `DEFERRED_TO_OWNER`; `WAITING`/`RESOURCES_EXHAUSTED` → `BLOCKED`; `NO_POSITIVE_VALUE_ACTION` → standby).

| Role | Context Weight | Duty | Default Tier (configurable prior) |
|---|---|---|---|
| `orchestrator` | `light` (`compact`) | Planning, block transitions, arbitration | Frontier reasoning |
| `conductor` (`keeper`) | `normal` (`standard`) | Team/swarm, stacks, receipts | Mid-to-high tier |
| `performer` | `normal` (opt. `heavy`) | Focused hard execution | Mid tier |
| `worker` | `heavy` (`extended`) | Iterative checks/audits (`Accept:` gates) | Fast/light tier |

Harness weight, knowledge context, and reasoning effort adapt independently; defaults are routing priors, not established equivalence. Any agent may nominate/endorse a `GDSS` candidate on its canonical `open_stack.md`/`todo_stack.md` item with concrete evidence (endorsements prioritize inspection, not truth; no parallel tracker or voting infrastructure).

### Minimal block receipt (11 fields; `unknown` stays `unknown`)
`block ID` · `formation` (`NO_FORMATION` | `PREE` | `GDSS`) · `effort` · `focus` · `baseline / result SHA` · `verified delta` · `cost if measured` · `evidence` · `failures / blockers` · `stack changes` · `next formation / effort / focus and reason, or terminal state` (`COMPLETE` | `BLOCKED` | `DEFERRED_TO_OWNER`).

### Boundaries & Adaptive Governance Constraints
- **Risk-proportional verification:** `S_code` requires full gates + independent non-writer review; `S_docs`/`S_state` require deterministic gates + non-writer diff read. Default 3-lane cap (incl. reviewers; software/creative owner caps use [ocma-autofleet](ocma-autofleet/README.md); `council.js` read-only `rate` mode is exempt).
- **Owner-reserved:** goal/acceptance changes, publications, releases, tags, default-branch pushes. Never weaken tests or gates. Comparative superiority remains unvalidated until measured under matched gates.
- **Epistemic vs. decision separation:** Revising beliefs (evidence/falsification) is distinct from selecting workflow/policy actions; neither should be monopolized by one model family.
- **Explicit complexity penalty (`-C(π)`):** Extra roles and rounds add token, latency, and error cost (`OCMA-P3` Phase 1: `3.2×` cost with no shown benefit over a lone writer); `NO_FORMATION` stays default unless marginal value exceeds `-C(π)`.
- **Robust noncompensatory constraints & owner legitimacy:** Safety, validity, and privacy floors cannot be traded away by average scores.
