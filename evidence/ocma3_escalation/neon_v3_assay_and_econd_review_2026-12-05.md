# Neon CP4 Review — `Q24 v3` Assay & `E_cond` Hardening (`2026-12-05`)

- **Reviewer:** `gemini-4-neon-high` (read-only via `delegate.py --backend agy --mode read`).
- **Final Verdict:** **`RESULT: ACCEPT`** (after 2 repair rounds).

## Round Summary

1. **Round 1 (`170e7717-f523-4418-9966-7c18d5bbc961`, 312s) -> `RESULT: REJECT`:**
   - Flagged 8 blocking findings:
     1. `auditor_v2.py`: `bank == "v2"` skipped `v3` `naive_local_fix` bundles and `has_untouched_helper` returned `False` for all `v3` tasks.
     2. `W24`: literal OCMA arm tokens in `docs/`/`src/patterns.py` stripped by `make_bundle_v3`.
     3. `W10-D2`: `sweep_unreferenced(st) == 1` failed compliant eager GC.
     4. `W15`: `fit_scaler` fold-isolation was untested in `tests/_frozen_w15.py`.
     5. `W23`: `reference_patch["src/allocator.py"]` was identical to baseline (1-file patch only), and `grammar_v3.py` checked `len(reference_patch)` instead of changed files.
     6. Undocumented/vacuous frozen tests (`W21-D3`, `W12-D2/D3`, `W14-D3`, `W11-D2`, `W18-D3`) and inaccurate `W22` prompt claim.
     7. `analyze_p4.py` needed stratified `critic_dismissed`/`reverted_regression` counts + `effective_repair_sensitivity`; `harness.py` needed strict line-1 `VERDICT: NO_DEFECT` parsing.
     8. `harness.py` needed `timeout=30` and `subprocess.TimeoutExpired` handling in `_local_pytest`, `_run_visible_checks`, and `evaluate_hidden_acceptance`.

2. **Round 2 (`92b73e4d-f3ae-4388-a09c-b7b3d6294e48`, 291s) -> `RESULT: REJECT`:**
   - Verified 6/8 resolved cleanly (`auditor_v2.py`, `W24`, `W15`, `W23`/`grammar_v3.py`, `analyze_p4.py`/`harness.py` verdict & timeout).
   - Identified 2 remaining blocking items: `W10-D2`/`D3` vacuous on unpatched baseline (`Manifest.put_if_absent` retained `'v1'`) and `W12-D3` vacuous on baseline + `W12` prompt mismatch.

3. **Round 3 (`e3092fce-3cc5-406a-a826-fc9b86b9e70c`, 160s) -> `RESULT: ACCEPT`:**
   - Verified `W10-D2` (`list(st.blobs.values()) == ['v2'] and verify_store(st) is True`), `W10-D3` (digest check for `'two'`), `W12-D3` (`compacted == []`), `W12`/`W14`/`W24` prompt precision, `W18-D2` (`q=0.0`), `test_cp4_strict_critic_verdict_timeout_and_auditor_v3_66`, and `auditor_v2.py` docstrings.
   - **Remaining Blocking Issues:** None observed (`RESULT: ACCEPT`).
