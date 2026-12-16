# Neon CP9: GDSS Block 3 (Experiments A & B) pre-run review

**Verdict: REJECT.** Two defects need fixing before `--run`. Both are small fixes. The instance build, the confidence intervals, the decision-theory algebra and the Path B refactor are all correct.

## What I checked
- **Unit tests:** `cases/ocma3_escalation/test_ocma3_v2_harness.py` passes, 10 of 10 in 49.5 s, using `~/.venvs/jaxfne` (Python 3.14.4). The system `python3` has no pytest.
- **Instance build** (`build_exp_ab_instances`, no LLM calls; I ran it twice):
  - It gives N_A = 24 and N_B = 24, and the result is identical on both runs (hash `bea7e51e5713`).
  - There are no duplicate `(task_id, diff_sha256)` pairs within either experiment.
  - Every task ID is in K01–K08 or W01–W24, and the two banks share no IDs. The receipts files contain only K-tasks (v6) and W-tasks (v3). No Q24 v2 or Probe v5 tasks appear.
  - Experiment A covers 19 distinct tasks: 9 from Probe v6 and 15 from Q24 v3. By source: 8 `naive_local_fix`, 13 `stealth_mutant`, 3 `authentic_llm_fail`.
  - Experiment B is 16 `reference_patch` and 8 `authentic_llm_pass`.
- **Clopper-Pearson** (`exp_ab_mechanism.py:272-302`): it matches scipy's `beta.ppf` to within 1e-4 for every k at n = 7, 16, 24 and 48. There were zero mismatches.
- **Frozen files:** the only modified tracked files are `harness_v2.py`, `test_ocma3_v2_harness.py`, `artifacts/open_stack.md` and `artifacts/todo_stack.md`. `harness.py`, `w8_ocma3.py`, all three `EVAL_PROTOCOL.md` files, `probe_v6_falsify_receipts.jsonl` and `cases/ocma2_routing/build_b5_seal.py` are unchanged.
- **Read-only:** `git status` was the same before and after my checks.

## Blocking defects

**B1. One exception in a trial switches off the budget ceiling and loses receipts.** (`exp_ab_mechanism.py:405-441`)
- The runner submits all 96 jobs at once. If `fut.result()` (`:423`) raises, the loop exits without setting `stop_event`.
- `ThreadPoolExecutor.__exit__` then waits for every queued job. Those jobs keep making paid LLM calls, with no ceiling check and no receipt written.
- This is a likely trigger: `evaluate_e_cond_v2_on_frozen_patch` raises `AssertionError` when a frozen patch fails its pre-check (`harness_v2.py:632`). `_local_pytest` and `_run_visible_checks` have 30 s timeouts and return `False` on timeout (`harness.py:70-105`). With 6 workers running at once, a load-induced timeout on a heavy K or W task is enough to raise.
- `_capture_git_diff` uses `check=True`, so it can raise `CalledProcessError` in the same way.
- This is a regression: the Probe v6 runner sets a stop flag on exception (`probe_v6_falsify.py:1800-1804`).
- **Fix:** catch exceptions in `_run_one`, write an error receipt (`precheck_mismatch` or `exception`), and set `stop_event`. Re-running the pre-check under load and logging a mismatch instead of raising would also help.

**B2. The analysis double-counts retried and API-error trials, and assumes full n.** (`exp_ab_mechanism.py:388-397, 432, 453-458`)
- The run loop appends `api_error` rows to the receipts file, and a resume re-runs those keys and appends again.
- `analyze_exp_ab` reads every row with no deduplication. API-error rows count as misses (`escalated=False`), and retried keys are counted twice, so `n_a` can go above 48.
- The report text hard-codes "48 instances x 2 seeds" and `n=48` (`:586, :589, :591`), even when the budget or API-error stop ends the run early.
- This needs fixing before any data exists so the analysis is fixed in advance.
- **Fix:** keep the last row per `(instance_id, seed)` that has no API error, report how many rows were excluded, and take n from the data.

