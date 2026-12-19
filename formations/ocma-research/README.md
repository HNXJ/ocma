# `ocma-research` — End-to-End Empirical Research Formation (v1)

**Status:** Canonical research workflow formation, v1 (`prospective / empirically unvalidated` end-to-end).

`ocma-research` formalizes a closed-loop human–AI empirical research workflow—from raw data, metadata, and literature through standardized analysis, internal multi-agent peer review, and a human decision gate. It composes existing OCMA ontology, `PREE`/`GDSS`, and verification primitives without creating permanent roles or parallel trackers.

## Formal 9-Step Workflow

Let $D$ denote experimental data, $M$ metadata, and $L$ related literature.

1. **Inputs.** Assemble $(D, M, L)$ with explicit provenance and version identifiers.
2. **Standardization gate.** If $D$ is not in Neurodata Without Borders (NWB) format, run the `JNWB` conversion pipeline:
   $$D \leftarrow \mathrm{jnwb\_convert}(D, M).$$
3. **State initialization.** Agents read $(L, M)$, inspect $D$, and propose candidate methods and statistical tests $C$ together with candidate hypotheses $H$, forming the initial research state
   $$S_0 = (D, M, L, C, H),$$
   partitioning $D = (D_{\mathrm{explore}}, D_{\mathrm{confirm}})$ (by held-out sessions, subjects, or seeds) whenever confirmatory inference is planned.
4. **Analysis and discovery.** Given current state $S_t$, run exploration, modeling, and deterministic verification to produce results
   $$R_t = f(S_t).$$
5. **Internal submission package.** Compose a reviewable package from $(S_t, R_t)$:
   $$P_t = (\text{Main}, \text{Supplement}, \text{Appendix}, \text{Letter to Reviewers}).$$
6. **Independent internal peer review.** $n$ independent non-writer reviewer agents (e.g., $n = 3$) return structured evaluations
   $$E_t = (e_1, \dots, e_n)$$
   anchored to ontology criteria, verifiable evidence locators, and the calibrated `/100` rubric ([../../method/review_rubric.md](../../method/review_rubric.md)).
7. **State update.** Update the research state from the evaluation, draft, and verified progress:
   $$S_{t+1} = U(S_t, R_t, P_t, E_t),$$
   preserving all failed, null, and superseded hypotheses together with iteration history.
8. **Bounded internal acceptance gate.** If all $n$ reviewers in $E_t$ return unanimous unconditional `ACCEPT`, proceed to Step 9; otherwise increment $t \leftarrow t + 1$ and return to Step 4. To prevent infinite loops or forced consensus, enforce a hard iteration and budget bound ($t < T_{\max}$ and budget ceiling): if unmet by $T_{\max}$, escalate directly to Step 9 with a structured dissent summary (or a confirmed negative/null result).
9. **Human decision gate.** Human reviewer(s) inspect the compact frontend digest and decision letter. If accepted, finalize or advance to publication; otherwise update $S_{t+1}$ with the human ruling, increment $t \leftarrow t + 1$, and return to Step 4.

## Methodological Safeguards

1. **Anti-circularity and anti-p-hacking.** Separate exploratory discovery ($D_{\mathrm{explore}}$) from locked confirmatory evaluation ($D_{\mathrm{confirm}}$), label every analysis explicitly as exploratory or confirmatory, and retain every null or failed hypothesis in $S_{t+1}$ rather than silently pruning it across iterations.
2. **Termination and anti-sycophancy.** Run deterministic code, unit, and data-integrity checks (L1/L2) before LLM peer review. Bound the internal loop at $t \le T_{\max}$ so unresolved reviewer disagreement escalates to Step 9 with explicit dissent rather than looping indefinitely or converging through repeated unblinded exposure; apply fresh blinding across major revision rounds where warranted.
3. **Three-layer discipline.** Step 9 delivers a compact, natural **frontend** digest and decision letter to human reviewers; state $S_t$, methods, and structured evaluations $E_t$ live in the **midend**; Step 4 exploration, intermediates, and logs run in an unrestricted, productivity-oriented **backend** (respecting frozen baselines).

## Empirical Qualification

`ocma-research` v1 is **prospective and empirically unvalidated** end-to-end. Its empirical replication leg is evaluated prospectively in `OCMA-P3` (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`). Preserve this qualification until controlled prospective trials establish end-to-end effectiveness.
