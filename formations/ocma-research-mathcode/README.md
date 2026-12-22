# `ocma-research-mathcode` — Mathematics and Scientific Code Track

**Status:** Track of [`ocma-research`](../ocma-research/README.md) v3, new in v3. `prospective / empirically unvalidated`; no prospective evaluation yet. Run once, on OCMA's own tools ([record](../../evidence/ocma_review/mathcode_review_2026-12-21.json), [specification](../../evidence/ocma_review/mathcode_spec_2026-12-21.md)): one uncontrolled case.

**Scope.** Work whose deliverable is a verified mathematical result or verified scientific software: derivations, proofs, numerical methods and algorithms; expanding a repository or package (models, modules, APIs); optimizing one (speed, memory, numerical accuracy). The claim is that the mathematics or code is correct and performs as stated, not a finding about the world. Mathematics and code are treated as one thing: statements that must follow from one another. There may be no paper at all; the subject is whether the result is right, general, and as good as it can be; a study that uses the result runs in [`ocma-research-science`](../ocma-research-science/README.md). Steps 5–10 follow the [shared loop](../ocma-research/README.md#shared-10-step-loop).

Let $P$ denote the specification (problem and acceptance criteria), $K$ the codebase or package at a pinned commit, $L$ the theory and references that define the correct answer, and $T$ the existing tests and benchmarks.

1. **Inputs.** Assemble $(P, K, L, T)$: the specification with its acceptance criteria, the base commit and dependency lock, the references, and the current test and benchmark suites.
2. **Environment & numerical-invariant gate.** Pin the environment (interpreter, dependencies, backend, hardware) and run the full suite at the base commit; a red baseline is `UNASSESSABLE:BASELINE_RED` until fixed or recorded as known. Check dimensional and unit consistency of every equation touched, the precision policy (e.g., float32/TF32 vs. float64 matrix multiplication), determinism and seeds, and the floating-point comparison policy (relative and absolute tolerances, or ulps, declared before any test runs), and inventory the public API so that any change to it is declared.
3. **State initialization & budget reservation.** Agents read $(P, L)$, inspect $K$ and $T$, and propose candidate approaches $A$ and claims $H$ (correctness, complexity, accuracy, or speedup targets), forming
   $$S_0 = (P, K, L, T, A, H).$$
   Before any tuning or optimization, partition $T = (T_{\mathrm{dev}}, T_{\mathrm{held}})$: held-out workloads, problem instances, or parameter regimes never used to choose among approaches. Every bug fix starts from a failing test. Reserve budget per the shared Step 3.
4. **Tiered verification.** Produce $R_t = f(S_t)$ and verify:
   - **L1:** builds, imports, type and lint checks, the full existing suite, coverage of the changed lines reported, dimensional checks, and no undeclared public API change.
   - **L2:** agreement with independent answers within declared tolerances (`L2-ORACLE`): analytical or manufactured solutions, convergence order, conservation laws, a reference implementation, and property-based tests over randomized and edge-case inputs (empty, NaN, extreme or stiff parameters). For mathematics: every derivation or proof step checked symbolically or numerically, plus a counterexample search; machine-checked where feasible. Agreement only with the writer's own earlier outputs is `L2-INTERNAL`.
   - **L3:** authentic full-scale workloads on $T_{\mathrm{held}}$ (accuracy and performance at production scale), and the test suites of downstream consumers still pass. For a proof: an independent check by a non-writer or a proof assistant.

   State the time and memory complexity of each core operation the block writes or changes, next to the best known for the same result, and measure its scaling over at least three input sizes. A worse order than the best known is an open item with a reason or a repair, not a detail.

   An optimization claim reports the speedup with its uncertainty over repeated runs on named hardware, warm-up and compilation time separately, and any change in accuracy; accuracy is never traded for speed undeclared.

**Packaging (Step 5).** Main: what changed and why, in plain prose (README, docs, changelog). Supplement: public API diff, tolerance and benchmark tables with hardware, proof appendix. Appendix: receipts.

**What reviewers attack (Step 6; rubric Track C, uncalibrated).** In this order; an upheld correctness attack makes the rest moot until it is repaired:

1. **Correct?** A counterexample, a wrong step, unit, or edge case, a precision loss, a test that cannot fail.
2. **Right idea?** The concept or intuition behind it is wrong, or it solves a different problem from the one specified.
3. **General?** It holds only for the cases tried; an assumption is stronger than needed or never stated.
4. **Optimal?** The same result is known at lower complexity, memory, or code size: an operation done in $O(n^3)$ where $O(n^2 \log n)$ exists. The attack names the better method and shows it by argument or benchmark, with accuracy unchanged.
5. **New, if it says so?** It claims novelty but restates a known result, or an existing function already does it. Maintenance work that claims no novelty is judged on use.

**Review and acceptance (Steps 6–8).** Full independent non-writer `S_code` review; reviewers try to break the change (adversarial and edge-case inputs, precision) as well as read it, and the author defends it with a proof, a test, or a measurement, never with an assurance. Without a manuscript, Step 8 acceptance means every declared L1–L3 check passes and all reviewers return unconditional `ACCEPT`.

**Human gate (Step 9).** Merging to the default branch, tagging, releasing, and publishing a package stay owner-reserved.

**Basis.** Code that runs is not code that is correct. In the ten-paper `JaxFNE` replication suite, API qualification passed even where strict reproduction failed (`9/10` ran, `2/10` reproduced, both under stated conditions; `paper/main.md` C1); a falsifier that rescued `41/42` trials on planted defects rescued `0/10` on authentic ones (`paper/main.md` C5). Hence the held-out authentic workloads at L3.
