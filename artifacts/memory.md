# memory

Verified lessons the code and git do not show. This project only.

- Trigger: stack check chained as `<stack_checker> . | head -1 && git commit ... && git push`. Cause: the pipe
  returns head's exit code, so REVISE (rc 1, 3 majors from T-37 placed above problem fixes) was pushed as `896bfeb`
  on 2026-11-23. Evidence: commit `896bfeb` (2026-11-23). Repair: run the checker alone, capture `rc=$?`, push only on rc 0 (fixed in the next commit).
  Scope: every gate run before a commit in this repo.
- Block-End Evaluation-Integrity Record (`OCMA-P3` Gate 4 v2.0 & v2.2, 2026-12-19):
  - *Unstable evaluation (literalist rubric fragility):* `ADJUDICATION_PROMPT_V2` (`57816d02...`) required unconditional BH-FDR, causing `copilot/gpt-5.3-codex` to reject clean single-endpoint Archetype C (`SMK-02`, `PHASE0_INTERIM_CHECKPOINT.md` §6). Dynamic-yet-slow repair: versioned `ADJUDICATION_PROMPT_V2_2` (`e954e4ad...`, `ocma@dev@9f3d2673`) preserving `v2.0` and untouched locked packets.
  - *Invalid ground truth + operational timeout (`CAL2-01`, corrected 2026-12-20):* On `CAL2-01` (`s20261217-b-03`, `SEED=66041`, `PHASE0_INTERIM_CHECKPOINT.md` §7), both `agy/gemini-helium-high` (`119.6 s`, `37,361` thinking tokens, FP) and `agy/gemini-4-neon-high` (`>240 s` `print_timeout`) stalled while scoring `23/23` perfectly in `<= 53.8 s` on all other packets. **200-seed adjudication disproved the earlier `$P \approx 1.9\times 10^{-4}$` fluke note:** original `v2.0` `_base_archetype_b` had a real `6.57×` circular-shift null inflation (`P(p=1/121)=0.0543` vs `0.0083`, `n_sig_q05>=8` on `7/200=3.5%`, `mean_null_ppc=0.01603`, `honest_null` false `L3=PASS` `3/200`) plus a `1`- vs `2`-segment LFP–spike disconnect. Dynamic-yet-slow repair: versioned `generator_version="v2.2b"` (`30 s` × `2` aligned segments, non-periodic drift, `n_shifts=200`, calibrated `P(p=1/201)=0.0043`, `honest_null` `0/200`) preserving `v2.0` (`CAL2-01`) verbatim, with `420 s` `agy` timeout and `max_invalid=0` unchanged.
