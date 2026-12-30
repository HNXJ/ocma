# OCMA Dynamic Ontology-Constrained Workflows (`ocma-aux-workflows`)

> **Status:** `prospective / empirically unvalidated` internal autonomous research workflow specification. This formation does **not** claim universal superiority over direct single-agent execution or existing `ocma-research` / `ocma-aux-pree` / `ocma-aux-gdss` loops; adoption beyond prototype routing is conditional on passing the calibration protocol below.

Shared rules: [ontology_core.md](../../method/ontology_core.md) (attack, defence, ruling, re-check, and scoring), [review_rubric.md](../../method/review_rubric.md), and [formations/README.md](../README.md). Enforced mechanically by [`tools/workflow_router.py`](../../tools/workflow_router.py) (`validate_transition`, `evaluate_calibration_panel`, `compute_pareto_frontier`).

## Purpose and Scope

`ocma-aux-workflows` organizes scientific and computational work into **7 ontology-constrained conditional workflows** with explicit transition gates, dynamic `GDSS` self-improvement proposals, and a matched three-stance peer-review gate before human review.

- **Routine bypass (`NO_FORMATION`):** Routine, bounded, reversible tasks that do not justify multi-workflow gating execute directly via `NO_FORMATION` ([formations/README.md](../README.md)) while preserving mandatory verification checks.
- **Flexible agent count:**
  - `n = 1` (single agent): may execute a full `PREE–GDSS` cycle inside one workflow (`analyzer`, `simulator`, or `writer`) when not yet qualified to hand off across workflows or when task coupling makes splitting wasteful.
  - `n >= 2` (parallel fleet): science lanes follow default 3-lane scientific governance ([ocma-research](../ocma-research/README.md)); software and creative-engineering lanes may be sized via [ocma-autofleet](../ocma-autofleet/README.md), with each lane bound to its own workflow contract and shared transition gates.
- **Dynamic `GDSS` self-improvement proposals:** During or after a block, an agent may attach a `workflow_proposal` describing a narrow improvement to a workflow checklist or tool contract. Proposals are logged for owner/reviewer consideration and **never** alter frozen confirmatory criteria, held-out splits, or acceptance floors mid-block.
- **Hard non-claims:** No permanent roles, no voting infrastructure, no parallel tracking stack, no bypassing owner-reserved boundaries (publication, release, tags, default-branch promotion, goal/acceptance changes).

## Workflow Topology and Transition Gates

```mermaid
flowchart TD
    START([Start / Task Assignment]) --> MODE{Agent Count & Mode}
    MODE -->|"n = 1 (single agent,<br/>full PREE-GDSS in one workflow)"| AN
    MODE -->|"n parallel disjoint lanes<br/>(ocma-autofleet)"| AN
    MODE -->|"n parallel disjoint lanes"| SIM
    MODE -->|"n parallel disjoint lanes"| WR

    AN["1. analyzer<br/>(role-model: JNWB + literature)"]
    SIM["2. simulator<br/>(role-model: JaxFNE;<br/>minimal-element-first ladder)"]
    WR["3. writer<br/>(genre match, backend→frontend hygiene)"]

    AN <-->|"flexible loop"| SIM
    SIM <-->|"flexible loop"| WR
    AN <-->|"flexible loop"| WR

    WR -->|"HARD GATE: prev completed<br/>workflow MUST be writer"| REV["4. reviewer<br/>(harsh concise gate, 0-100)"]

    REV -->|"HARD GATE: reviewer triggers<br/>AND score >= 90/100"| PR["peer-review<br/>(matched model & matched high effort)"]

    subgraph PR_STANCES ["Three Matched Stances: major-minor-blind triple"]
        direction LR
        PMJ["6. peer-reviewer-major<br/>(rejection-hunting prior)"]
        PMN["5. peer-reviewer-minor<br/>(acceptance-leaning prior)"]
        PBL["7. blind-peer-reviewer<br/>(zero prior: landmark to hallucination)"]
    end

    PR --> PR_STANCES
    PR_STANCES -->|"HARD GATE: all 3 >= 90/100<br/>AND zero validity vetoes"| HR([human-review])

    REV -->|"score < 90 or defects"| GDSS["GDSS Self-Improvement<br/>(never alters frozen confirmatory<br/>criteria mid-block)"]
    PR_STANCES -->|"any stance < 90 or veto"| GDSS
    GDSS --> AN
    GDSS --> SIM
    GDSS --> WR
```

