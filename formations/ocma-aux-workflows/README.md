# OCMA Dynamic Ontology-Constrained Workflows (`ocma-aux-workflows`)

> **Status:** `prospective / empirically unvalidated` (`PROSPECTIVE / NOT_RUN` for the full 6-model calibration matrix). Shared contract: [formations/README.md](../README.md), [ontology_core.md](../../method/ontology_core.md), [review_rubric.md](../../method/review_rubric.md). Enforced by [`tools/workflow_router.py`](../../tools/workflow_router.py).

Routine bounded tasks bypass directly via `NO_FORMATION`. Single agents (`n = 1`) may run a full `PREE–GDSS` loop inside one workflow (`analyzer`, `simulator`, or `writer`); parallel fleets (`n >= 2`) use [ocma-research](../ocma-research/README.md) or [ocma-autofleet](../ocma-autofleet/README.md). Agents may attach structured `workflow_proposal` metadata (`tools/workflow_router.py --proposal-json`; full lifecycle in [method/stream_automata.md](../../method/stream_automata.md)) without altering frozen confirmatory criteria or transition gating mid-block.

## Topology & Hard Transition Gates

```mermaid
flowchart TD
    START([Start]) --> AN["1. analyzer (JNWB + literature)"]
    START --> SIM["2. simulator (JaxFNE, minimal-first)"]
    START --> WR["3. writer (genre match, backend->frontend)"]
    AN <--> SIM
    SIM <--> WR
    AN <--> WR
    WR -->|"prev == writer"| REV["4. reviewer (harsh concise gate, 0-100)"]
    REV -->|"score >= 90, 0 vetoes"| PR["peer-review (matched model + effort)"]
    subgraph PR_STANCES ["major-minor-blind triple"]
        PMJ["6. peer-reviewer-major"]
        PMN["5. peer-reviewer-minor"]
        PBL["7. blind-peer-reviewer"]
    end
    PR --> PR_STANCES
    PR_STANCES -->|"all 3 >= 90, 0 vetoes"| HR([human-review])
    REV -->|"< 90 or defect"| GDSS["GDSS self-improvement"]
    PR_STANCES -->|"< 90 or veto"| GDSS
    GDSS --> AN & SIM & WR
```

| Transition | Required Condition | Failure Code |
|---|---|---|
| `* -> reviewer` | `prev_workflow == "writer"` | `REVIEWER_REQUIRES_WRITER` |
| `* -> peer-review` | `prev == "reviewer"`, score `>= 90.0` (finite, non-bool, `[0,100]`), `reviewer_validity_veto == False`, `unresolved_material_defects == 0` | `PEER_REVIEW_REQUIRES_REVIEWER_90` / `REVIEWER_VALIDITY_VETO` / `UNRESOLVED_MATERIAL_DEFECTS` |
| `* -> human-review` | `prev == "peer-review"`, all 3 stances present, matched model + effort (`require_effort` if set), valid `peer_vetoes` with zero vetoes, `unresolved_material_defects == 0`, all 3 scores `>= 90.0` | `PEER_REVIEW_MODEL_OR_EFFORT_MISMATCH` / `PEER_REVIEW_EFFORT_POLICY_MISMATCH` / `INVALID_VETO_MAP` / `REVIEWER_VALIDITY_VETO` / `HUMAN_REVIEW_VALIDITY_VETO` / `UNRESOLVED_MATERIAL_DEFECTS` / `HUMAN_REVIEW_REQUIRES_ALL_THREE_90` |
| Revision loop | `reviewer`/`peer-review` -> `analyzer`/`simulator`/`writer` while `revision_count < max_revisions` (default `3`), else `human-review-dissent` | `MAX_REVISIONS_EXCEEDED` |

Record peer-review triples as **`major-minor-blind`** (e.g., `81-95-75` fails -> `GDSS`; `50-90-100` divergence -> inspect; `90-90-95` eligible for `human-review`). Matched model/`high` effort isolates prior sensitivity *within calibration cells*; live gates prefer cross-family diversity. The `>= 90/100` gate and prior stances are experimental calibration parameters (not overriding `review_rubric.md` or `ontology_core.md`).

## The 7 Conditional Workflows

