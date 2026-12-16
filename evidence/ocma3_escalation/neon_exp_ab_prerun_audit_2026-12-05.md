# Neon CP9 (r2): GDSS Block 3 (Experiments A & B) pre-run review

**Verdict: ACCEPT.** Both blocking defects from the previous round are fixed and covered by a test. I found no new blocking defects, but there are 9 smaller items below.

## What I checked
All checks were read-only. I made no LLM calls, disabled bytecode and pytest cache writes, and compared `git status` before and after.

- **Tests:** `test_ocma3_v2_harness.py` passes, 11 of 11 (`~/.venvs/jaxfne`, 102 s). That is one test more than the previous round.
- **Instance build** (`build_exp_ab_instances`, `exp_ab_mechanism.py:78-219`, run twice):
  - It gives N_A = 24 and N_B = 24, and both runs produce the same hash (`afa6b32d217d`, my own hashing scheme).
  - There are zero duplicate `(task_id, diff_sha256)` pairs in either experiment.
  - Every task ID starts with K01–K08 or W01–W24. No Q24 v2 or Probe v5 tasks appear.
  - The receipts files contain only K-tasks (v6) and W01–W24 (v3).
  - Experiment A: 19 distinct tasks; 13 `stealth_mutant`, 8 `naive_local_fix`, 3 `authentic_llm_fail`.
  - Experiment B: 16 `reference_patch` and 8 `authentic_llm_pass`.
- **Clopper-Pearson** (`:272-302`): it matches scipy's `beta.ppf` to within 1e-4 for every k at n = 24 and n = 48. There were zero mismatches.
- **Decision theory** (`:311-381`), checked on 2,000 random parameter sets:
  - At every reported p*_cond in (0, 1), ΔU_cond is 0 to within 1e-3, so the break-even prior is correct.
  - `voi_vs_never_escalate ≥ ΔU_cond` holds everywhere, as it should, since the policy "repair iff Y=1" is one of the options the max covers.
  - `p*(Y=1) = (h+λc_rep)/(r+h)` (`:340`) is the correct posterior threshold.
  - The `derived` blind comparator `max(0, du_no_y)` (`:362, :366`) is correct.
  - Plug-in rates now use exact k/n (`:571-574`) instead of values rounded to 4 decimals, which fixes the earlier observation (d).
- **Path B refactor** (`harness_v2.py:190-326`, call site `:527-544`): the logic is unchanged. The reference-patch validation now runs inside the shared function (`:301-306`), before the hidden evaluation; nothing depends on that order.
  - The `CalledProcessError` catch (`:284-289`) sets `post_vis_ok=False`, which makes the code revert to `inter_diff` at `:294-300`.
  - The test now asserts `calls["n"] == 2` (`test_ocma3_v2_harness.py:409`).
- **Frozen-patch evaluator** (`harness_v2.py:605-706`): the pre-check runs before any LLM call (`:622-637`), so a mismatch costs nothing.
- **Frozen files:** `git diff` against HEAD is empty for:
  - `harness.py` and `w8_ocma3.py`
  - all three `EVAL_PROTOCOL.md` files
  - `probe_v6_falsify_receipts.jsonl`
  - `build_b5_seal.py` and `B5_SEAL_MANIFEST.json`

  The only modified tracked files are `harness_v2.py`, `test_ocma3_v2_harness.py` and the two `artifacts/*.md` files.

## Previous blocking defects
- **B1 (exceptions disabled the budget stop): fixed.**
  - `_run_one` now catches the exception, sets `stop_event` and returns an error receipt (`exp_ab_mechanism.py:418-440`).
  - The main loop treats `runner_exception` as an immediate stop (`:459-461`).
  - Tested at `test_ocma3_v2_harness.py:441-480`.
- **B2 (retries and API errors double-counted): fixed.**
  - `analyze_exp_ab` drops `api_error` rows, keeps the last row per `(instance_id, seed)`, and reports `excluded_api_error_rows` and `deduplicated_rows` (`:482-494`).
  - Every n comes from the data (`:507, :534, :634-652`).
  - Tested at `:482-517`.
- The earlier observation about the misleading name is also fixed: it is now `valid_counterexample_single_escaped_defect` (`harness_v2.py:184`) with the honest report label at `exp_ab_mechanism.py:643`.

## Non-blocking observations
1. **`analyze_exp_ab` crashes if one experiment has zero valid rows.** `_rate_ci` returns `rate=None` when n = 0 (`:306`), but `:638, :645, :647-648` and `:654-657, :659-660` format the rate with `:.4f`, which raises `TypeError`. This only matters if the run stops very early. It does not affect `--run`.
2. **The report note at `:662` still hard-codes `16/24`** for the reference-patch count. Take it from `by_patch_source` instead. (The `claude-haiku-5-5` string at `:631` is hard-coded too, but it matches `router.py:23`.)
3. **Some spend goes uncounted.**
   - An exception after paid steps writes `cost_usd=0.0` (`:434-435`).
   - On resume, `total_cost` (`:398`) leaves out earlier `api_error` rows.
   - `router.py` records a timed-out step as costing $0.00.
   - The ceiling is checked only after each trial, so up to 6 trials in flight can overshoot it (about $0.72). The worst case for 96 trials is about $11.5 against the $5.00 ceiling.
4. **A pre-check mismatch now stops the whole run** instead of corrupting data, which is the right trade-off. However, the 30 s pytest timeouts in `harness.py` under 6 workers could cause false stops. If that happens, resume with `--workers 3`.
5. **The decision-theory caveats from the previous round are still missing from the report:**
   - (a) `du_y0` and `du_no_y` (`:361-362`) reuse r_cond and h_cond measured for counterexample-guided repair, so applying them to blind repair is an extrapolation.
   - (b) `p*(Y=1)` can exceed 1 and is not flagged (`:340`).
   - (c) The `u_at_1 ≤ 0` branch fires before `u_at_0 ≥ 0` (`:331-334`). This only matters in the degenerate case where both are 0.
   - (e) "VOI" here is already net of λc_Y.
   - The decision-theory test (`test:418-435`) still does not check the VOI identity. I checked it numerically.
6. **Instances are clustered.** K02 supplies 4 of the 24 Experiment A instances, and only 19 distinct tasks are behind them. The two experiments also use different task mixes: Experiment B is half `hard_coupled` and has no Experiment A authentic patches. TPR and FPR are not drawn from one population, so even the instance-level CIs are optimistic.
7. **Localization metrics are loose.** Module localization (`harness_v2.py:160-178`) is generous: stem matching on names like `core` can count, and harmless differences in authentic diffs are counted as defective files. S1 elimination is a net count (`exp_ab_mechanism.py:525-527`).
8. **CI rounding:** `clopper_pearson` rounds both ends to the nearest value (`:302`) instead of widening outward. The effect is at most 5e-5.
9. **Commit scope:**
   - The `artifacts/open_stack.md` and `artifacts/todo_stack.md` changes are about the OCMA-1 arXiv upload. Keep them out of the Block 3 commit.
   - `neon_exp_ab_prerun_audit_2026-12-05.md` is still empty (0 bytes).
   - `evidence/ocma3_escalation/exp_c_historical_corpus_design_2026-12-05.md` appeared during my review (mtime 15:33:21). Nothing in `cases/` writes it, and my checks write nothing there, so another process created it. Check it before staging.

RESULT: ACCEPT