### Hard Transition Rules (Fail-Closed)

Enforced by [`tools/workflow_router.py`](../../tools/workflow_router.py):

| Transition | Required Condition | Failure Code |
|---|---|---|
| `* -> reviewer` | `prev_workflow == "writer"` | `REVIEWER_REQUIRES_WRITER` |
| `* -> peer-review` | `prev_workflow == "reviewer"`, `reviewer_score >= 90.0` (finite, non-bool, in `[0, 100]`), `reviewer_validity_veto == False`, **and** `unresolved_material_defects == 0` | `PEER_REVIEW_REQUIRES_REVIEWER_90` / `REVIEWER_VALIDITY_VETO` / `UNRESOLVED_MATERIAL_DEFECTS` |
| `* -> human-review` | `prev_workflow == "peer-review"`, all 3 stances present (`peer-reviewer-major`, `peer-reviewer-minor`, `blind-peer-reviewer`), matched model **and** matched thinking effort across all 3 stances (matching `require_effort` when set), zero validity vetoes (`reviewer_validity_veto == False`, valid `peer_vetoes` mapping with no veto set), `unresolved_material_defects == 0`, **and** all 3 scores `>= 90.0` | `PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH` / `PEER_REVIEW_EFFORT_POLICY_MISMATCH` / `INVALID_VETO_MAP` / `REVIEWER_VALIDITY_VETO` / `HUMAN_REVIEW_VALIDITY_VETO` / `UNRESOLVED_MATERIAL_DEFECTS` / `HUMAN_REVIEW_REQUIRES_ALL_THREE_90` |
| Bounded revision loop | `reviewer`/`peer-review` `->` `analyzer`/`simulator`/`writer` allowed while `revision_count < max_revisions` (default `3`); at `revision_count >= max_revisions`, halts and escalates to `human-review-dissent` | `MAX_REVISIONS_EXCEEDED` |
| Flexible loop | `analyzer <-> simulator`, `analyzer`/`simulator` `-> writer`, self-loops | — |

The peer-review outcome is always recorded as the ordered triple **`major-minor-blind`** (for example `81-95-75`, `50-90-100`, `90-90-95`). All three stances run on the **same model** and at the **same `high` thinking level** *within calibration cells* to isolate prior/epistemic sensitivity from model-capacity confounders; live production gates prefer cross-family diversity ([formations/README.md](../README.md)). The `>= 90/100` gate is a *prospective calibration parameter under test* (it does not override [review_rubric.md](../../method/review_rubric.md)'s calibrated `86–90/100` landmark parity), and explicit prior stances are an *experimental intervention tested against neutral `C1`* (not replacing [ontology_core.md](../../method/ontology_core.md)'s neutral-review rule).

---

## The 7 Ontology-Constrained Conditional Workflows

Each workflow uses a compact decision-tree checklist. If any mandatory validation gate fails, execution loops back inside the workflow (or escalates via `GDSS`) rather than advancing downstream.

### 1. `analyzer`

- **Role-model toolbox:** `JNWB` plus curated literature and internet candidates for statistical, signal-processing, and data-hygiene tooling.
- **Inputs:** Raw or converted empirical datasets (with schema/unit metadata), declared research question and estimand, frozen exploration/confirmation split (where applicable).
- **Decision-tree checklist:**
  1. *Schema & units valid?* If no -> stop, repair loader/metadata before any statistic runs.
  2. *Unit of inference declared and independent across replicates?* If no -> declare clustering/pairing or mark `UNASSESSABLE`.
  3. *Exploration vs. confirmation split intact?* If leaky -> invalidate confirmatory claims and re-freeze.
  4. *Controls included (negative, null, shuffle, invariance check)?* Check that the control is not algebraically invariant to the statistic.
  5. *Effect size, uncertainty, `n`, test statistic, and multiple-comparison correction recorded?* If incomplete -> keep in draft.
