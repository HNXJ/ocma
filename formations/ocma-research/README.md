# `ocma-research` — Closed-Loop Research Formation Family (v3.1)

**Status:** Canonical research workflow family, v3.1 (`prospective / empirically unvalidated` end-to-end). v3.1 revises Steps 6–8 (defence, ruling, repair re-check); Step 5 adds item counts per arm, evidence for stated failure causes, and raw gains (2026-12-22). `OCMA-P3` evaluated the frozen v2 text at `ocma@df006a1`. Shared rules: [formations/README.md](../README.md) and [ontology_core.md](../../method/ontology_core.md) ("Violations, attack, and defence").

Agents are not asked to comply or approve: given the work, its objectives, and the ontology, they report violations and quality.

## Tracks

| Track | Deliverable | Track-specific Steps 1–4 |
|---|---|---|
| [`ocma-research-science`](../ocma-research-science/README.md) | Empirical/computational findings from data | NWB/invariant gate; explore/confirm split |
| [`ocma-research-mathcode`](../ocma-research-mathcode/README.md) | Verified math, proofs, scientific code | Pinned env, green baseline, held-out workloads, oracle checks |
| [`ocma-research-literature`](../ocma-research-literature/README.md) | Reviews, meta-analyses, meta-studies | Frozen protocol, retrieval provenance, certainty grades |

Choose one track per block by evidence source (mixed studies split at Step 3 into linked single-track sub-studies).

## Shared 10-Step Loop