## Non-blocking observations
1. **Path B refactor** (`harness_v2.py:190-322`, call site `:527`): the logic is unchanged. Moving the reference-patch validation (`:301-306`) inside the shared function is safe, because Path B only runs for `E_cond_v2` and nothing depends on the order. The new `CalledProcessError` catch (`:286`) correctly reverts: the falsifier probe on the malformed diff returns `INVALID_TEST`, so `post_falsifier_ok` is false and the patch is reverted.
2. **`causal_single_defect_exact` is misnamed** (`harness_v2.py:184`). It only means "valid counterexample and one escaped defect"; it does not show the falsifier hit that defect. The report label "Single-Defect Exact Localization" (`exp_ab_mechanism.py:598`) claims more than that. Rename it, or add a check against a patch that fixes only that defect.
3. **Module localization is generous** (`harness_v2.py:160-178`).
   - `defective_files` lists every `src/` file that differs from the reference, so harmless refactors in authentic diffs count as defective.
   - The file-name match over test code plus output can match common names like `core` or `utils`.
4. **Decision-theory formulas** (`exp_ab_mechanism.py:311-381`).
   - These are algebraically correct: ΔU_cond, the break-even prior p*_cond, the threshold `p*(Y=1)=(h+λc_rep)/(r+h)`, the posteriors, and net VOI against both comparators. I checked the identity `du_cond = P(Y=1)·du_y1 − λc_y`.
   - Caveats to add to the report:
     - (a) `du_y0` and the blind comparator `du_no_y` (`:361-362`) reuse r_cond and h_cond measured for counterexample-guided repair. Applying them to blind repair is an extrapolation and likely overstates the blind policy.
     - (b) `p*(Y=1)` can exceed 1 and is not flagged as unattainable (`:340`).
     - (c) When `u_at_1 == 0` the result is "UNATTAINABLE" rather than p* = 1 (`:331`).
     - (d) The rates are rounded to 4 decimals before being plugged in (`:306`, `:529-532`).
     - (e) "VOI" here already subtracts λc_y, so it is net VOI.
5. **The two experiments use different task mixes.** Experiment A has no `simple_control` tasks and only 3 authentic patches. Experiment B is half `hard_coupled` and has 8 authentic patches. TPR and FPR are combined as if they came from one population. Also, K02 supplies 4 of the 24 Experiment A instances, 3 of them authentic with the same escaped defect `K02-D3`. So the instance-level CIs (n = 24) still assume more independence than 19 distinct tasks give.
6. **Reference-patch instances in Experiment B** (16 of 24): a counterexample on these can never pass validation, because the patch is the reference. Every escalation on them is therefore classed as bogus. That is correct, but worth stating in the report.
7. **CI rounding:** `clopper_pearson` rounds both ends to the nearest value (`:302`) instead of widening outward. The effect is at most 5e-5.
8. **S1 elimination** (`:483-485`) is a net count, so newly introduced S1 defects cancel out eliminated ones. The defects are also clustered by instance, so the binomial CI is approximate.
9. **Budget accounting:**
   - The ceiling is checked only after a trial finishes, so the 6 trials in flight can overshoot it by up to about $0.72.
   - `_run_step` records a timed-out step as costing $0.00 (`router.py`, the `TimeoutExpired` branch), so spend is undercounted.
   - 96 trials × at most $0.12 is about $11.5 in the worst case, against the $5.00 ceiling.
10. **Seeds:** `seed` does nothing in Path B. The two "seeds" are just repeat samples, which the report's footnote already says.
11. **Test gaps:**
    - The malformed-diff test (`test_ocma3_v2_harness.py:394-413`) never asserts `calls["n"] == 2`.
    - The decision-theory test (`:416+`) does not check the VOI identity, `p*(Y=1)` values, the `u_at_0 >= 0` branch, or CIs at n = 24 or 48.
12. **Scope:** the `artifacts/open_stack.md` and `artifacts/todo_stack.md` changes are about the OCMA-1 arXiv upload, not Block 3. Keep them out of the Block 3 commit. `evidence/ocma3_escalation/neon_exp_ab_prerun_audit_2026-12-05.md` is empty (0 bytes).

To get to ACCEPT: fix B1 (exception handling that sets `stop_event` and writes an error receipt) and B2 (deduplicate, exclude API errors, take n from the data), add a test for each, and re-request CP9.

RESULT: REJECT