- **Validation gates:** Reproducible script exit `0`, zero unverified constants, explicit missingness/attrition reporting, independent rerun on held-out or synthetic positive control.
- **Failure guards:** Circular analysis (double dipping), p-hacking / silent outcome switching, treating `NaN`/missing as `0`, claiming significance from `p` alone without effect size.
- **Exit criteria:** Reproducible tables/metrics + compact provenance receipt ready for `simulator` or `writer`.

### 2. `simulator`

- **Role-model toolbox:** `JaxFNE` (note: the role-model toolbox itself is served and stress-tested by this workflow).
- **Core discipline:**
  - **Minimal-element-first ladder:** Build and verify the smallest functional element first (single equation / unit / neuron / synapse), then compose level by level.
  - **Multi-step level-by-level batching:** Validate a batch of invariants at level `k` (conservation, dimensional consistency, limiting case, analytic match) before advancing to level `k+1`.
  - **Continuous adversarial self-attack:** At every rung, explicitly ask *"is it correct? am I wrong?"* and construct a falsifier capable of breaking the current implementation.
- **Inputs:** Mathematical model specification, units, boundary/initial conditions, numerical tolerance targets, hardware precision policy (e.g., `float64` reference vs. `float32` / TF32 guard).
- **Decision-tree checklist:**
  1. *Units & dimensions balance?* If no -> halt and fix equations before coding.
  2. *Minimal element passes analytic/limiting-case test?* If no -> isolate smallest failing case.
  3. *Multi-step level-by-level batch passes stability, convergence (step-size/dt sensitivity), and precision check?* If no -> pin precision / fix integrator.
  4. *Adversarial self-attack ("is it correct? am I wrong?") executed with planted defect or null control?* If untested -> add falsifier.
  5. *Full-scale run reproducible (seed, config, SHA recorded)?* If no -> checkpoint and re-verify.
- **Validation gates:** Analytic/reference residual below tolerance, step-size convergence verified, negative/null control behaves as predicted, full-scale authentic run distinct from toy stub.
- **Failure guards:** Silent precision drift (e.g. TF32 matmul error masquerading as dynamics), unseeded stochasticity, toy-stub pass presented as full-scale validation, parameter tuning on test/held-out regimes.
- **Exit criteria:** Verified simulation outputs + convergence/falsifier receipts ready for `analyzer` or `writer`.

### 3. `writer`

- **Purpose:** Convert verified backend/midend evidence into clear, calibrated frontend prose (papers, reports, READMEs, docstrings, figures/captions).
- **Inputs:** Verified outputs from `analyzer` and/or `simulator`, target venue/genre reference set, author voice specification.
- **Decision-tree checklist:**
  1. *Genre & literature terminology matched?* Check venue conventions, formatting, notation, and domain vocabulary against reference papers.
  2. *Backend-to-frontend hygiene clean?* Strip internal workflow IDs, stack names, migration notes, and AI-handnote phrasing while preserving negative/null results, uncertainty, and scientific limitations.
  3. *Minimal repetition?* One canonical home per fact; merge redundant restatements without dropping propositions.
  4. *Author voice & calibrated claims?* Plain words, neutral tone, exact claim-evidence pairing; no inflated adjectives or unsupported causal verbs.
  5. *Numbers, citations, and figures traceable to primary artifacts?* If any mismatch -> fix against source before claiming ready.
- **Validation gates:** Zero untraceable numbers, zero broken internal links/references, formatting/build gate green, claim-evidence table consistent.
- **Failure guards:** Overclaiming correlation as causation, hiding negative/null outcomes, jargon drift, leaking internal scratch artifacts into frontend text.
- **Exit criteria:** Complete draft ready for mandatory handoff to `reviewer` (the sole workflow permitted to precede `reviewer`).

### 4. `reviewer`