1. **Inputs** (track): provenance, versions, study scope.
2. **Standardization & invariant gate** (track): emit `UNASSESSABLE:<CODE>` rather than silent coercion.
3. **State initialization & budget reservation** (track): form $S_0$, fix held-out acceptance set before outcome-informed work, reserve fail-closed 3-channel cost/resource bounds.
4. **Tiered verification** (track): produce $R_t = f(S_t)$ separating **L1** (operational + invariants), **L2** (deterministic rerun + `L2-ORACLE` vs. `L2-INTERNAL`), and **L3** (authentic full-scale held-out criteria). Calibrate judges/falsifiers on authentic-scale packets, never toy stubs.
5. **Provenance audit & frontend packaging:** Verify arm definitions, denominators (attempted/scored/dropped, paired alignment), clustering units, power provenance, and amendments. State failed/null results before explanations; state causes as facts only with evidence; report raw gains (losses included), selecting versions on validation not test. Strip internal `ledger`/`receipt`/path jargon from `Main` while preserving nulls to compose $P_t = (\text{Main}, \text{Supplement}, \text{Appendix}, \text{Letter to Reviewers})$.
6. **Attack and score:** $n$ blind non-writer reviewers attack $P_t$ with rule, locator, and defect ("No violation found" is valid), producing $E_t = (e_1, \dots, e_n)$ on [review_rubric.md](../../method/review_rubric.md) (`20-20-20-20-20`, `86–90` landmark parity, `>= 90` airtight, `< 75` flawed) plus diagnostic $\mathcal{Q}=(V,E,C)$ and Communication (uncalibrated, no new thresholds).
7. **Defence, ruling, and state update:** Author concedes/repairs or rebuts each attack; a non-party rules upheld, dismissed, or open against primary receipts; every repair is re-checked by a non-writer. Update $S_{t+1} = U(S_t, R_t, P_t, E_t)$, retaining all negatives/nulls. Checked by `tools/review_record.py`; run by `method/review.js`.
8. **Bounded internal acceptance & scope-coherence gate:** Advance to Step 9 (with any open attack listed for the human) if zero upheld attacks remain outstanding and all $n$ blind Step 6 scores return unanimous unconditional `ACCEPT` at or above the threshold (or the track's declared acceptance checks for packages without a manuscript); post-ruling scores are reported alongside, non-decisive; only-dismissed shortfalls escalate transparently. Else loop to Step 4 if $t+1 < T_{\max}$ and budget remains, or escalate to Step 9 with dissent summary at $T_{\max}$/budget cap or **Scope-Split** if `>= 2` rounds expose fresh boundary defects without convergence.
9. **Human decision gate:** Human inspects digest, dissent, and scope-split options. Default-branch pushes, tags, releases, and publication remain owner-reserved.
10. **Methodological feedback:** Log a **Block-End Evaluation-Integrity Record** in `artifacts/memory.md` (or `open_stack.md`, never a parallel tracker) and apply the **4-step historical generalization rule**: (1) record locator, (2) strip domain nouns for mechanism, (3) promote to narrowest layer (`validator/test > skill > formation > rule`), (4) attach falsifier and retirement trigger.

## Block-End Evaluation-Integrity Record (Dynamic-Yet-Slow Adaptation)

Log with locators: **Score/reward hacking**, **Goodhart's law**, **Score corruption**, **Unstable evaluations**, **Reviewer error** (dismissed false-attack share + missed planted/listed hazards), **Claim-narrowing inflation** (shrinking claims for `ACCEPT` without raising $E$/$C$). Classify block progress separately as **Corrective** ($V$), **Evidential** ($E$), and **Scientific** ($C$; decisive negatives can advance $E$ and $C$). Never amend frozen confirmatory criteria mid-block; refine OCMA **dynamically yet slowly** across blocks with falsifiers and negative controls.

## Cross-Project Evidence Behind the Loop

| Failure Mode | Evidence (public locators; author-reported marked) | Loop Mechanism |
|---|---|---|
| Construct mismatch | `JaxFNE` `9/10` ran, `2/10` reproduced (`paper/main.md` C1); `OCMA-3` `41/42` planted vs `0/10` authentic (C5); `OCMA-P3` stub Gate 4 | L1/L2/L3 + authentic scale (Step 4) |
| Over-bundled non-convergence | Author-reported: ~8 bundled studies exposed new boundary claims each round | Provenance audit (5) + Scope-Split (8) |
| Reviewer errors / uncalibrated scores | `OCMA-J24.1` `46` uncited scores; `n=63` calibration; 3 false claims rejected (author-reported) | Calibrated rubric (6) + ruling (7) |
| Clock/unit/precision hazards | `DANDI:000253` `-10.03/-10.20 ms` offset; `TF32` vs `float64` (author-reported) | `UNASSESSABLE:<CODE>` gate (2) |
| Cost overruns | `OCMA-P3` Gate 4 `77` vs `48` overrun; `OCMA-1/2` lean `A2`; `JNWB` Exp. 2 | 3-channel reservation (3) + lean default (4) |
| Frontend jargon leakage | Author-reported: `ledger`/`receipt`/paths in Results | Hygiene filter (5) |
| Explained-away fails / clipped gains | [Gao et al. 2026](https://arxiv.org/abs/2612.25603) (`max(0, change)`, `TNER` `-5.94` shown as `0.00`) | Evidence for causes + raw gains (5) |
| Literalist rubric fragility | `OCMA-P3` `SMK-02` (`PHASE0_INTERIM_CHECKPOINT.md` §6) | Integrity record + slow maintenance (10) |
| Unhelpful or harmful critique | `OCMA-P3` Phase 0 (`2/9`, `0/9` vs `4/9`; `6/9` w/ re-check); `OCMA-1` arm `C` `39/54` at `30×`; `OCMA-3` `5/5` counterexamples failed historical fix; `OCMA-P3` Phase 1 (`4,1,2,2 / 18`, `M3-M0 = -0.111`, `p = 1.00`, five of six datasets tied so it cannot exclude a benefit, `3.2×` cost; limits in private run records, uncheckable here: blinding broke `57/72`, `L3` self-reported, `25/215` timeouts) | Defence, ruling, re-check (7–8; mixed/untested) |
| Claim-narrowing inflation | Self-review narrowed claims without raising $E$/$C$ | $\mathcal{Q}=(V,E,C)$ + Step 10 classification |

**Qualification:** End-to-end `ocma-research` v3.1 is **prospective and empirically unvalidated** in all tracks. Uncontrolled single-family trials of Steps 6–7 (`self_review_2026-12-21.json`: `50` attacks, `46` upheld, `4` dismissed, `4/27` initial repairs failed re-check; `mathcode_review_2026-12-21.json`: `88` attacks, `82` upheld, `6` dismissed [`3` by owner after judge left open], `6/82` repairs failed first re-check [`4` then repaired], `8` repair-introduced defects [`6` repaired, `2` left with stated limit]) show executability only, not effectiveness.
