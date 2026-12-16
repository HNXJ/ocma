# OCMA-2 B6 GDSS Diagnostic Campaign (2026-12-04)

- **Scope:** Read-only diagnostic over all `1080` B6 confirmatory trials (`216` pairs/arm) + `974` blinded Sonnet audit records. Original B5 frozen files and `b6_confirmatory/` receipts remain 100% untouched.
- **Preserved OCMA-2 Verdict:** `R_comp vs D2*` = `FALSIFIED_QUALITY`; original B6 blinded Sonnet specificity = `0.7315 < 0.85`; `A2` assay-sensitivity warning active.

## 1. Marginal Organizational Utility (`A2 -> D0 -> R_ast -> R_comp -> D2*`)

| Arm | Pass/216 | Pass Rate | DER_S1 | Cost (USD) | Passes/USD | ΔPass vs A2 | ΔCost vs A2 | ΔPass/ΔCost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A2 | 184/216 | 0.8519 | 0.0787 | $0.4985 | 369.14 | +0 | $+0.0000 | — |
| D0 | 184/216 | 0.8519 | 0.0880 | $1.4496 | 126.93 | +0 | $+0.9511 | 0.00 |
| R_ast | 184/216 | 0.8519 | 0.0926 | $1.6134 | 114.04 | +0 | $+1.1150 | 0.00 |
| R_comp | 179/216 | 0.8287 | 0.1111 | $1.7797 | 100.58 | -5 | $+1.2812 | -3.90 |
| D2* | 182/216 | 0.8426 | 0.0972 | $2.4339 | 74.78 | -2 | $+1.9355 | -1.03 |

### Cost Ledger Breakdown (USD)

| Arm | Exec | Audit | Repair | Routing | Esc | Total |
|---|---:|---:|---:|---:|---:|---:|
| A2 | $0.4985 | $0.0000 | $0.0000 | $0.0000 | $0.0000 | $0.4985 |
| D0 | $1.4496 | $0.0000 | $0.0000 | $0.0000 | $0.0000 | $1.4496 |
| R_ast | $1.1527 | $0.3015 | $0.0770 | $0.0000 | $0.0120 | $1.6134 |
| R_comp | $1.3147 | $0.3424 | $0.0638 | $0.0000 | $0.0000 | $1.7797 |
| D2* | $1.7405 | $0.5105 | $0.0952 | $0.0000 | $0.0000 | $2.4339 |

### By Regime (`simple`, `coupled`, `deep`)

| Regime | Arm | Pass/N | Pass Rate | DER_S1 | Cost (USD) | ΔPass vs A2 |
|---|---|---:|---:|---:|---:|---:|
| coupled | A2 | 58/72 | 0.8056 | 0.1250 | $0.1533 | +0 |
| coupled | D0 | 57/72 | 0.7917 | 0.1528 | $0.4579 | -1 |
| coupled | R_ast | 59/72 | 0.8194 | 0.1250 | $0.5169 | +1 |
| coupled | R_comp | 56/72 | 0.7778 | 0.1528 | $0.6242 | -2 |
| coupled | D2* | 55/72 | 0.7639 | 0.1667 | $0.7521 | -3 |
| deep | A2 | 54/72 | 0.7500 | 0.1111 | $0.2259 | +0 |
| deep | D0 | 55/72 | 0.7639 | 0.1111 | $0.5874 | +1 |
| deep | R_ast | 53/72 | 0.7361 | 0.1528 | $0.9770 | -1 |
| deep | R_comp | 51/72 | 0.7083 | 0.1806 | $1.0211 | -3 |
| deep | D2* | 55/72 | 0.7639 | 0.1250 | $1.0274 | +1 |
| simple | A2 | 72/72 | 1.0000 | 0.0000 | $0.1193 | +0 |
| simple | D0 | 72/72 | 1.0000 | 0.0000 | $0.4043 | +0 |
| simple | R_ast | 72/72 | 1.0000 | 0.0000 | $0.1195 | +0 |
| simple | R_comp | 72/72 | 1.0000 | 0.0000 | $0.1343 | +0 |
| simple | D2* | 72/72 | 1.0000 | 0.0000 | $0.6544 | +0 |

## 2. Paired `(task_id, seed)` Concordance vs `A2` & Repair Transitions

| Arm vs A2 | Both Pass | Arm Rescues (`A2=0,Arm=1`) | Defect Intro (`A2=1,Arm=0`) | Both Fail | Trial-level McNemar p (unclustered, n=216) |
|---|---:|---:|---:|---:|---:|
| D0 | 180 | 4 | 4 | 28 | 1.0000 |
| R_ast | 179 | 5 | 5 | 27 | 1.0000 |
| R_comp | 176 | 3 | 8 | 29 | 0.2266 |
| D2* | 176 | 6 | 8 | 26 | 0.7905 |

### Hidden-Defect Escape (`local_pytest_ok == True` yet `l1_l2_pass == False`)

