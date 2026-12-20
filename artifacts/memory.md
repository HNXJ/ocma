# memory

Verified lessons the code and git do not show. This project only.

- Trigger: stack check chained as `<stack_checker> . | head -1 && git commit ... && git push`. Cause: the pipe
  returns head's exit code, so REVISE (rc 1, 3 majors from T-37 placed above problem fixes) was pushed as `896bfeb`
  on 2026-11-23. Evidence: commit `896bfeb` (2026-11-23). Repair: run the checker alone, capture `rc=$?`, push only on rc 0 (fixed in the next commit).
  Scope: every gate run before a commit in this repo.
- Block-End Evaluation-Integrity Record (`OCMA-P3` Gate 4 v2.0 & v2.2, 2026-12-19):
  - *Unstable evaluation (literalist rubric fragility):* `ADJUDICATION_PROMPT_V2` (`57816d02...`) required unconditional BH-FDR, causing `copilot/gpt-5.3-codex` to reject clean single-endpoint Archetype C (`SMK-02`, `PHASE0_INTERIM_CHECKPOINT.md` §6). Dynamic-yet-slow repair: versioned `ADJUDICATION_PROMPT_V2_2` (`e954e4ad...`, `ocma@dev@9f3d2673`) preserving `v2.0` and untouched locked packets.
  - *Unstable evaluation (shared-family tail-seed thinking spike):* On `CAL2-01` (`seed=20261217`, `PHASE0_INTERIM_CHECKPOINT.md` §7), both `agy/gemini-helium-high` (`119.6 s`, `37,361` thinking tokens, FP) and `agy/gemini-4-neon-high` (`>240 s` `print_timeout`) stalled on an extreme Monte Carlo tail fluke (`n_sig_q05=8` with `N_LOCKED_UNITS=5`, $P \approx 1.9\times 10^{-4}$) while scoring `23/23` perfectly in `<= 53.8 s` on all other packets. Scope: calibrate future `agy` adjudication timeouts (`>= 420 s`) and monitor shared-family thinking spikes across blocks without weakening `max_invalid=0`.
