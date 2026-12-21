# `ocma-research-science` — Empirical Research Track

**Status:** Track of [`ocma-research`](../ocma-research/README.md) v3. Steps 1–4 are the v2 Steps 1–4 in substance; the clauses shared by all tracks moved to the shared loop. `prospective / empirically unvalidated` end-to-end; its empirical replication leg is evaluated prospectively in `OCMA-P3` (v2 text at `ocma@df006a1`).

**Scope.** Studies that produce new empirical or computational findings from data, where the experimental and analysis design belongs to the study. Steps 5–10 follow the [shared loop](../ocma-research/README.md#shared-10-step-loop-v3).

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

Example: [../EXAMPLES.md](../EXAMPLES.md) §7.
