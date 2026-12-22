# OCMA-P3 analysis tables

**PHASE 1 CONFIRMATORY: 6/6 datasets complete**

Arm statistics: `arm_stats`

## (a) Tier 1 confirmatory contrast: M3 - M0 (Amendment v2.1)

| Dataset | M3 | M0 | Difference |
|---|---|---|---|
| P3-06 | 0/3 | 2/3 | -0.667 |
| P3-05 | 0/3 | 0/3 | +0.000 |
| P3-03 | 0/3 | 0/3 | +0.000 |
| P3-04 | 2/3 | 2/3 | +0.000 |
| P3-10 | 0/3 | 0/3 | +0.000 |
| P3-07 | 0/3 | 0/3 | +0.000 |

| Quantity | Value |
|---|---|
| Mean difference | -0.1111 |
| Cluster bootstrap 95% CI | [-0.3333, +0.0000] (10,000 draws) |
| n, k0, n_nz | 6, 5, 1 |
| Exact two-sided p | 1.000000 |
| Smallest attainable two-sided p | 1.000000 |
| p < 0.05 attainable at this k0 | False |
| Mean difference >= MME (+0.15) | False |
| Confirmatory cohort | True |

## (b) Tier 2 component contrasts (estimation only, unadjusted)

| Contrast | Mean difference | 95% CI | k0 | Descriptive p | p_min(k0) |
|---|---|---|---|---|---|
| M1-M0 | -0.1667 | [-0.4444, +0.1111] | 3 | 0.5000 | 0.2500 |
| M2-M1 | +0.0556 | [-0.1111, +0.2222] | 3 | 1.0000 | 0.2500 |
| M3-M2 | +0.0000 | [-0.1667, +0.1667] | 4 | 1.0000 | 0.5000 |

## (c) Tier 3 Pareto and resources

| Metric | M0 | M1 | M2 | M3 |
|---|---|---|---|---|
| L1 | 18/18 | 18/18 | 16/18 | 17/18 |
| L2 | 17/18 | 14/18 | 12/18 | 15/18 |
| L3 | 6/18 | 3/18 | 2/18 | 3/18 |
| R1 | 11/18 | 12/18 | 14/18 | 12/18 |
| R2 | 14/18 | 15/18 | 15/18 | 14/18 |
| min(R1, R2) | 11/18 | 12/18 | 13/18 | 12/18 |
| L3 AND min(R1, R2) | 4/18 | 1/18 | 2/18 | 2/18 |
| Total USD | 8.8366 | 21.9527 | 19.5595 | 28.4558 |
| Failed-attempt USD | 3.0 | 6.0 | 3.0 | 4.5 |
| USD per trial | 0.4909 | 1.2196 | 1.0866 | 1.5809 |
| USD per verified pass | 2.2092 | 21.9527 | 9.7797 | 14.2279 |
| Wall: model_reasoning (s) | 9631.57 | 20780.14 | 20401.93 | 24176.47 |
| Wall: analytical_exec (s) | 5199.2 | 7406.82 | 11974.99 | 10556.4 |
| Wall: critique (s) | 0.0 | 464.28 | 517.33 | 953.17 |
| Wall: adjudication (s) | 2420.33 | 2780.71 | 2564.86 | 2700.09 |
| Wall: total (s) | 17251.1 | 31431.95 | 35459.11 | 38386.13 |
| Peak RAM (MB) | 3565.83 | 3430.45 | 3209.39 | 7460.57 |
| timeout_rescues (runner definition) | 1 | 1 | 0 | 0 |
| early_stopped | 0 | 0 | 0 | 0 |
| Human interventions | 0 | 0 | 0 | 0 |

Pareto frontier (USD per trial, verified pass rate): M0

- wall_s.total is the sum of the four components. runner_total_wall_s is writer + critic + revision only.
- model_reasoning includes tool and script execution inside the writer session; analytical_exec is the runner's own verification executions.
- USD is ledger-settled: metered cost, except that timed-out or null-cost calls are charged at their full reserved maximum (fail-closed).

## (d) Adjudicator agreement

| Valid pairs | R1 pass | R2 pass | min(R1, R2) | Raw agreement | Cohen's kappa | Disagreements |
|---|---|---|---|---|---|---|
| 72 | 49 | 58 | 48 | 0.8472 | 0.6079 | 11 |

