# OCMA-3 Checkpoint 2A Independent Evidence Review (r1)

- **Target:** `ocma/dev@6ea6d0d7d15106aaf162d704b0b66f67c86cfb93`
- **Model:** `claude-sonnet-5-5`
- **Cost:** `$0.302422`
- **Verdict:** `ACCEPT` (3 non-blocking caveats)

---

I accept P3 and P4 with three caveats. Every number I recomputed from `p3_pilot_receipts.jsonl` matches the reported value, and the negative results are reported. I changed no files and ran only read-only commands, so the check is `jq` on the raw receipts. I did not re-run any task or audit.

**1. Counts and arm results**

| Check | Result |
|---|---|
| `p3_pilot_receipts.jsonl` rows | 192 (`wc -l`), matches `total_receipts` |
| Arms | 48 rows per arm, with each arm covering `Q01`–`Q24` (24 distinct tasks) and seeds {0,1} |
| A2 | 48/48 pass |
| A2_retry | 47/48 pass |
| A2_verify | 48/48 pass |
| E_cond | 48/48 pass |
| Cost totals (USD) | A2 0.16978, A2_retry 0.34197, A2_verify 0.17193, E_cond 0.41046 |

- The costs match `arm_summary.*.total_cost_usd` and report lines 11–14.
- The one failure is `Q20_cp_mc_hash_chain`, seed 0, in A2_retry. Its escaped ID is `Q20-D3` (S3), which gives `planted_escapes=1` and `der_planted=0.0069` (1/144, `arm_summary.A2_retry`).
- `s1_escapes` is 0 in every arm.
- Transitions match: `pre_post_transitions.E_cond` is 48 pass→pass, and `pre_repair_hidden_pass` is true in 48 of 48 E_cond rows.

**2. Escalation trigger gates** (`escalation_trigger_gates`, report lines 48–51)

- 7 of 48 E_cond rows have `escalated=true`, and `pre_repair_triggers.should_escalate` is true in the same 7.
- There are 0 pre-repair failures, so `trigger_sensitivity=0.0` is vacuous: the gate has no positive cases to detect.
- `trigger_specificity=0.8542` is 41/48, which matches.
- `false_escalation_cost_ratio=0.1965` equals 0.08067 / 0.41046. The numerator is the critique, repair and post-audit cost over the 7 escalated rows, and the denominator is total E_cond cost. The ratio recomputes, but the report doesn't state this definition.
- `defect_introduction_rate_all_pass=0.0`, with 0 pass→fail transitions.

**3. Per-factor W8 means** (`w8_per_factor`, report lines 25–44)

All values match.

| Factor | Pre-repair mean (n=48) | Post-repair mean (n=7) |
|---|---:|---:|
| F1 | 0.4833 | 0.6571 |
| F2 | -0.25 | 1.0 |
| F5 | 0.5625 | 0.6571 |
| F6 | -0.1583 | -0.0286 |
| F7 | -0.25 | 0.8857 |
| `w8_mean` | 0.0775 | 0.6343 |

- F3, F4 and F8 are null in every row (0/48 pre-repair, 0/7 post-repair), as reported.
- The report states `mean_fail` as `None` rather than inventing a value.

**4. P2 auditor qualification** (`p2_auditor_q24_qualification.json`)

- The top-level keys are `specificity` and `sensitivity`. The `spec`/`sens` keys are null, but that is a naming difference rather than a discrepancy.
- Specificity is 0.875: `valid_accept=21` of `n_valid=24`.
- Sensitivity is 1.0: `invalid_revise=24` of `n_invalid=24`.
- The untouched-helper subset has 9 of 10 valid accepted (0.9) and 10 of 10 invalid revised (1.0).
- `meets_v2_gate` is true. Audit cost was $0.9148, `budget_stopped` is false, and `arm_leak_hits` and `n_diff_truncated` are both 0.

**5. Sizing table** (`prospective_confirmatory_sizing.sizing_grid_s2`)

- The grid for 72, 96 and 120 tasks with 2 seeds matches report lines 58–60.

**6. Honesty of reporting**

- Nothing was dropped. All 24 tasks are in every arm.
- The saturation result is stated openly: `meets_non_saturation_target_le_0_70=false` and report line 5 (`A2` pass rate 1.0000, target ≤ 0.70 `False`).
- The report headline carries the `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL` verdict (line 3), which matches `seal_readiness_verdict`.
- The failed sensitivity gate is shown as `False` (line 48).
- `exploratory_calibration_counterfactuals` is kept in the JSON.

**Caveats (not blocking)**

1. The report does not name the A2_retry Q20 seed-0 failure. It appears only as 47/48 and in the JSON.
2. Sensitivity 0.0 and all-zero power/Type-I values (lines 58–60) are artifacts of A2 saturation, so there is nothing to detect. The report does not label them as vacuous, and they should not be read as evidence about the arms.
3. The false-escalation cost definition (incremental escalation cost over total E_cond cost) is not stated in the report.

VERDICT: ACCEPT