1. **`analyzer` (toolbox: `JNWB` + literature):** Verify (a) schema & units, (b) independent unit of inference (`UNASSESSABLE` otherwise), (c) intact explore/confirm split, (d) non-invariant negative/null/shuffle controls, (e) effect size, uncertainty, `n`, test, and multiple-comparison correction. Guards: double dipping, p-hacking, `NaN -> 0`, `p`-only claims.
2. **`simulator` (toolbox: `JaxFNE`):** Minimal-element-first ladder -> level-by-level batch invariants (units, stability, dt convergence, `float64` vs. `float32`/`TF32` precision) -> continuous adversarial self-attack (*"is it correct? am I wrong?"*) with planted defects/nulls -> seeded full-scale run distinct from toy stubs.
3. **`writer`:** Match venue terminology, strip internal workflow IDs/scratch jargon (preserving negative/null results & limits), keep one canonical home per fact, calibrate causal verbs, trace every number/citation/figure to primary artifacts. Sole predecessor allowed before `reviewer`.
4. **`reviewer`:** Entry `prev == writer`; non-writer `0–100` score with explicit reason per point lost, checking units, inference unit, controls, reproducibility, and claim-evidence fit. Triggers `peer-review` only at `>= 90/100` with zero blocking defects; else routes back via `GDSS`.
5. **`peer-reviewer-minor`:** Acceptance-leaning prior; still enforces noncompensatory validity vetoes. Middle element of `major-minor-blind`.
6. **`peer-reviewer-major`:** Rejection-hunting prior probing confounders, ablations, power, scaling, and buried nulls; must recognize airtight evidence. First element of `major-minor-blind`.
7. **`blind-peer-reviewer`:** Zero-prior audit (*landmark paper* to *hallucination*) judging solely internal coherence, bounds, equations, citations, and evidence. Third element of `major-minor-blind`.

## Calibration Protocol (`PROSPECTIVE / NOT_RUN`) & Pilot Evidence

**6-model slots (`high` effort):** `gemini-helium`, `gemini-neon`, `gemini-hydro`, `claude-sonnet`, `claude-opus`, `claude-haiku`.

**10-paper corpus (5 categories × 2):**

| # | Category | Anchor | Companion |
|---|---|---|---|
| 1 | Theoretical–Computational | Friston 2009 | Rao & Ballard 1999 |
| 2 | Empirical–Theoretical | Bastos et al. 2012 | Douglas, Martin & Whitteridge 1989 |
| 3 | Empirical–Computational | Campagnola et al. 2022 | Markram et al. 2015 |
| 4 | Computational–Method | Deistler et al. 2025 (Jaxley) | Stimberg, Brette & Goodman 2019 |
| 5 | Review / Benchmark | Aizenbud et al. 2026 (OpenScope) | Siegle et al. 2021 |

**Anti-rubber-stamp checks (`tools/workflow_router.py check-calibration`):** non-empty negative controls (`NO_NEGATIVE_CONTROLS` otherwise), landmark floor `>= 90.0` per model (not pooled), negative controls `< 75.0` (`0` at `>= 90.0`), stance spread diagnostics (`minor - major`), 3-variant recognition controls (`anonymized_original`, `valid_modified`, `planted_defect`) aggregated by `paper_id`, and separated detection (`false_pass_rate`, `false_rejection_rate`, `defect_recall`) vs. repair (`residual_defects`, `repair_regression_rate`) metrics.

**Comparators & Pareto frontier:** `C0` (single neutral pass), `C0_matched` (3× compute-matched neutral), `C1` (3 independent neutral), `C2` (3 complementary stances), `C_cond` (`C0 -> C2` iff `C0` flags uncertainty or `< 90`), `R1` (fixed neutral repair), `R2` (conditional stance-gated repair). `compute_pareto_frontier(arms, max_false_rejection=0.15)` returns non-dominated feasible arms minimizing `(mean_cost, mean_residual_defects)`.

**Empirical note (pilot calibration, negative multi-agent result preserved):** Pilot evaluation found the single-pass neutral baseline **`C0`** to be the strongest minimal baseline (multi-agent stances added cost without established net gain over `C0`). Evaluation distinguishes a three-way **`defect_class` trichotomy**: *demonstrated invalidity* (veto-eligible), *insufficient evidence* (localized below veto; distinct from fabrication), and *presentation deficiency* (non-veto). Material-conditioned escalation remains a prospective policy without claiming superiority over `C0`.