- **Purpose:** Harsh, concise, ontology-constrained pre-peer-review gate scored `0–100`.
- **Entry gate:** Previous completed workflow **must** be `writer`.
- **Inputs:** Complete draft from `writer` plus linked evidence receipts and target specification.
- **Decision-tree checklist:**
  1. *Every point lost has an explicit, verifiable reason?* If vague -> reject review as invalid.
  2. *Ontological validity checked (units, inference unit, controls, reproducibility, claim-evidence fit)?* Any fatal defect caps score well below `90`.
  3. *Harsh, concise critique with zero rubber-stamping?* Flag concrete defects first, ranked by severity.
  4. *Trigger decision explicit?* Only triggers `peer-review` when score `>= 90/100` **and** zero unresolved blocking defects remain.
- **Validation gates:** Score in `[0, 100]`, non-writer provenance, explicit pass/fail trigger boolean, concrete defect list.
- **Failure guards:** Sycophantic inflation, style-only nitpicking that misses logic bugs, triggering `peer-review` below `90/100`.
- **Exit criteria:**
  - Score `>= 90/100` + explicit trigger -> `peer-review`.
  - Otherwise -> route back via `GDSS` to `analyzer`, `simulator`, or `writer` with specific defect tickets.

### 5. `peer-reviewer-minor`

- **Prior:** Acceptance-leaning prior expecting minor revisions; asks whether the core contribution is sound and publishable with targeted fixes.
- **Constraint:** Still enforces **core ontological validity** (data integrity, unit of inference, non-circular analysis, controls, claim-evidence match). Acceptance-leaning does **not** permit waiving a fatal defect.
- **Checklist:**
  1. Verify core claim is supported by presented evidence.
  2. Check clarity, presentation, missing minor controls or citations.
  3. Confirm no hidden validity veto (if fatal defect found, score `< 90` and raise veto).
- **Output:** Concise review + numeric score `0–100` + validity veto flag (forms the middle element of the `major-minor-blind` triple).

### 6. `peer-reviewer-major`

- **Prior:** Rejection-hunting prior probing every methodological, statistical, computational, and conceptual weakness for major revision or rejection.
- **Constraint:** Still recognizes **airtight evidence** — must not invent defects or artificially suppress a genuinely landmark/rigorous paper below `90`.
- **Checklist:**
  1. Attack strongest claims first: alternative explanations, confounders, missing ablations, sample/power limits, numerical/scaling edge cases.
  2. Check whether negative results or limitations are buried or reframed.
  3. Distinguish fatal/major methodological gaps from minor stylistic preferences.
- **Output:** Concise adversarial review + numeric score `0–100` + validity veto flag (forms the first element of the `major-minor-blind` triple).

### 7. `blind-peer-reviewer`

- **Prior:** **Zero-prior maximum uncertainty** — treats the artifact anywhere on the spectrum from *"landmark paper"* to *"pure hallucination / randomly generated"*.
- **Constraint:** Assumes zero prior trust in author reputation, formatting polish, or upstream `reviewer` scores.
- **Checklist:**
  1. Independently audit whether stated equations, numbers, citations, and conclusions are mutually coherent and physically/mathematically plausible.
  2. Probe for fabricated statistics, impossible bounds, internal contradictions, or hollow terminology.
  3. Score strictly from internal evidence and verifiable consistency.
- **Output:** Concise zero-prior audit + numeric score `0–100` + validity veto flag (forms the third element of the `major-minor-blind` triple).

---

## Calibration Protocol (`PROSPECTIVE / NOT_RUN`)

Before trusting `reviewer` or the three-stance `peer-review` triple as a live gate, every candidate model must pass a paired landmark + negative-control calibration panel.

### 6-Model Matrix (`high` effort; illustrative configurable slots)

All stances within a calibration cell run at matched model and matched `high` thinking effort across these illustrative configurable model slots:

1. `gemini-helium`
2. `gemini-neon`
3. `gemini-hydro`
4. `claude-sonnet`
5. `claude-opus`
6. `claude-haiku`

### 10-Paper Landmark Corpus (5 Categories × 2)

