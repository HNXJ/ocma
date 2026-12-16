# Sonnet Independent Closure & GDSS Review (2026-12-04)

- **Reviewed SHA:** `5911597ded699caddc2ced93e951fe1f99adb6f7`
- **Model:** `claude-sonnet-5-5` (read-only, `$0.798975`)

I found no blocking defects and recomputed the numbers I could check from raw receipts. I did not run a full verification of every item.

**Checked and confirmed**
- **Frozen files:** `git diff 878a845 HEAD` on the 7 `frozen_files` listed in `B5_SEAL_MANIFEST.json`, plus the manifest itself, is empty.
- **`b6_confirmatory/`:** it was first added at `bea1111`, so it is not in `878a845`. Against `878a845` it shows 7 new files. Against `bea1111`, the diff for it and for `b6_blinded_audit.py` is empty, so it is untouched since creation.
- **Trial counts:** `receipts.jsonl` has 1080 rows, 216 per arm. Recomputed `l1_l2_pass` counts match the report: A2 184, D0 184, R_ast 184, R_comp 179, D2* 182.
- **McNemar tables:** the cell counts match `diagnostics.json` `paired_vs_A2`. I recomputed the exact two-sided p for two arms by hand:
  - R_comp (3 vs 8): 0.2266
  - D2* (6 vs 8): 0.7905
- **R_comp escalations:** `zero_rcomp_escalation_diagnosis` shows 84 guarded trials, `local_pytest_ok` 84/84, `changed_src_gt_2_count` 0, `escalations_used_total` 0, and 3 S2/S3 bypassed failures.
- **W8 counts:** the report's confusion counts are internally consistent (`TN=1`, `FP=95` gives 1/96 failures caught; `TP=7`, `FN=56` gives 7/63).
- **v2 auditor:** `b6_blinded_audit_v2.py` builds the prompt from `baseline_files` plus `git_diff`. It asserts `ARM_LEAK_RE` on the prompt, the diff, and every baseline path and body (`b6_blinded_audit_v2.py:81-88`).
- **v2 qualification:** `repaired_auditor_u24_qualification.json` has `n_valid`=24, `n_invalid`=24, `valid_accept`=23, `invalid_revise`=24, `arm_leak_hits`=0, `meets_v2_gate`=true. The 24 U-task ids share none of the 108 B6 task ids.
- **OCMA-3 proposal:**
  - Status: both `README.md` and `EVAL_PROTOCOL.md` mark it `PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE`.
  - Comparator: `A2_retry_k` is named as the matched-budget comparator.
  - Gates: `EVAL_PROTOCOL.md` section 2 lists four mandatory pre-seal gates, and section 3 states zero empirical claims.
  - Index: `formations/README.md` indexes it with the same status.
- **Promotion packet:** it preserves `FALSIFIED_QUALITY`, the failed original specificity (0.7315, 79/108, `sentinel_gate_passed: false`), and the A2 assay-sensitivity warning. It states `READY_FOR_OWNER_EXACT_SHA_GO` with no `main` push, and no claims are inflated.

**Not independently re-run:** the W8 ROC-AUC (0.5932), the Spearman table, the cost ledger, and the `E_ratio` and non-inferiority numbers in the packet. I did not recompute them, and I did not run the gates or `pytest`.

**Non-blocking findings**
1. **Pre-seal gate wording:** the v2 gate (`b6_blinded_audit_v2.py:261`) tests the point estimate (`spec >= 0.85`). The 95% CI lower bound is 0.7888, below 0.85, from 23/24. The packet reports the CI, so nothing is hidden, but "qualified" is weakly supported. The single false REVISE (U24, floating-point symmetry) also suggests a strict-spec failure mode.
2. **Post-hoc repair:** the v2 auditor was repaired after seeing the original sentinel failures. That is fine as a post-hoc diagnostic, but it must not count as B6 confirmatory evidence. The packet says so.
3. **Packet is stale:** the packet still says "Pending Step 5 Sonnet & Neon reviews" and "Candidate SHA: Pending Step 6". It needs the final SHA (5911597 or a successor) and the review results recorded before an exact-SHA `main` go.
4. **Hedge in `README.md`:** "four empirical constraints" (the first item states "dominating") reads as stronger than a 216-pair, single-seed-set result. `A2` is not significantly better than `D2*` (the paired McNemar tests above do not show a difference). Consider "no evidence of benefit" rather than "dominating".

VERDICT: ACCEPT
