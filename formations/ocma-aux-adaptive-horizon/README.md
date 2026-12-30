# Adaptive Execution Horizons (Temporal Extension of PREE+GDSS)

**Status:** Canonical Layer 1 extension, v1 (persistent temporal realization of adaptive `PREE–GDSS`; standalone prototype; `AG-ODR` remains `PROSPECTIVE / NOT_RUN`; `ocma/formations/ocma-aux-adaptive-horizon/README.md`).
**Scope:** Temporal extension of `PREE+GDSS` (`formations/README.md`, `formations/ocma-xpree-xgdss/README.md`); not a separate formation.

## 1. Objective

Extend `PREE+GDSS` from single-block planning to the **adaptive execution horizon**: plan and execute the maximal coherent sequence of known, authorized, executable work reachable without further owner decisions, replanning whenever material evidence, failures, or discoveries shift dependencies.

Minimize owner interventions ($\mu I$) without weakening scientific rigor, mandatory gates, independent verification, or adaptive decision-making.

## 2. Four Recursive Planning Scales

Authority and budget narrow strictly downward ($\mathcal{A}_{\text{child}} \subseteq \mathcal{A}_{\text{parent}}$, $R_{\text{child}} \subseteq R_{\text{parent}}$); leaf workers execute inline without spawning nested subagent trees:

| Scale | Responsibility | Adaptation |
|---|---|---|
| **Strategic** | Owner goals, scientific/artistic direction, acceptance criteria (`goal_stack.md`, `fact_stack.md`) | Owner-controlled |
| **Project / Horizon** | All known work reachable under existing authority $\mathcal{A}_t$ and resources $R_t$ | Replanned upon material evidence |
| **Work-Package / Block** | Immediate formation, effort, focus, and execution (`NO_FORMATION`, `PREE`, `GDSS`) | Adaptive per block |
| **Local** | Inline micro-`GDSS` (fix friction/failure inside `PREE`) or micro-`PREE` (prototype/control inside `GDSS`) | Bounded inside active block |

## 3. Formal Horizon Model

Let $G_t$ be the task dependency graph at step $t$, $\mathcal{A}_t$ the active owner authorization set, and $R_t$ the remaining resource budget. The reachable horizon is:

$$\mathcal{H}_t = \operatorname{Reachable}(G_t \mid \mathcal{A}_t, R_t)$$

Under cost weight $\lambda > 0$ and intervention weight $\mu > 0$, the horizon policy selects:

$$\pi^* = \arg\max_{\pi} \mathbb{E}_{\pi}[\Delta V - \lambda C - \mu I]$$

subject to hard constraints:
- No task outside $\mathcal{A}_t$ is executed (owner-reserved actions remain deferred).
- No mandatory verification or independent review gate is bypassed.
- A graph whose state cannot be told is rejected, not reported as blocked or exhausted: a dependency cycle, an unknown dependency or status, a `done` task whose mandatory gate did not pass, or a cost or budget that is not a number.

## 4. Six-Step Horizon Construction

1. **Sync state:** Read `artifacts/state.md`, `open_stack.md`, `goal_stack.md`, `todo_stack.md`, and any optional knowledge-store handouts.
2. **Build $G_t$:** Enumerate known tasks and explicit dependency edges; reject cycles.
3. **Partition by $\mathcal{A}_t$:** Separate authorized tasks from owner-blocked / out-of-scope tasks.
4. **Compute $\mathcal{H}_t$:** Retain tasks whose transitive dependencies are `done` or themselves in $\mathcal{H}_t$ within $R_t$.
5. **Select next block:** Pick the highest-priority immediately ready task in $\mathcal{H}_t$ and assign the smallest effective formation (`NO_FORMATION` direct single-pass when routine and invariants hold without formal formation or explicit `VOI` calculation, else `A2` / `A2_verify` / `E_cond` / `ocma-xpree-xgdss`).
6. **Persist checkpoint:** Record `Horizon Ready`, `Deferred / Owner-Blocked`, and `Resume Checkpoint` at checkpoints and wrap-up.

## 5. Eight Adaptive Transitions

1. **Advance:** On verified block completion, mark task `done`, update state, reassess the broader authorized objective (`A4–A5`), and perform **adaptive goal elaboration** if `todo_stack.md` empties while the objective remains incomplete (avoiding **goal tripping**: goals are persistent, todos are transient and agent-generated). Continue with the highest-value ready or newly discovered task in $\mathcal{H}_t$ (task closure != objective closure; never manufacture activity).
2. **Bypass:** When a branch hits an owner decision or unmet dependency, defer that branch with evidence and ranked options and continue independent ready branches.
3. **Admit:** Admit newly discovered subtasks into $\mathcal{H}_t$ only when reversible and within $\mathcal{A}_t$; otherwise defer to `open_stack.md`.
4. **Re-prioritize:** Reorder $\mathcal{H}_t$ when new evidence changes expected value $\Delta V$, risk, or dependency structure.
5. **Escalate:** Upgrade formation (`A2 -> A2_verify -> E_cond`) when verification detects defects, without widening authority. On evidenced genuine stagnation (stalled verified progress, repeated failed repairs, or structural limits — strictly excluding owner holds, unavailable resources, completed objectives, and ordinary computational waiting), apply bounded AGSDR-inspired exploration ([formations/README.md](../README.md#conservative-exploitation--bounded-adaptive-exploration-agsdr-inspired-principle)): increase exploration gradually only when expected marginal value justifies its cost, decay back once productive progress resumes, retain informative negative results, and consolidate superior discoveries via `GDSS` (prospective methodological hypothesis).
6. **Prune:** Drop or merge redundant tasks discovered during `GDSS` inspection.
7. **Checkpoint:** Persist `Resume Checkpoint` before yielding or switching hosts (`_temp_*` or verified `dev` push).
8. **Terminate:** Standby/close only at a **peak checkpoint** ($\mathcal{T}_t = \varnothing$: no remaining authorized actionable work after reasonable discovery, with genuine unresolved decisions accumulated in `open_stack.md`), `COMPLETE` (objective achieved), `ALL_REMAINING_OWNER_BLOCKED`, or `RESOURCES_EXHAUSTED`.

## 6. Repository Ownership

| Component | Responsibility |
|---|---|
| **Agent Harness (optional)** | Authority, adaptive harness, `proceed / continue` contract, skills, roles, and gates |
| **Knowledge Store (optional)** | Shared knowledge, durable continuation handouts (`Horizon Ready`, `Deferred / Owner-Blocked`, `Resume Checkpoint`) |
| **OCMA** | Ontologies, formations, and `ocma-aux-adaptive-horizon` / `tools/adaptive_horizon.py` |
| **Execution Runtime (optional)** | Runtime instantiation and execution of formations across hosts |

## 7. Prospective Evaluation Protocol (`PROSPECTIVE / NOT_RUN`)

Compare four horizon policies under matched budgets and fixed task graphs:
1. `H0_single_block`: stop and yield after each single block.
2. `H1_static_horizon`: compute $\mathcal{H}_0$ once without mid-run admission or bypass.
3. `H2_adaptive_horizon`: full 8-transition adaptive horizon (`Advance`, `Bypass`, `Admit`, `Re-prioritize`).
4. `AG-ODR`: autonomy-first / owner-decision-ratio arm (`PROSPECTIVE / NOT_RUN`; compares direct `A_chain` execution against structured `PREE+GDSS` on `I / N_tasks` and verified completion).

Primary metrics: strict task completion rate, owner interventions $I$, total cost $C$, and utility $\Delta V - \lambda C - \mu I$. Status: `PROSPECTIVE / NOT_RUN`.
