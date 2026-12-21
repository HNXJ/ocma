# OCMA-xPREE-xGDSS v1: Uniform-Substrate Swarm Formation

- **Formation:** `ocma-xpree-xgdss`, version 1
- **Owner:** OCMA
- **Status:** Canonical swarm formation, v1 (established 2026-12-02 by owner direction; basis for the `OCMA-1` paper). Aligned with [formations/README.md](../README.md), [OCMA-PREE v1](../ocma-aux-pree/README.md), and [OCMA-GDSS v1](../ocma-aux-gdss/README.md).
- **Scope:** Reusable uniform-substrate swarm formation across OCMA, `jnwb`, `jaxfne`, and other scientific/engineering repositories.

## 1. Purpose and Distinction from Default PREE–GDSS

Default `ocma-aux-pree` and `ocma-aux-gdss` assume capability stratification across model families and tiers (a frontier orchestrator, a strong critic/reviewer, and lightweight execution workers). **`ocma-xpree-xgdss`** removes model-tier stratification and holds the model substrate **uniform** across every agent in the swarm: a homogeneous pool of lightweight, fast "hydrogen-class" models (for example, `claude-haiku-5-5` or equivalent small-footprint models).

Functional specialization is induced without capability hierarchy through three coupled constraints:
1. **Structural Role Separation:** Discrete role authority, write scopes, and lane isolation.
2. **Epistemic Mindset Conditioning:** Orthogonal operational objectives (*Strategist*, *Builder*, *Falsifier*, *Auditor*, *Reductivist*, *Synthesizer*) assigned per packet or round.
3. **Ontology-Constrained Peer Arbitration:** Bounded peer scoring under [work_ontology.md](../../method/work_ontology.md) (`W8`) and [ontology_core.md](../../method/ontology_core.md), subordinate to executable L1/L2 verification gates.

It introduces **no new permanent roles**, **no voting infrastructure**, and **no parallel tracking stack**. It specializes the shared two-mode adaptive block contract in [formations/README.md](../README.md) rather than adding a third formation mode.

## 2. Dual Swarm Modes (`xPREE` and `xGDSS`)

Like stratified `PREE–GDSS`, `ocma-xpree-xgdss` uses only two bounded-block modes with adaptive (never fixed) alternation:

