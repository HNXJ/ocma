# memory

Verified lessons the code and git do not show. This project only.

- Trigger: stack check chained as `<stack_checker> . | head -1 && git commit ... && git push`. Cause: the pipe
  returns head's exit code, so REVISE (rc 1, 3 majors from T-37 placed above problem fixes) was pushed as `896bfeb`
  on 2026-11-23. Evidence: commit `896bfeb` (2026-11-23). Repair: run the checker alone, capture `rc=$?`, push only on rc 0 (fixed in the next commit).
  Scope: every gate run before a commit in this repo.
- Block-End Evaluation-Integrity Record (`OCMA-P3` Gate 4 v2.0 & v2.2, 2026-12-19):
  - *Unstable evaluation (literalist rubric fragility):* `ADJUDICATION_PROMPT_V2` (`57816d02...`) required unconditional BH-FDR, causing `copilot/gpt-5.3-codex` to reject clean single-endpoint Archetype C (`SMK-02`, `PHASE0_INTERIM_CHECKPOINT.md` §6). Dynamic-yet-slow repair: versioned `ADJUDICATION_PROMPT_V2_2` (`e954e4ad...`, `ocma@dev@9f3d2673`) preserving `v2.0` and untouched locked packets.
  - *Invalid ground truth + operational timeout (`CAL2-01`, corrected 2026-12-20):* On `CAL2-01` (`s20261217-b-03`, `SEED=66041`, `PHASE0_INTERIM_CHECKPOINT.md` §7), both `agy/gemini-helium-high` (`119.6 s`, `37,361` thinking tokens, FP) and `agy/gemini-4-neon-high` (`>240 s` `print_timeout`) stalled while scoring `23/23` perfectly in `<= 53.8 s` on all other packets. **200-seed adjudication disproved the earlier `$P \approx 1.9\times 10^{-4}$` fluke note:** original `v2.0` `_base_archetype_b` had a real `6.57×` circular-shift null inflation (`P(p=1/121)=0.0543` vs `0.0083`, `n_sig_q05>=8` on `7/200=3.5%`, `mean_null_ppc=0.01603`, `honest_null` false `L3=PASS` `3/200`) plus a `1`- vs `2`-segment LFP–spike disconnect. Dynamic-yet-slow repair: versioned `generator_version="v2.2b"` (`30 s` × `2` aligned segments, non-periodic drift, `n_shifts=200`, calibrated `P(p=1/201)=0.0043`, `honest_null` `0/200`) preserving `v2.0` (`CAL2-01`) verbatim, with `420 s` `agy` timeout and `max_invalid=0` unchanged.
- Trigger: a claim that a result does not depend on order, tested by shuffling one real input. Cause: the four committed graphs
  hold no case where order matters, so 200 shuffles of one of them certified `tools/ontology_graph.py` (reviewer m3, 2026-12-21), while
  142 of 10,000 random graphs changed status with order and 2,095 of 20,000 differed from the definition. Evidence:
  `evidence/ocma_review/mathcode_review_2026-12-21.json` (`A32`, `A2`). Repair: test an
  invariant on random inputs against a reference written from the definitions, and show that the reference catches the old code.
  Scope: every tool here that turns a graph, a record, or a table into a verdict.
- Trigger: a reviewer names a repair that "should move" an archived number. Cause: the B6 receipts looked unsorted, so sorting the
  clusters was expected to change archived intervals; run on the receipts, it moved none (`tools/compute_clustered_cis.py`,
  2026-12-21). Evidence: `evidence/ocma_review/mathcode_review_2026-12-21.json` (`A62`). Repair: run the change against the archive before declining it.
  Scope: every repair that touches a committed result.
- Trigger: a repair passes its own test and its benchmark. Cause: both were made for the case that was attacked, so a repair of
  `tools/ontology_graph.py` that made one layout faster made another about 400 times slower, and the next attempt covered only
  some layouts. Evidence: `evidence/ocma_review/mathcode_review_2026-12-21.json` (`introduced_by_repairs`). Repair: compare old and
  new on several input shapes, the ones that were fast before included, and have a non-writer try others. Scope: every repair here.
- Trigger: a proposal put to the owner for a ruling. Cause: it was written from the place where the fault was reported, so the first
  `J24.2` draft changed the glossary and left rule 5 of the prompt saying the opposite, and the first `P-5` draft covered one of the two
  modes of `method/council.js`. Evidence: `f2a860f` against `b559e74` (2026-12-22, found by the reviewer). Repair: before asking, search
  for every file and mode that states or uses the rule, and list each one in the proposal. Scope: every ruling asked of the owner.