| Arm | Local Pytest OK | Hidden Fail | Escape Rate |
|---|---:|---:|---:|
| A2 | 216/216 | 32 | 0.1481 |
| D0 | 216/216 | 32 | 0.1481 |
| R_ast | 216/216 | 32 | 0.1481 |
| R_comp | 216/216 | 37 | 0.1713 |
| D2* | 216/216 | 34 | 0.1574 |

### Bounded Repair Stratification (`repair_cost_usd > 0` Executed vs Final Post-Repair `aud2` Residual `should_repair`)

Note: `router.py` overwrites initial `aud1` `w8_validation`/`repair_triggers` with post-repair `aud2` whenever bounded repair executes (`82` total repaired trials across `D2*`, `R_comp`, `R_ast`).

| Arm | W8 Trials | Repaired (`cost>0`) | Repaired Pass Rate | No-Repair Pass Rate | Post-Repair Residual Trigger (`aud2`) | Residual Pass Rate | Repair Spend |
|---|---:|---:|---:|---:|---:|---:|---:|
| D2* | 216 | 36 (30 pass) | 0.8333 | 0.8444 | 8 | 0.6250 | $0.0952 |
| R_comp | 132 | 20 (10 pass) | 0.5000 | 0.7857 | 6 | 0.3333 | $0.0638 |
| R_ast | 126 | 26 (16 pass) | 0.6154 | 0.8200 | 7 | 0.7143 | $0.0770 |

## 3. Final Post-Repair (`aud2`) `W8` Predictive Validity vs Deterministic Acceptance

- **Overall audited (`n=474`, final post-repair `aud2` receipt values):** `ROC-AUC(w8_mean -> l1_l2_pass) = 0.5932`, `ROC-AUC(-w8_mean -> S1_escape) = 0.5931`.
- **`w8_mean` distribution (`aud2`):** pass mean=`0.9198` (median `0.92`), fail mean=`0.8875` (median `0.92`).
- **Final `w8_mean >= 0.6` vs `l1_l2_pass`:** TP=373, FP=95, FN=5, TN=1 (sens=0.9868, spec=0.0104).
- **Final post-repair residual `should_repair` (`n=21` across arms, `21` flagged) vs `S1_critical` escape:** TP=7, FP=14, FN=56, TN=397 (sens=0.1111, spec=0.9659).
- **Final post-repair (`aud2`) trigger counts:** `{'trigger_invalid_output': 14, 'trigger_low_aggregate': 6, 'trigger_critical_factor_veto': 0, 'trigger_mandatory_gate_fail': 0, 'trigger_negative_acceptance': 6}`.

## 4. Zero `R_comp` Escalations Diagnosis

- **`R_comp` (`A2_fast_with_escalation_guard`):** `84` trials, `local_pytest_ok=84/84`, `changed_scope > 2 = 0`, `escalations_used=0`, `l1_l2_pass=81/84`, `escaped_S1=0`, `escalated_failures=0`, `bypassed_failures=3`.
- **`R_ast` (`A2_fast_with_escalation_guard`):** `94` trials, `local_pytest_ok=94/94`, `changed_scope > 2 = 4`, `escalations_used=4`, `l1_l2_pass=86/94`, `escaped_S1=4`, `escalated_failures=4`, `bypassed_failures=4`.

## 5. Task-Level Benefit Conditions (Spearman rho vs Prospective Features)

| Feature | rho(D2* - A2) | rho(D0 - A2) | rho(R_ast - A2) |
|---|---:|---:|---:|
| import_edges | -0.1173 | -0.0462 | -0.0681 |
| repo_py_files | -0.0094 | -0.0055 | -0.0369 |
| predicted_scope_count | -0.0007 | -0.0004 | -0.0413 |
| baseline_src_loc | -0.0484 | -0.0181 | -0.0295 |
| spec_requirement_clauses | +0.0165 | -0.0140 | -0.0142 |

## 6. Blinded Audit Context-Failure Breakdown

- **Valid sentinels rejected:** `29/108` -> `{'strict_spec_or_other': 21, 'missing_unchanged_file_in_diff': 8}`.
- **Initial real-trial discrepancies (`8/390`):** `{'missing_unchanged_file_in_diff': 8}`.
- **All audited `l1_l2_pass==True` with Sonnet `REVISE` (`86`):** `{'strict_spec_or_other': 21, 'missing_unchanged_file_in_diff': 65}`.

## 7. Repaired Blinded Auditor v2 (`U01`–`U24` Disjoint Qualification)

- **Model:** `claude-sonnet-5-5` (`n_valid=24`, `n_invalid=24`, `arm_leak_hits=0`, `cost=$0.6992`).
- **Specificity:** `0.9583` (95% CI `[0.7888, 0.9989]`); **Sensitivity:** `1.0000` (95% CI `[0.8575, 1.0]`); **`meets_v2_gate=True`**.
