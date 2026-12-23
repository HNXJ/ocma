# `ocma-research-science` — Empirical Research Track

**Status:** Track of [`ocma-research`](../ocma-research/README.md) v3. Steps 1–4 are the v2 Steps 1–4 in substance; the clauses shared by all tracks moved to the shared loop. `prospective / empirically unvalidated` end-to-end; its empirical replication leg was evaluated in `OCMA-P3` (v2 text at `ocma@df006a1`), whose Phase 1 is complete and did not show a benefit ([evidence table](../ocma-research/README.md#cross-project-evidence-behind-the-loop)).

**Scope.** Studies that produce new empirical or computational findings from data, where the experimental and analysis design belongs to the study. The object under review is the study itself, from background to discussion; the paper is only its report. Steps 5–10 follow the [shared loop](../ocma-research/README.md#shared-10-step-loop).

Let $D$ denote experimental data, $M$ metadata, and $L$ related literature.

1. **Inputs.** Assemble $(D, M, L)$ with explicit provenance, commit/asset versions, and declared study scope.
2. **Standardization & physical-invariant gate.** If $D$ is not in Neurodata Without Borders (NWB) format, run the `JNWB` conversion pipeline:
   $$D \leftarrow \mathrm{jnwb\_convert}(D, M).$$
   Verify physical units, sampling rates, clock alignment (e.g., LFP-vs-spike offsets), numerical precision (e.g., float32/TF32 vs. float64), and schema completeness; emit explicit `UNASSESSABLE:<CODE>` rather than silent coercion.
3. **State initialization & budget reservation.** Agents read $(L, M)$, inspect $D$, and propose candidate methods and statistical tests $C$ together with candidate hypotheses $H$, forming initial state
   $$S_0 = (D, M, L, C, H),$$
   partitioning $D = (D_{\mathrm{explore}}, D_{\mathrm{confirm}})$ (by held-out sessions, subjects, or seeds) whenever confirmatory inference is planned, and reserving budget per the shared Step 3.
4. **Tiered analysis & verification.** Given current state $S_t$, run analysis, exploration, and tiered verification to produce $R_t = f(S_t)$:
   - **L1:** operational execution + physical invariants.
   - **L2:** deterministic rerun + synthetic/analytical recovery (`L2-ORACLE` vs. `L2-INTERNAL`).
   - **L3:** authentic full-scale held-out scientific criteria.

**What reviewers attack (Step 6; rubric Track A).** Each link of the study, against the ontology and the study's own declarations:

| Link | A violation is |
|---|---|
| Background → hypotheses | a hypothesis the background does not motivate, a known rival left out, an assumption never stated |
| Hypotheses → design | a paradigm or control that cannot tell the hypotheses apart; the wrong inferential unit; a design changed after seeing outcomes |
| Data → method | wrong units, clocks, or alignment; exclusions without a rule; $D_{\mathrm{confirm}}$ touched before confirmation; the unit the claim generalizes over (animal, session, or trial), or a duplicate of one observation, on both sides of a split; scaling or selection fitted on test data |
| Method → results | a declared test not run or replaced; an exploratory finding presented as confirmatory; missing falsifier, multiplicity correction, or uncertainty; a null left out |
| Results → interpretation | a conclusion wider than the contrast, an unexcluded rival, a cause claimed from a correlation |

The author defends each link: why this design answers this question, and what the result would have looked like had the hypothesis been false. An exploratory study is defended as exploration and is not faulted for having no hypothesis.

Example: [../EXAMPLES.md](../EXAMPLES.md) §7.
