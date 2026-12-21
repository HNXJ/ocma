# `ocma-research` — Closed-Loop Research Formation Family (v3)

**Status:** Canonical research workflow family, v3.1 (`prospective / empirically unvalidated` end-to-end). v3.1 writes out Steps 6–8 as attack, defence, ruling, and re-check, which v2 and v3 already implied; Steps 1–5, 9, and 10 are unchanged in substance. v3 splits v2 into one shared loop and three tracks (owner ruling, HN, 2026-12-21). The `science` track keeps the v2 Steps 1–4 in substance; `OCMA-P3` evaluates the v2 text as frozen at `ocma@df006a1`. v2 was upgraded from v1 using cross-project failure evidence from `JaxFNE`, `JNWB`, `OCMA-1/2/3`, `OCMA-P2`, and `OCMA-P3`.

`ocma-research` formalizes a closed-loop human–AI research workflow: track-specific inputs, tiered verification, provenance-checked packaging, independent agents that attack the work while its author defends it, a human decision gate, and recursive methodological feedback back into OCMA itself. It composes existing OCMA ontology, `PREE`/`GDSS`, and verification primitives without creating permanent roles, a third primitive formation, or parallel trackers, and preserves all owner-reserved boundaries.

**One loop, one kind of agent.** An agent in this loop is not told to carry on, to comply, or to approve. It is given the work, its objectives, and the ontology it must satisfy, and it says where the work violates them and how good it is ([ontology_core.md](../../method/ontology_core.md), "Violations, attack, and defence"). Each track sets what counts as a violation.

## Tracks

| Track | Deliverable and evidence source | Track-specific Steps 1–4 |
|---|---|---|
| [`ocma-research-science`](../ocma-research-science/README.md) | New empirical or computational findings from data; the study owns its experimental and analysis design | NWB and physical-invariant gate; explore/confirm data split |
| [`ocma-research-mathcode`](../ocma-research-mathcode/README.md) | Verified mathematics and scientific code: derivations, proofs, algorithms, repository and package expansion, optimization | Pinned environment and green baseline; held-out workloads; oracle-based correctness |
| [`ocma-research-literature`](../ocma-research-literature/README.md) | Review and interpretation of published work: literature reviews, systematic reviews, meta-analyses, meta-studies; no experiment of its own | Frozen protocol; retrieval provenance; synthesis robustness and certainty grades |

**Track selection.** Choose by where the evidence comes from: new data or new analysis -> `science`; a mathematical result or code artifact whose correctness is the claim -> `mathcode`; published work only -> `literature`. One block runs one track. A mixed study is split at Step 3 into linked sub-studies, one track each: a package feature that a science study needs runs as a `mathcode` block whose verified release candidate becomes a `science` input; a review that re-analyzes shared raw data runs that re-analysis in `science`.

## Shared 10-Step Loop (v3)

Each track defines Steps 1–4; Steps 5–10 are shared and stated here once.

1. **Inputs** (track). Assemble the track's inputs with explicit provenance, commit/asset versions, and declared study scope.
2. **Standardization & invariant gate** (track). Bring inputs to the track's standard form and check its invariants; emit explicit `UNASSESSABLE:<CODE>` rather than silent coercion.
3. **State initialization & budget reservation** (track). Form the initial state $S_0$ (inputs, candidate methods, candidate claims $H$); fix the held-out acceptance set, as the track's Step 3 defines it (for `science`, whenever confirmatory inference is planned), before any outcome-informed work; and reserve fail-closed 3-channel cost/resource bounds (requests, metered credits, USD overage, plus host compute ceilings) before dispatch.
4. **Tiered analysis & verification** (track). Given current state $S_t$, produce results
   $$R_t = f(S_t),$$
   strictly separating three verification levels, each instantiated by the track (distinct from `artifacts/agents.md` evidence classes):
   - **L1:** operational execution plus the track's invariants.
   - **L2:** deterministic rerun plus recovery of known answers, `L2-ORACLE` (independent ground truth) vs. `L2-INTERNAL` (self-consistency only).
   - **L3:** authentic full-scale criteria on the held-out set fixed at Step 3.

   Prefer lean single-pass verified execution by default; escalate formation complexity only when marginal value is evidenced. Calibrate any automated judge or falsifier on authentic-scale packets, never toy stubs.
5. **Provenance audit & frontend packaging.** Before review, run a pre-review claim-to-receipt provenance check covering arm definitions, denominators, clustering units, power provenance, any outcome-informed amendments, and the track's own provenance items. Apply a **frontend hygiene filter** so `Main` uses plain scientific prose (no internal `ledger`, `receipt`, or raw file-path jargon) while preserving every negative and null result; place tables, specs, and receipts in Supplement/Appendix (track-specific contents) to compose
   $$P_t = (\text{Main}, \text{Supplement}, \text{Appendix}, \text{Letter to Reviewers}).$$