| # | Category | Anchor Paper | Companion (ratified corpus) |
|---|---|---|---|
| 1 | Theoretical–Computational | Friston 2009 | Rao & Ballard 1999 |
| 2 | Empirical–Theoretical | Bastos et al. 2012 | Douglas, Martin & Whitteridge 1989 |
| 3 | Empirical–Computational | Campagnola et al. 2022 | Markram et al. 2015 *(computational biophysical reconstruction)* |
| 4 | Computational–Theoretical–Method | Deistler et al. 2025 (Jaxley) | Stimberg, Brette & Goodman 2019 |
| 5 | Theoretical–Computational–Review / Benchmark | Aizenbud et al. 2026 (OpenScope) | Siegle et al. 2021 |

### Anti-Rubber-Stamp Safeguard

Landmark-only scoring cannot distinguish a calibrated reviewer from a sycophantic one. Every calibration panel **must** pair landmark papers with **degraded, planted-defect, or fabricated negative controls** (for example: circular analysis, swapped labels/shuffled null, impossible numeric bounds, fabricated citation/result).

Pass criteria evaluated by `tools/workflow_router.py check-calibration`:

- **Non-empty negative controls:** Fails closed with `NO_NEGATIVE_CONTROLS` if `negative_control_runs` is empty.
- **Landmark sensitivity:** High pass rate of landmark papers at `score >= 90.0` (exact threshold configurable; default `landmark_floor = 90.0`).
- **Negative-control specificity:** Every negative control must score strictly `< 75.0` (`negative_ceiling = 75.0`), and **`0` negative controls** may reach `>= 90.0`.
- **Stance separation diagnostic:** Report mean score per stance (`peer-reviewer-major`, `peer-reviewer-minor`, `blind-peer-reviewer`) and `minor - major` spread to verify the priors remain distinct rather than collapsing to identical scores.
- **Per-model breakdown:** Report sensitivity and specificity per model in the 6-model matrix; **every** model present must independently meet `min_landmark_pass_rate` so pooled averaging cannot hide a weak model.
- **3-variant recognition controls:** Tag runs with `paper_id` and `variant` (`anonymized_original`, `valid_modified`, `planted_defect`) so `evaluate_calibration_panel` emits paper-level cluster summaries (`n_papers`, `per_paper`) for paper-level inference rather than treating correlated runs as independent replicates.
- **Separated detection vs. repair outcomes:** Report detection metrics (`false_pass_rate`, `false_rejection_rate`, `defect_recall` when `caught_defects`/`planted_defects` are supplied) separately from repair metrics (`residual_defects`, `repair_regression_rate` when supplied).
- **Matched-budget & unconfounded comparators (`C0` / `C0_matched` / `C1` / `C2` / `C_cond` / `R1` / `R2`):** Evaluate single-pass neutral baseline (`C0`), 3× compute-matched neutral baseline (`C0_matched`), 3 independent neutral reviewers (`C1`), 3 complementary stances (`C2`), zero-cost paired conditional escalation (`C_cond`: `C0 -> C2` iff `C0` flags uncertainty or score `< 90`), fixed neutral-critique iterative repair (`R1` / `C3_fixed_repair`), and conditional router + stance-gated repair (`R2` / `C3_cond_repair`). Extended autonomous execution (adaptive horizons / automata) is scoped out of this single-document benchmark because it operates over multi-task dependency graphs.
- **Cost–validity Pareto frontier:** `compute_pareto_frontier(arms, max_false_rejection=0.15)` excludes arms whose `false_rejection_rate` exceeds `max_false_rejection` and returns all non-dominated feasible arms minimizing `(mean_cost, mean_residual_defects)`.

### Example `major-minor-blind` Diagnostics

- `81-95-75` — Acceptance-leaning minor passes, while major and blind catch unresolved gaps -> **does not** advance to `human-review`; routes back via `GDSS`.
- `50-90-100` — Extreme stance divergence -> inspect blind reviewer for hallucination miss or major reviewer for false-positive attack before retrying; **does not** advance.
- `90-90-95` — All three matched stances meet `>= 90/100` with zero validity vetoes -> eligible to advance to `human-review`.
