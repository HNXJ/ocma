# Sonnet CP10 review: GDSS Block 3

I changed no repository files. Everything I ran was read-only or wrote to temp directories.

All four areas check out. I found no blocking defects.

## 1. Experiments A & B (recomputed from all 96 rows)

The receipts file is `exp_ab_mechanism_receipts.jsonl`.

- **Validity:**
  - There are 96 rows over 48 instances, all `claude-haiku-5-5`.
  - 48 rows are `A_defective` and 48 are `B_correct`.
  - `api_error`, `budget_exhausted` and `timed_out` are all 0.
  - Total cost is $0.74286862, which rounds to $0.7429.
- **Experiment A (all match the report and analysis JSON):**

| Metric | Value |
|---|---|
| Escalated (TPR) | 42/48 |
| `causal_tp` / `incidental_tp` / `fn_missed` | 39 / 3 / 6 |
| Module localization | 43/48 |
| Bogus counterexamples | 3/48 |
| `r_cond` | 41/42 |
| `r_uncond` | 41/48 |
| Reverts | 1 |

- **S1 elimination:** pre-repair S1 escapes are 36 and final S1 escapes are 1, giving 35/36. This matches the report.
- **Experiment B:**
  - Escalated 9/48, with 39 `tn_retained` and 9 `fp_escalated`.
  - All 9 are bogus, since 16 of the 24 instances are `reference_patch`.
  - Final hidden-pass failures are 0, so `h_cond` is 0/9 and `h_uncond` is 0/48. Reverts are 0.
  - Instance-level any-escalated is 6/24.
- **Confidence intervals:** I recomputed all 13 exact Clopper-Pearson intervals with my own bisection. All 13 match the report, for example `(0.7475, 0.9527)`, `(0.8743, 0.9994)`, `(0.8547, 0.9993)` and `(0, 0.3363)`.
- **Costs:**
  - $\bar c_Y$ is 0.005094, which rounds to $0.0051$.
  - $\bar c_{\text{rep}}$ is 0.004977 over 51 escalations, which rounds to $0.0050$.
- **Decision theory:** $p^*_{\text{cond}}$ is 0 / 0.0735 / 0.196 / 0.4412 at λ = 0 / 10 / 25 / 50. The $\Delta U$ columns match.
- **VOI grid:**
  - The analysis JSON holds the full grid, including $p_0$ = 0.10 and 0.20. The report table shows a subset.
  - At λ = 25, VOI vs never-escalate is +0.0030 at $p_0$ = 0.20, which is why the disposition lists [0.2, 0.3, 0.5].
  - The sign change falls just at the break-even prior of 0.196.
- **Disposition:** the report says confirmatory OCMA-3 is `BLOCKED`, pending Experiment C. That is honest.

## 2. `paper/ocma23/` Stage 2 bootstrap

- **Checklist:**
  - `check_checklist.py` prints `CHECKLIST_OK total=100 closed=7`.
  - The category counts are 5, 8, 16, 8, 16, 6, 10, 8, 6, 5, 7, 5, as required.
  - All paths cited by `CLOSED` items exist on disk.
  - The 2 pytest tests pass in `~/.venvs/py315`. System `python3` has no pytest, so run the tests there.
- **`CHECKLIST_100.md:101` (SV-05):** it cites "Opus CP9 r2 ACCEPT". The unsuffixed `neon_exp_ab_prerun_audit_2026-12-05.md` ends `RESULT: ACCEPT` (line 69). `_r1_` ends `RESULT: REJECT` (line 64). The file naming is odd, with the unsuffixed file being the later round, but the claim holds.
- **`CHECKLIST_100.md:100` (SV-04):** its closing check, `exp_ab_mechanism --verify`, works in `~/.venvs/py315` and reports `N_A=24` and `N_B=24` (checked in the B block of the output). It fails under bare system `python3` with `N_A=0` because pytest is missing. This is environmental, so it isn't blocking.
- **Author rule:** `main.md` and `main.tex` use `HN` / `#001`. Affiliations, funding and CRediT are `[MISSING]` (`main.tex` footnote, appendix RA-05).
- **Bootstrap separation:** `BOOTSTRAP_LOG.md` is labelled "must remain strictly separate" from the controlled comparisons. Appendix RA-04 says the same.
- **Prospective items:** RE-08, DI-04, IN-06 and C9 are placeholders with no numbers. F8 is `OPEN (prospective)`.
- **Abstract:** the abstract in `main.md` is 178 words, within the 250 limit.
- **Source numbers:**
  - The OCMA-2 numbers match `b6_confirmatory_report_2026-12-04.md`: 184/216 at 0.8519, 369.14 and 74.78 passes/USD, $E_{\text{ratio}}$ 1.3451 and $p_{\mathrm{NI},S1}$ 0.1230.
  - The 4.94× ratio, 14.81% and 17.13% follow from those. I did not check the claimed 100% local-pytest pass rate.
  - The diagnostics numbers match `b6_gdss_diagnostics_2026-12-04.md`: ROC-AUC 0.5932, spec 0.0104, and TP=7 with FN=56, so 7/63.
  - Blinded Sonnet specificity of 0.7315 also matches.
  - The Probe v6 numbers match: 16/16, A2 at 15/16, overhead 0.4396, U₂₅ 0.7816 vs 0.6939, and $0.8657.
  - OCMA-1 α of 0.815 to 0.880 matches `paper/ocma1/main.tex:260`.
- **Earlier defect fixed:** the earlier CP10 r1 review found RE-06 claiming the closure gate reverted the 9 false escalations. RE-06 now says 0/9 reverted and all 9 repairs still passed. That matches the receipts.

## 3. Experiment C corpus

- **Corpus rows:** `C01`–`C11` are all present.
- **SHAs:** all 22 parent and fix SHAs resolve with `git rev-parse`.
- **Parent check:** `rev-parse <fix>^` equals the listed parent for all 11 rows.
- **Repo locations:** `jarness` and `ocma` are local main checkouts, `jaxfne` and `jnwb` are subject checkouts, and `jomission` is an isolated clone.
- **Splits:**
  - `dev` is `{jarness, ocma}` and `held_out` is `{jaxfne, jnwb, jomission}`.
  - The defect families are disjoint between them. I checked both overlaps programmatically and each was the empty set.

## 4. Stack reconciliation

- **`artifacts/open_stack.md:9` (P-1) and `artifacts/todo_stack.md:9` (T-21):** both target an arXiv preprint awaiting the project owner's manual upload. This matches `README.md:12` ("in preparation: arXiv preprint") and `artifacts/goal_stack.md:7` (G-2).
- **PDF hash:** `sha256sum paper/ocma1/main.pdf` gives `c6b2645c…`, matching P-1.
- **Stale text:** the old OpenReview and 2026-11-23 deadline wording is gone.

## Non-blocking notes

1. P-1 cites `claim_remap` "NEW 84 checked, UNVERIFIED 0 FAILED 0". That caveat was raised in the earlier CP10 r1 review, and I did not try to reproduce it. Either cite the exact invocation or reword P-1.
2. The CP9 audit file naming (unsuffixed = ACCEPT, `_r1_` = REJECT) invites misreading.
3. The `BOOTSTRAP_LOG.md` Block 3 row still says "Sonnet CP10 *pending*" and "SHA *in progress*". Update both after this verdict.

RESULT: ACCEPT