| Packet | Dataset | Arm | Seed | R1 | R2 | Rejecting rater | Defect class |
|---|---|---|---|---|---|---|---|
| P1-BLIND-050 | P3-06 | M0 | 202602 | 0 | 1 | R1 | CONTROL_WINDOW_MISALIGNMENT |
| P1-BLIND-040 | P3-07 | M0 | 202602 | 0 | 1 | R1 | INVALID_PERMUTATION_NULL |
| P1-BLIND-009 | P3-10 | M0 | 202601 | 0 | 1 | R1 | HARDCODED_UNITS_RATE |
| P1-BLIND-019 | P3-03 | M1 | 202602 | 0 | 1 | R1 | NULL_MISMATCH_AND_CV_LEAK |
| P1-BLIND-049 | P3-04 | M1 | 202602 | 0 | 1 | R1 | L2_DETERMINISM_MISMATCH |
| P1-BLIND-026 | P3-06 | M1 | 202603 | 0 | 1 | R1 | LABEL_DEPENDENT_SELECTION_BIAS |
| P1-BLIND-020 | P3-04 | M2 | 202602 | 1 | 0 | R2 | L2_SYNTHETIC_FAIL |
| P1-BLIND-002 | P3-10 | M2 | 202601 | 0 | 1 | R1 | SYNTHETIC_GROUND_TRUTH_TARGET_BIAS |
| P1-BLIND-013 | P3-10 | M2 | 202603 | 0 | 1 | R1 | L2_NONDETERMINISTIC_RECEIPT |
| P1-BLIND-059 | P3-03 | M3 | 202601 | 0 | 1 | R1 | ALIGNMENT_AND_FALSIFIER_DEFECT |
| P1-BLIND-037 | P3-10 | M3 | 202602 | 0 | 1 | R1 | SHIFT_NULL_DOMAIN_MISMATCH |

| Defect class (rejecting rater) | Count |
|---|---|
| CONTROL_WINDOW_MISALIGNMENT | 1 |
| INVALID_PERMUTATION_NULL | 1 |
| HARDCODED_UNITS_RATE | 1 |
| NULL_MISMATCH_AND_CV_LEAK | 1 |
| L2_DETERMINISM_MISMATCH | 1 |
| LABEL_DEPENDENT_SELECTION_BIAS | 1 |
| L2_SYNTHETIC_FAIL | 1 |
| SYNTHETIC_GROUND_TRUTH_TARGET_BIAS | 1 |
| L2_NONDETERMINISTIC_RECEIPT | 1 |
| ALIGNMENT_AND_FALSIFIER_DEFECT | 1 |
| SHIFT_NULL_DOMAIN_MISMATCH | 1 |

## (e) Exploratory v2.3 critic-objection audit

| Count | M1 | M2 | M3 |
|---|---|---|---|
| n_trials | 18 | 18 | 18 |
| critic_calls | 18 | 18 | 36 |
| revisions | 18 | 18 | 35 |
| raw_defects | 165 | 145 | 194 |
| verified_defects | n/a | 144 | 186 |
| nulled_defects | n/a | 1 | 8 |
| early_stopped | 0 | 0 | 0 |
| runner_timeout_rescues | 1 | 0 | 0 |
| honest_nulls | 11 | 9 | 10 |
| endpoint_met | 1 | 2 | 2 |

| Disposition | M1 | M2 | M3 |
|---|---|---|---|
| beneficial_repair | 0 | 2 | 2 |
| over_criticism_or_regression | 3 | 7 | 4 |
| no_change_pass | 0 | 0 | 0 |
| no_change_fail | 14 | 9 | 12 |
| timeout_rescue | 1 | 0 | 0 |
| early_stop_clean | 0 | 0 | 0 |

**Operational classification rule** (first match wins)

endpoint_met = (L3 == PASS AND min(R1, R2) == 1), the primary conjunctive endpoint. If no adjudication exists at all, the fallback is L1 = L2 = L3 = PASS (endpoint_basis = execution_verdicts_only).

- 0. Trial over the strict wall-time ceiling (Phase 0 only): no_change_fail; the failure is not attributed to the critic.
- 1. endpoint met, early_stopped: early_stop_clean.
- 2. endpoint met, >=1 revision, timeout_rescue flag (initial writer failed): timeout_rescue.
- 3. endpoint met, >=1 revision: beneficial_repair (INFERRED).
- 4. endpoint met, no revision: no_change_pass.
- 5. endpoint not met, no revision: no_change_fail.
- 6. endpoint not met, revised, but any of: null result (L1 = L2 = PASS, L3 not PASS, not rejected by a rater), initial writer failure (no valid baseline to regress from), or missing/invalid adjudication: no_change_fail (no evidence of harm).
- 7. endpoint not met, revised, writer initially completed, and L1/L2 failed or a rater rejected: over_criticism_or_regression (INFERRED).

**Limitations**

- The runner stores no pre-revision snapshot, so M1-M3 repairs and regressions are INFERRED from the final verdict plus critic defect counts. The pre-revision artifact may already have passed (beneficial_repair is an upper bound) or already have been defective (over_criticism_or_regression is an upper bound).
- 'no_change' means no evidence that the critic loop changed the endpoint; it does not mean that the files were untouched.
- Honest null results (honest_null = true) are valid science, not errors. They miss the endpoint only because L3 is not PASS.
- The runner sets timeout_rescue in any arm when the writer failed but final L1-L3 = PASS, even with no revision or a rater rejection. The disposition here additionally requires a revision and the endpoint, so the two counts can differ; both are reported.
- M1 has no locator validator: its verified/nulled counts are not applicable, not zero.
- Exploratory and post hoc (v2.3): no hypothesis test is attached to these counts.