6. **Attack and score.** $n$ independent non-writer reviewer agents (e.g., $n = 3$) attack $P_t$ blindly to each other: each names every violation it finds with the rule broken, a verifiable evidence locator, and what is wrong, using the track's list of what to attack, and scores the work from 0 to 100 with a reason for every point lost. "No violation found" is a valid return. Their structured evaluations
   $$E_t = (e_1, \dots, e_n)$$
   are anchored to the calibrated `20-20-20-20-20` rubric ([../../method/review_rubric.md](../../method/review_rubric.md): `86–90` landmark parity, `>= 90` airtight methodology, `< 75` flawed/major revision) for manuscript-type packages, and the track's added review checks. Prospectively, reviewers also report the orthogonal diagnostic vector $\mathcal{Q} = (V, E, C)$ plus **Communication** defined canonically in `method/review_rubric.md` (noncompensatory validity gate $V$; uncalibrated $E$ and established $C$, distinct from potential contribution; no new numerical thresholds prior to calibration).
7. **Defence, ruling, and state update.** The author answers every attack: concede and repair, or rebut with evidence. A non-party to the attack and the defence fact-checks each rebutted attack against primary receipts and rules it upheld, dismissed, or open (reviewers also make factual errors; false attacks are dismissed explicitly, with the evidence, in the response letter). Every repair is re-checked by a non-writer before it counts. Then update
   $$S_{t+1} = U(S_t, R_t, P_t, E_t),$$
   preserving all failed, null, and superseded hypotheses together with iteration history. `tools/review_record.py` checks the record; `method/review.js` runs one attack–defence–ruling–score round.
8. **Bounded internal acceptance & scope-coherence gate.** If no upheld attack is outstanding and all $n$ reviewers in $E_t$, re-scoring after the rulings, return unanimous unconditional `ACCEPT` at or above the study's declared threshold (e.g., `>= 86` landmark parity or `>= 90` airtight methodology in `method/review_rubric.md`, or the track's declared acceptance checks for packages without a manuscript), proceed to Step 9 with any open attack listed for the human; otherwise, if $t + 1 < T_{\max}$ and budget remains, increment $t \leftarrow t + 1$ and return to Step 4. When weak evidence drives failure, identify the information deficit and prefer a discriminating experiment over default claim narrowing when feasible; claim narrowing remains appropriate when stronger evidence is unavailable or prohibitively expensive, without inflating $E$ or $C$. If $t + 1 = T_{\max}$ or the budget ceiling is reached, escalate directly to Step 9 with a structured dissent summary. If `>= 2` rounds keep exposing fresh boundary-claim defects across bundled sub-studies without score convergence, escalate early to Step 9 with a **Scope-Split / Decoupling** recommendation alongside the dissent summary.
9. **Human decision gate.** Human reviewer(s) inspect the compact frontend digest and decision letter (including dissent and any scope-split options). If accepted (including as a preserved negative/null result), finalize or advance to publication; otherwise update $S_{t+1}$ with the human ruling, verify remaining budget, increment $t \leftarrow t + 1$, and return to Step 4. Default-branch pushes, tags, releases, and publication stay owner-reserved.
10. **Methodological feedback (OCMA improves OCMA).** Regardless of whether Step 9 ends in acceptance, revision, or a preserved negative result, record a concise **Block-End Evaluation-Integrity Record** in existing `artifacts/memory.md` (or `artifacts/open_stack.md` when unresolved; never a parallel tracker) and distill recurring, evidence-backed workflow failures into a bounded methodological delta—with an explicit falsifier and negative control—to update OCMA's own formations, tracks, rubrics, or validators.

## Block-End Evaluation-Integrity Record (Dynamic-Yet-Slow Adaptation)

At the end of every `ocma-research` block, in any track, log any observed incidence of OCMA evaluation or methodology failure with concrete locators (`path:line` or receipt ID):
- **Score/reward hacking:** optimizing to satisfy a rubric score, reviewer wording, or gate without improving underlying scientific validity.
- **Goodhart's law:** a proxy metric or rubric clause losing construct validity once directly targeted.
- **Score corruption:** rubric drift, prompt/data leakage, non-independent review contamination, or ungrounded score inflation.
- **Unstable evaluations:** high inter-rater or seed variance, non-reproducible verdicts, or brittle literalist rubric edge cases.
- **Reviewer error:** the share of settled attacks that were dismissed (false attacks) and, where defects were planted, those nobody attacked (misses). Reviewers who only complain and reviewers who only agree both show up here.
- **Claim-narrowing inflation:** achieving `ACCEPT` by shrinking claims without raising evidential strength or established contribution, conflating corrective repair with discovery.

**Block-end advancement classification:** Classify progress in each block separately across three forms of advancement: **Corrective advancement** (eliminating invalidity or overclaiming, $V$), **Evidential advancement** (reducing uncertainty and discriminating competing explanations, $E$), and **Scientific advancement** (establishing consequential new knowledge, $C$, distinct from potential contribution; decisive negatives can advance $E$ and $C$, whereas inconclusive findings remain distinguishable even at $V = \text{ACCEPT}$).