- **`xPREE` (Horizontal First-Order Swarm — goal advancement):**
  - **xP (Plan):** *Strategist* drafts a dependency-ordered batch from canonical `artifacts/` stacks while a non-writing *Falsifier* checks baseline SHAs, falsifiable closing checks, and stop rules.
  - **xR (Pre-Execution Review):** Non-writing *Auditor* verifies packet scope, authority boundaries (`owner-reserved boundaries`), and negative controls before dispatch.
  - **xE (Parallel Execute):** *Builder* hydrogen agents execute isolated worktree packets in parallel inside the global 3-concurrent-lane cap (each receives an explicit `extended`-tier packet specifying Read, Write, Accept, Expect, Siblings, Controls, and Stop when).
  - **xE (Peer-Scored Evaluate & Boundary):** Blind round-1 *Auditor*/*Falsifier* W8 scoring against executable L1/L2 checks; *Synthesizer* (`keeper`) reconciles `artifacts/` stacks and emits the minimal block receipt.
- **`xGDSS` (Horizontal Second-Order Swarm — corrective optimization):**
  - **xG (Ground):** Measure live commit SHA, gate coverage, wall/token cost, instruction bytes, and open friction.
  - **xD (Diagnose):** Parallel mindset diagnosis over the four canonical defect classes: *Reductivist* targets *Overflow* (excess computation, bloated rules, redundant checks); *Falsifier* targets *Underflow* (missing guards, unpinned baselines, untested edge cases); *Auditor* targets *Drift* (spec-code-receipt divergence); *Builder*/*Helper* targets *Friction* (brittle paths, dependency breaks).
  - **xS (Simplify):** *Reductivist* strips verified excess while preserving every active obligation, test invariant, and semantic scope.
  - **xS (Strengthen):** *Falsifier* and *Builder* land red-first guards, planted-mutant checks, and mechanical enforcement.
  - **No-op stop rule:** If **xG**/**xD** finds no material defensible correction, make zero edits, verify gates on the unchanged baseline SHA, record a no-op receipt, and transition back to `xPREE` or a terminal state (`COMPLETE`, `BLOCKED`, `DEFERRED_TO_OWNER`).

## 3. Role × Mindset Matrix

All agents share the uniform hydrogen-class substrate (`extended` context tier) and operate strictly within a 1-2-3-1 role schema. Workflow role-mindsets below are orthogonal to task-conditioned epistemic orientation in [epistemic_mindset_space.md](../../method/epistemic_mindset_space.md):

| Role (Level) | Assigned Mindset(s) | Write Scope | Active Modes | Primary Epistemic Function | Guarded Failure Mode |
|---|---|---|---|---|---|
| `orchestrator` (L1) | **Strategist** | Dispatch & decisions (non-owner-reserved) | `xP`, block boundary | Dependency ordering, lane batching, `xPREE`/`xGDSS` routing, terminal state declaration | Goal drift; solved by immutable `goal_stack.md` / `fact_stack.md` |
| `keeper` (L2) | **Synthesizer** | `artifacts/` stacks & branch integration | `xE` boundary, `xS` | Deduplicate issues, verify W >= 0.6 + gates before merge, stamp `state.md` & block receipts | Merging unverified diffs; solved by mandatory non-writer `reviewer` sign-off |
| `reviewer` (L2) | **Auditor** / **Falsifier** | Read-only (no implementation writes) | `xR`, `xE` eval, `xD` | Blind W8 scoring with path:line locators, caller-graph and negative-control checks | Sycophancy; solved by blind round-1 scoring and red-first mutant checks |
| `worker` (L3) | **Builder** | Isolated packet `Write` paths in own lane | `xE` exec, `xS` strengthen | Red-first test + minimal code/doc change within packet boundaries | Context omission or scope creep; solved by `extended` preamble and diff scope check |
| `checker` (L3) | **Auditor** | Read-only on audit/eval (bounded edit only on authorized check/cleanup passes) | `xR`, `xE`, `xG` | Verify config, lint, selfcheck, artifacts, and affected/full pytest gates or cleanup contracts | Vacuous PASS; solved by checking failure on planted defect / baseline |
| `critic` (L3) | **Falsifier** | Read-only | `xP`, `xR`, `xD` | Adversarial falsification: hunt correlated blind spots, missing controls, `Underflow` | Unbounded skepticism; solved by requiring concrete counterexample or falsifier |
| `helper` (L4) | **Reductivist** / Operator | Bounded repair or cleanup packet | `xD`, `xS` simplify | Trim measured redundancy/cost (`Overflow`), repair environment/tooling friction | Destructive deletion; solved by read-before-delete and invariant preservation checks |

## 4. Context Tier and Harness Alignment

Because hydrogen-class models have smaller working capacity for implicit conventions, `ocma-xpree-xgdss` binds every agent in the swarm to the following invariants:
1. **Mandatory `extended` context tier:** Lightweight/small-footprint models are bound to `extended` context scaffolding. Every hydrogen packet includes explicit glossary definitions, bounded retrieval steps (locate via grep before reading), exact command/path provenance rules, and stop conditions—adding domain scaffolding without weakening reasoning demands.
2. **Risk-proportional verification:** Bounded `reviewer`/`checker` packets run targeted gates plus literal, dynamic, and glob callers instead of unconditional redundant full-tree reruns; full suites remain mandatory on integration and release boundaries.
3. **Cross-host budget & hygiene:** Always-loaded instructions must respect a compact deterministic context budget (e.g., 24,000-byte UTF-8 cap) across supported hosts, and every concurrent writer lane runs in an isolated clone or worktree (`_temp_*` naming, prompt cleanup at merge).

## 5. Peer Scoring and Evidence Arbitration

1. **Ontology grounding:** Every worker diff and report is a scored unit evaluated on `W8` ([work_ontology.md](../../method/work_ontology.md)) using the signed scale (`+1.0`, `+0.6`, `+0.2`, `0.0`, `-0.6`, `-1.0`, `null`) and verifiable-locator requirement of [ontology_core.md](../../method/ontology_core.md).
2. **Evidence precedence:** Executable L1/L2 verification receipts strictly dominate L3 peer ratings. A passing W8 score can never override a failing test, lint, or portability gate.
3. **Agreement & null diagnostic:** When multi-rater peer scoring is invoked on consequential diffs or `OCMA-1` evaluation rounds, scorers submit blind round-1 ratings before optional 1-round evidence feedback, and Krippendorff's alpha per group is compared against a 1000-draw shuffled null (post-feedback alpha is recorded as non-independent).
4. **Merge threshold:** Integration into `dev` requires `W >= 0.6`, zero factor scored at `-1`, executable gate PASS, and `keeper` diff inspection (`work_ontology.md`). Consensus confers no authority outside packet scope (`owner-reserved boundaries`).

## 6. Uniform-Swarm Failure Modes and Structural Mitigations

| Failure Mode | Mechanism in Uniform Hydrogen Swarms | Structural Mitigation in `ocma-xpree-xgdss` |
|---|---|---|
| **Correlated blind spots** | Shared weights and training priors cause agents to miss the same subtle defect simultaneously | Orthogonal mindset conditioning (*Falsifier* vs *Builder*), blind round-1 scoring, L1/L2 executable gates, shuffled-null alpha diagnostic |
| **Context fragility** | Small models drop unstated invariants, relative-path rules, or byte/stack caps across turns | Mandatory `extended` context tier, explicit packet fields (`Read`, `Write`, `Accept`, `Stop when`), deterministic pre-commit gates |
| **Coordination overhead** | Peer chatter scales $O(N^2)$ and exceeds the resource budget of stratified execution | Star/blackboard state over existing `artifacts/` stacks, max 1 evidence-feedback round, 3-concurrent-lane cap, mandatory `xGDSS` **No-op stop rule** |
| **Sycophancy** | Uniform peers rubber-stamp plausible diffs without checking negative controls or cited lines | Strict writer / non-writer role separation, resolvable `path:line` citation rule, red-first / planted-mutant falsifiers, W8 `-1` veto on unverified values |
| **Authority leakage** | Swarm consensus treats majority agreement as permission to alter goals, tests, or `main` | Hard owner-reserved boundary; `reviewer` / `checker` / `keeper` veto; automated hook/branch/policy-home guards |

## 7. `OCMA-1` Experimental and Ablation Design

[EVAL_PROTOCOL.md](EVAL_PROTOCOL.md) specifies the preregistered, matched-gate comparative evaluation protocol (`CONFIRMATORY_COMPLETE at c4d6198`). `ocma-xpree-xgdss` supplies the experimental framework for the `OCMA-1` manuscript by separating **organizational structure** from **model-scale stratification** under matched executable gates:

- **Primary hypothesis ($H_1$):** Under identical executable gates and uniform hydrogen-class models, adding ontology constraints (`W8` + `ontology_core.md`), Role × Mindset specialization, `extended` context scaffolding, and adaptive `xPREE`/`xGDSS` blocks changes verified task completion, defect detection, and cost per verified advance relative to single-agent and unconditioned-swarm baselines.
- **Controlled 5-arm ablation design:**
  1. **Arm 1 — single hydrogen baseline:** One unassisted hydrogen-class agent executing tasks sequentially.
  2. **Arm 2 — unconditioned homogeneous hydrogen swarm:** Equal agent count $N$ and uniform substrate, but generic prompts without Role × Mindset differentiation, W8 arbitration, or `xGDSS`.
  3. **Arm 3 — `ocma-xpree` only:** Full Role × Mindset + `extended` tier + W8 arbitration under `xPREE`, with second-order `xGDSS` blocks disabled.
  4. **Arm 4 — full `ocma-xpree-xgdss`:** Complete dual-mode swarm with evidenced `xGDSS` nominations and no-op stop rule.
  5. **Arm 5 — stratified `ocma-aux-pree`/`ocma-aux-gdss` reference:** Existing heterogeneous model-tier baseline (`orchestrator` frontier, `reviewer` mid/strong, `worker` lightweight).
- **Matched-gate measurements:** Gate pass rate (L1/L2), W8 score distribution and Krippendorff's alpha vs shuffled null, planted-mutant detection rate, wall-clock duration, total tokens / API cost per verified task, and false-consensus (sycophancy) incidence.
- **Explicit non-claims:** Comparative superiority, parity, or cost-efficiency of `ocma-xpree-xgdss` over stratified `ocma-aux-pree`/`ocma-aux-gdss` or single-agent baselines remain **unvalidated until empirically measured** under matched gates.

## 8. Output Contract (Minimal Block Receipt Extension)

Every `ocma-xpree-xgdss` block emits the 11-field receipt defined in [formations/README.md](../README.md) (`block ID`, `formation`, `effort`, `focus`, `baseline / result SHA`, `verified delta`, `cost if measured`, `evidence`, `failures / blockers`, `stack changes`, `next`), recording five swarm metadata keys inside `evidence` / `verified delta`:
- `substrate`: exact uniform model identifier (e.g., `claude-haiku-5-5`)
- `context_tier`: `extended`
- `active_mindsets`: list of role × mindset pairs instantiated in the block
- `W8_summary`: verified score mean/range and any `-1` triggers (or `n/a` for read-only ground blocks)
- `alpha_vs_null`: Krippendorff's alpha vs 1000-draw shuffled null when multi-rater scoring runs, else `n/a`
