# Adaptive Execution Horizons (`ocma-aux-adaptive-horizon`)

**Status:** Canonical Layer 1 extension, v1 (`tools/adaptive_horizon.py`; `AG-ODR` remains `PROSPECTIVE / NOT_RUN`). Shared contract: [formations/README.md](../README.md).

## 1. Objective & Horizon Model
Execute the maximal reachable sequence of authorized, executable tasks without avoidable owner interventions ($\mu I$) or weakened gates. Given dependency graph $G_t$, active authority $\mathcal{A}_t$, and remaining budget $R_t$:

$$\mathcal{H}_t = \operatorname{Reachable}(G_t \mid \mathcal{A}_t, R_t), \qquad \pi^* = \arg\max_{\pi} \mathbb{E}_{\pi}[\Delta V - \lambda C - \mu I] \quad (\lambda > 0, \mu > 0)$$

Hard constraints: never execute outside $\mathcal{A}_t$, never bypass mandatory gates, and reject unreadable/ambiguous graphs (cycles, unknown dependencies/statuses, un-gated `done` tasks, NaN costs/budgets) instead of reporting them blocked or exhausted.

## 2. Four Recursive Planning Scales

Authority/budget narrow downward ($\mathcal{A}_{\text{child}} \subseteq \mathcal{A}_{\text{parent}}$, $R_{\text{child}} \subseteq R_{\text{parent}}$); leaf workers spawn no nested subagent trees:

| Scale | Responsibility | Adaptation |
|---|---|---|
| **Strategic** | Owner goals & acceptance (`goal_stack.md`, `fact_stack.md`) | Owner-controlled |
| **Project / Horizon** | Tasks reachable under $\mathcal{A}_t$ and $R_t$ | Replanned on evidence |
| **Work-Package / Block** | `NO_FORMATION`, `PREE`, or `GDSS` | Adaptive per block |
| **Local** | Inline micro-`GDSS` or micro-`PREE` | Bounded inside block |

## 3. Six-Step Construction & Eight Adaptive Transitions
**Construct:** (1) sync `artifacts/` stacks -> (2) build acyclic $G_t$ -> (3) partition by $\mathcal{A}_t$ -> (4) compute $\mathcal{H}_t$ within $R_t$ -> (5) pick highest-priority ready task with smallest formation (`NO_FORMATION` direct single-pass when routine without formal formation or explicit `VOI` calculation) -> (6) persist `Horizon Ready`, `Deferred / Owner-Blocked`, `Resume Checkpoint`.

**Transitions:** (1) **Advance** (verified `done` -> **adaptive goal elaboration** if `todo_stack.md` empties before closure, avoiding **goal tripping**); (2) **Bypass** owner-blocked/unmet branches; (3) **Admit** only reversible in-authority subtasks; (4) **Re-prioritize** on new evidence; (5) **Escalate** on defects or evidenced genuine stagnation (bounded AGSDR-inspired exploration; [formations/README.md](../README.md#conservative-exploitation--bounded-adaptive-exploration-agsdr-inspired-principle)); (6) **Prune** redundant tasks; (7) **Checkpoint** remotely before yielding; (8) **Terminate** only at **peak checkpoint** ($\mathcal{T}_t = \varnothing$), `COMPLETE`, `ALL_REMAINING_OWNER_BLOCKED`, `WAITING`, `RESOURCES_EXHAUSTED`, or `NO_POSITIVE_VALUE_ACTION`.

## 4. Prospective Evaluation (`PROSPECTIVE / NOT_RUN`)
Compare `H0_single_block`, `H1_static_horizon`, `H2_adaptive_horizon` (full 8 transitions), and `AG-ODR` (`A_chain` direct vs. structured `PREE+GDSS` on $I/N_{\text{tasks}}$) under matched budgets; primary metrics: strict completion rate, $I$, $C$, and $\Delta V - \lambda C - \mu I$.