**Adaptation policy:** Record incidents immediately; **never** amend frozen confirmatory criteria mid-block or overfit to a single noisy run. Apply small, paired methodological corrections **actively and dynamically yet slowly** across blocks—only once repeated or high-severity falsifiable evidence accumulates, separated from confirmatory runs and checked with an explicit falsifier and negative control.

## Cross-Project Evidence Behind the Loop

| Observed Failure Mode | Observed Evidence (Public Locators & Author-Reported Draft Runs) | Structural Mechanism |
|---|---|---|
| Construct mismatch (toy/API pass != scientific validity) | `JaxFNE` `2/10` strict (`paper/main.md`); `OCMA-3` `85.4%` synthetic vs. `0/20` authentic (`paper/main.md`); `OCMA-P3` stub Gate 4 failure (`artifacts/state.md`) | Tiered L1/L2/L3 verification levels + authentic-scale calibration (Step 4) |
| Peeling-onion non-convergence on over-bundled papers | `OCMA-P2` multi-round draft self-review (author-reported, pending public archival: bundling ~8 studies exposed deeper boundary claims each round without score convergence) | Pre-review provenance audit (Step 5) + Scope-Split escalation (Step 8) |
| Reviewer factual errors & uncalibrated scoring | `OCMA-J24.1` `46` uncited scores (`cases/jaxfne/council/stats/h6_table.txt`); `n = 63` PDF calibration (`method/review_rubric.md`); `OCMA-P2` draft self-review (`3` false reviewer claims rejected, author-reported) | Calibrated rubric ([review_rubric.md](../../method/review_rubric.md), Step 6) + fact-checked $E_t$ adoption (Step 7) |
| Silent clock, unit, and precision hazards | `DANDI:000253` `-10.03/-10.20 ms` LFP–spike clock offset (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`); float32/`TF32` vs. `float64` matmul drift (author-reported) | Physical-invariant & typed `UNASSESSABLE:<CODE>` gate (Step 2) |
| Cost overruns & model-conditioned tradeoffs | `OCMA-P3` Gate 4 `77` vs. `48` overrun (`artifacts/state.md`); `OCMA-1/2` lean `A2` (`paper/main.md`); `JNWB` Exp. 2 observational cost/timeout shifts (`evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md`) | Fail-closed 3-channel budget reservation (Step 3) + lean default execution (Step 4) |
| Internal jargon leaking into frontend prose | `OCMA-P2` draft self-review (author-reported: `ledger`, `receipt`, internal paths flagged in Results) | Frontend hygiene filter at packaging (Step 5) |
| Manual-only lessons learned | Cross-project failures fed back into OCMA only ad hoc | Explicit recursive Step 10 (Methodological feedback) |
| Literalist rubric fragility / unstable evaluation | `OCMA-P3` `Gate 4 v2.0` Stage A `SMK-02` (`PHASE0_INTERIM_CHECKPOINT.md` §6: unconditional BH-FDR clause rejected clean single-endpoint Archetype C) | Block-End Evaluation-Integrity Record + dynamic-yet-slow rubric maintenance (`Amendment v2.2`) |
| Criticism applied without a defence or a ruling | `OCMA-P3` Phase 0 (quarantined, descriptive, $n = 3$ datasets × 3 seeds; `paper/ocma_p3/PHASE0_M03_QUALIFICATION_REPORT.md` §3.1): one round of critique and repair without a re-check passed `2/9` (free) and `0/9` (ontology-bound) against `4/9` with no critique; with a re-check, `6/9`, two of them timeout rescues. `OCMA-1` arm `C` (review, optional repair, re-check) matched the lean arm, `39/54` each, at `30×` the cost (`evidence/ocma1_eval/confirmatory_report_2026-12-03.md` §2). `OCMA-3`: the writer was told to fix what `5/5` bogus counterexamples showed (`paper/main.md` C5) | Attack, defence, ruling, and re-check (Steps 6–8, v3.1) |
| Claim-narrowing inflation / compensatory scores | Authentic empirical re-analysis self-review (claim narrowing repaired `V` to `ACCEPT` without altering modest `E` or bounded `C`) | Prospective orthogonal $\mathcal{Q}=(V,E,C)$ + Communication diagnostic (`method/review_rubric.md`) & block-end advancement classification (Step 10) |

The v2 → v3 split rests on the tracks' different evidence sources and verification ladders, not on a measured gain. v3.1 rests on the critique row above, which motivates the defence and the ruling but does not show that they work: no arm in `OCMA-1/2/3` or `OCMA-P3` lets the author rebut an objection and a third party rule on it (in the `OCMA-3` pilots a critic could dismiss an auditor's findings, without hearing the author). The evidence on the re-check is mixed: no gain in `OCMA-1`, and in `OCMA-P3` Phase 0 a gain too small a sample to separate from the timeout rescues.

## Empirical Qualification

`ocma-research` v3.1 is **prospective and empirically unvalidated** end-to-end in every track. The `science` track's empirical replication leg is evaluated prospectively in `OCMA-P3` (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`, v2 text at `ocma@df006a1`); the `mathcode` and `literature` tracks have no prospective evaluation yet. Preserve this qualification until controlled prospective trials establish end-to-end effectiveness.