| Dataset | Arm | Seed | Disposition | Reason | Honest null | Raw | Verified | Nulled |
|---|---|---|---|---|---|---|---|---|
| P3-06 | M1 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 8 | n/a | n/a |
| P3-06 | M1 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 11 | n/a | n/a |
| P3-06 | M1 | 202603 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 9 | n/a | n/a |
| P3-05 | M1 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 8 | n/a | n/a |
| P3-05 | M1 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 9 | n/a | n/a |
| P3-05 | M1 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 7 | n/a | n/a |
| P3-03 | M1 | 202601 | no_change_fail | revised, but the writer had failed: no baseline to regress from | False | 8 | n/a | n/a |
| P3-03 | M1 | 202602 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 9 | n/a | n/a |
| P3-03 | M1 | 202603 | timeout_rescue | writer failed, revised, endpoint met | False | 9 | n/a | n/a |
| P3-04 | M1 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 10 | n/a | n/a |
| P3-04 | M1 | 202602 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 12 | n/a | n/a |
| P3-04 | M1 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 6 | n/a | n/a |
| P3-10 | M1 | 202601 | no_change_fail | revised, but the writer had failed: no baseline to regress from | False | 11 | n/a | n/a |
| P3-10 | M1 | 202602 | no_change_fail | revised, but the writer had failed: no baseline to regress from | False | 10 | n/a | n/a |
| P3-10 | M1 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 10 | n/a | n/a |
| P3-07 | M1 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 11 | n/a | n/a |
| P3-07 | M1 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 9 | n/a | n/a |
| P3-07 | M1 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 8 | n/a | n/a |
| P3-06 | M2 | 202601 | beneficial_repair | revised, endpoint met (inferred) | False | 11 | 11 | 0 |
| P3-06 | M2 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 12 | 12 | 0 |
| P3-06 | M2 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 8 | 8 | 0 |
| P3-05 | M2 | 202601 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 9 | 9 | 0 |
| P3-05 | M2 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 11 | 10 | 1 |
| P3-05 | M2 | 202603 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 7 | 7 | 0 |
| P3-03 | M2 | 202601 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 6 | 6 | 0 |
| P3-03 | M2 | 202602 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 8 | 8 | 0 |
| P3-03 | M2 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 8 | 8 | 0 |
| P3-04 | M2 | 202601 | beneficial_repair | revised, endpoint met (inferred) | False | 6 | 6 | 0 |
| P3-04 | M2 | 202602 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 8 | 8 | 0 |
| P3-04 | M2 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 6 | 6 | 0 |
| P3-10 | M2 | 202601 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 7 | 7 | 0 |
| P3-10 | M2 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 8 | 8 | 0 |
| P3-10 | M2 | 202603 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 7 | 7 | 0 |
| P3-07 | M2 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 8 | 8 | 0 |
| P3-07 | M2 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 8 | 8 | 0 |
| P3-07 | M2 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 7 | 7 | 0 |
| P3-06 | M3 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 17 | 17 | 0 |
| P3-06 | M3 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 10 | 10 | 0 |
| P3-06 | M3 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 11 | 11 | 0 |
| P3-05 | M3 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 11 | 11 | 0 |
| P3-05 | M3 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 11 | 7 | 4 |
| P3-05 | M3 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 11 | 9 | 2 |
| P3-03 | M3 | 202601 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 9 | 9 | 0 |
| P3-03 | M3 | 202602 | no_change_fail | revised, but the writer had failed: no baseline to regress from | False | 15 | 15 | 0 |
| P3-03 | M3 | 202603 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 12 | 12 | 0 |
| P3-04 | M3 | 202601 | beneficial_repair | revised, endpoint met (inferred) | False | 8 | 8 | 0 |
| P3-04 | M3 | 202602 | beneficial_repair | revised, endpoint met (inferred) | False | 8 | 8 | 0 |
| P3-04 | M3 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 5 | 4 | 1 |
| P3-10 | M3 | 202601 | no_change_fail | revised, null result not rejected by a rater | True | 15 | 15 | 0 |
| P3-10 | M3 | 202602 | no_change_fail | revised, but the writer had failed: no baseline to regress from | False | 13 | 13 | 0 |
| P3-10 | M3 | 202603 | no_change_fail | revised, null result not rejected by a rater | True | 11 | 11 | 0 |
| P3-07 | M3 | 202601 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 13 | 13 | 0 |
| P3-07 | M3 | 202602 | no_change_fail | revised, null result not rejected by a rater | True | 9 | 8 | 1 |
| P3-07 | M3 | 202603 | over_criticism_or_regression | revised from a completed writer run, endpoint not met (inferred) | False | 5 | 5 | 0 |

## Consistency with the runner summary

37/37 checks match.

