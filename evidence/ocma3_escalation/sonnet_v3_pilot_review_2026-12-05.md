**Scope and method.** I had read and grep tools only, with no shell. I checked counts against the receipts by regex and checked the reported arithmetic by hand. I did not re-sum the per-trial `cost_ledger` entries, so every USD figure is only verified for internal consistency. I did not read the Q24 v3 bank or grammar files.

## 1. Accounting check

| Item | Receipts / recomputation | Reported | Match |
|---|---|---|---|
| Receipts, `E_cond` rows | 192, 48 | 192, 48 | yes |
| `escalated: true` | 5 lines (46, 52, 63, 125, 142) | 5 falsely escalated | yes |
| `critic_dismissed: true` | 1 (W21 seed 1, `repair_rounds=0`) | 1, on_pass=1 | yes |
| `reverted_regression: true` | 0 | 0 | yes |
| Repaired trials (`repair_rounds=1`) | 4 | post-repair W8 n=4 | yes |
| `api_error`, `timed_out`, `budget_exhausted` | 0 | none stated | yes |
| `pre_repair_hidden_pass: false` | 0 | `n_pre_repair_fail=0` | yes |
| `final_hidden_pass: false` | 1 (A2_verify, W15 seed 0) | 47/48 and W15 D1–D3 | yes |
| Non-haiku receipts | not checked, because the grep tool rejected the `-P` option | uniform haiku-5-5 | unverified |
| Specificity | 43/48 = 0.8958 | 0.8958 | yes |
| Simple / hard specificity | 11/12 = 0.9167, 32/36 = 0.8889 | same | yes |
| False-escalation cost ratio | 0.049937 / 0.458504 = 0.1089 | 0.1089 | yes |
| `E_cond` mean cost | 0.458504 / 48 = 0.009552 | 0.009552 | yes |
| Passes per USD | 48 / 0.458504 = 104.69 | 104.69 | yes |
| U(λ=10) | 0.9045 | 0.9045 | yes |
| ΔU vs A2_retry, vs A2_verify | −0.0052, −0.0268 | same | yes |
| Defect-introduction rate | 0/48 (0/5 conditional) | same | yes |

I found no accounting inconsistencies.

Two reporting caveats:
- **Degenerate confidence interval.** The A2 CI `[1.0, 1.0]` comes from a task-cluster bootstrap with zero variance. It reads as certainty. With 48 trials, an exact one-sided 95% lower bound would be about 0.94.
- **The 0/5 defect-introduction figure is padded.** One of the five escalated passes was critic-dismissed, so only 4 patches were actually repaired. The real defect-introduction evidence is 0/4. That is too small to support the `<= 0.03` gate with any confidence.

## 2. `E_cond` hardening

**What the evidence shows.** The `VERDICT: NO_DEFECT` dismissal fired once, on a passing trial. It was correct, since the trial was already a hidden pass and no repair was run. The regression guard never fired (`reverted_regression=0`). In the 4 trials that were repaired, none regressed.

**Compared with Q24 v2.** v2 had specificity 0.7857 (33/42), a cost ratio of 0.2286, and defect introduction of 2/42. In v3 these are 0.8958, 0.1089 and 0/48. The direction is right, but this is not a controlled before/after test:
- The bank changed (v2 to v3).
- The `E_cond` arm gets a fresh pass-1 sample.
- v2 had 6 pre-repair failures, which gave the regression mechanism something to act on. v3 has none.

So I cannot say the hardening eliminated the v2 defects. I can say they did not recur in this sample. The false-escalation rate is still 5/48, about 10%, and the cost ratio only passes because the saturated baseline makes the denominator large.

**Untested because `n_pre_repair_fail = 0`:**
- Trigger sensitivity. Escalation on a real defect is entirely unmeasured, and the sensitivity gate is correctly marked `False` or unestimable.
- Rescue ability. The repair path has never fixed a real failure, with 0 rescues and 0 failures to rescue.
- The regression-revert guard. It was never exercised.
- Whether `NO_DEFECT` dismissal is ever wrongly applied to a trial with a real defect. `critic_dismissed_on_fail` is 0/0.
- The guard's coverage of hidden defects. It checks only local pytest plus visible checks, so a regression visible only to hidden acceptance would pass through it.

**Net utility.** `E_cond` costs about 2.1× A2 (0.4585 vs 0.2201) for zero gain. A2_retry is equally saturated, so ΔU is negative against both baselines.

## 3. Saturation and verdict

**What the receipts show:**
- A2 passed 48/48, and 0 of 144 planted defects escaped.
- Every stratum and tier is at 1.0, including all three hard strata and the `deep_stateful` tier.
- Across all four arms, 191 of 192 trials passed. The only failure was A2_verify on W15 seed 0, which let all three planted defects through. That single failure shows the bank is not impossible.
- The failure was not caught by visible checks, so `A2_verify` did not escalate on it. It also does not count against `E_cond`'s `n_pre_repair_fail`, because each arm samples its own pass 1.
- W8 factors F3, F4 and F8 are null (0/48). The remaining factors show no variation between pass and fail, because there are no fails, so AUC is undefined.

**Why it saturated.** I could not verify the cause. The plausible explanations from the evidence are:
- The v3 task prompts and docs state the contracts explicitly enough that haiku-5-5 meets all planted defects.
- Hard tiers were labelled but not made hard.

Confirming either needs a look at `bank_q24_v3.py` and the forensics notes, which I did not do.

**Verdict.** `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL` is correct. The gate logic at `analyze_p4.py:415-448` forces it in three ways:
- `assay_informative` is false because A2 is above 0.70 and the baselines are saturated.
- `auditor_v2` stays `PENDING_ASSAY_SENSITIVITY` because no qualification file exists and sensitivity is not measurable.
- `empirical_pilot_sizing_status = UNESTIMABLE_SATURATED_BASELINE` is also forced, and the empirical sizing grid is `None`.

The design-point grid in the report is labelled as design points, not empirical estimates, so it is not misleading.

The report does not overclaim. It marks sensitivity as unestimable, keeps the auditor pending, and withholds seal readiness.

RESULT: ACCEPT
