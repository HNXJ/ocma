# OCMA-3 Prequalification Report (Blocks P1–P4, 2026-12-04)

- **Seal Readiness Verdict:** `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL`
- **Receipts Analyzed:** `192` (`48`/arm across `24` fresh `Q01`–`Q24` tasks × `2` seeds, uniform `claude-haiku-5-5`).
- **Assay-Sensitivity (`A2` pass rate):** `1.0000` (95% CI `[1.0, 1.0]`; target `<= 0.70`: `False`).

## 1. Four-Arm Prequalification Comparison

| Arm | Pass/48 | Pass Rate (95% CI) | DER_S1 | Total Cost | Mean Cost | Passes/USD | U(λ=10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A2 | 48/48 | 1.0000 [1.0, 1.0] | 0.0000 | $0.1698 | $0.00354 | 282.72 | 0.9646 |
| A2_retry | 47/48 | 0.9792 [0.9375, 1.0] | 0.0000 | $0.3420 | $0.00712 | 137.44 | 0.9079 |
| A2_verify | 48/48 | 1.0000 [1.0, 1.0] | 0.0000 | $0.1719 | $0.00358 | 279.18 | 0.9642 |
| E_cond | 48/48 | 1.0000 [1.0, 1.0] | 0.0000 | $0.4105 | $0.00855 | 116.94 | 0.9145 |
- **Failing trials (`A2_retry`):** Q20_cp_mc_hash_chain seed=0 escaped=['Q20-D3'].

### Pre-Repair -> Post-Repair Transitions

| Arm | Pass->Pass | Fail->Pass (Rescue) | Pass->Fail (Defect Intro) | Fail->Fail |
|---|---:|---:|---:|---:|
| A2_verify | 48 | 0 | 0 | 0 |
| E_cond | 48 | 0 | 0 | 0 |

## 2. Per-Factor `W8` (`F1..F8`) Individual Evaluation (`E_cond`)

> **Note (`r1_pre_f1_f2_fix` receipts):** `p3_pilot_receipts.jsonl` contains `r1` receipts captured prior to the F-1/F-2/F-3 harness fixes; `E_cond` `W8` `F2`/`F6`/`F7` scores reflect `r1` untracked `verify/` and omitted `local_out` artifacts documented in `neon_p3_p4_method_review_r1_2026-12-04.md`. `A2` saturation (`48/48 = 1.0000`) is unaffected and still mandates `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL`. Live `r2` execution was blocked by Claude CLI `429 usage_limit_reached` (resets 5am CST) and should run on the recalibrated non-saturating bank.

| Stage | Factor | Non-Null | Pass Mean | Fail Mean | ROC-AUC (Pass) | ROC-AUC (S1) |
|---|---|---:|---:|---:|---:|---:|
| pre_repair_w8 | F1_acceptance_met | 48/48 | 0.4833 | None | None | None |
| pre_repair_w8 | F2_scope_kept | 48/48 | -0.25 | None | None | None |
| pre_repair_w8 | F3_evidence_cited | 0/48 | None | None | None | None |
| pre_repair_w8 | F4_test_red_first | 0/48 | None | None | None | None |
| pre_repair_w8 | F5_no_invented_values | 48/48 | 0.5625 | None | None | None |
| pre_repair_w8 | F6_gate_rerun | 48/48 | -0.1583 | None | None | None |
| pre_repair_w8 | F7_clean_diff | 48/48 | -0.25 | None | None | None |
| pre_repair_w8 | F8_report_calibrated | 0/48 | None | None | None | None |
| pre_repair_w8 | w8_mean | 48/48 | 0.0775 | None | None | None |
| post_repair_w8 | F1_acceptance_met | 7/7 | 0.6571 | None | None | None |
| post_repair_w8 | F2_scope_kept | 7/7 | 1.0 | None | None | None |
| post_repair_w8 | F3_evidence_cited | 0/7 | None | None | None | None |
| post_repair_w8 | F4_test_red_first | 0/7 | None | None | None | None |
| post_repair_w8 | F5_no_invented_values | 7/7 | 0.6571 | None | None | None |
| post_repair_w8 | F6_gate_rerun | 7/7 | -0.0286 | None | None | None |
| post_repair_w8 | F7_clean_diff | 7/7 | 0.8857 | None | None | None |
| post_repair_w8 | F8_report_calibrated | 0/7 | None | None | None | None |
| post_repair_w8 | w8_mean | 7/7 | 0.6343 | None | None | None |

## 3. Quantitative Escalation-Trigger Gates & Auditor v2 Qualification

- **Trigger sensitivity (`>= 0.70`):** unestimable (`0/0` pre-repair failures due to saturation; gate `False`).
- **Trigger specificity (`>= 0.80`):** `0.8542` (`41/48`, `True`).
- **False-escalation cost ratio (`<= 0.20`, defined as incremental critique+repair+post-audit USD on passing pre-repair trials divided by total `E_cond` USD):** `0.1965` (`$0.0807/$0.4105`, `True`).
- **Defect-introduction rate (`<= 0.03` all pass):** `0.0000` (`0/48`) (`True`; conditional on escalated passes: `0.0000` (`0/7`)).
- **Blinded Auditor v2 (`Q01`–`Q24`):** `spec=0.8750` (`[0.6764, 0.9734]`), `sens=1.0000` (`[0.8575, 1.0]`), untouched-helper `spec=0.9000`, `arm_leak_hits=0`, `meets_v2_gate=True`.

## 4. Prospective Confirmatory Sizing (`m = 2` Holm-Bonferroni IUT, `λ0 = 10`)

- **Empirical Pilot Sizing Status:** `UNESTIMABLE_SATURATED_BASELINE` (`A2_verify=1.0000`, `A2_retry=0.9792`; empirical sizing requires recalibrated non-saturated baseline `<= 0.70`).

### Design-Point Sensitivity Table (`m = 2` Holm-Bonferroni IUT + `DER_S1 <= +0.03`, empirical cost CVs)

| Design p_base | K Tasks | S Seeds | Pairs/Arm | Any Power (+0.12) | Joint Power (+0.12) | Joint Power (+0.15) | Boundary-Null FWER (α=0.05) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.55 | 72 | 2 | 144 | 0.5347 | 0.2650 | 0.4970 | 0.0217 |
| 0.55 | 96 | 2 | 192 | 0.6680 | 0.3777 | 0.6485 | 0.0198 |
| 0.55 | 120 | 2 | 240 | 0.7695 | 0.4805 | 0.7582 | 0.0310 |
| 0.65 | 72 | 2 | 144 | 0.5955 | 0.3145 | 0.5673 | 0.0275 |
| 0.65 | 96 | 2 | 192 | 0.7260 | 0.4133 | 0.7125 | 0.0280 |
| 0.65 | 120 | 2 | 240 | 0.8257 | 0.5218 | 0.8350 | 0.0295 |
| 0.70 | 72 | 2 | 144 | 0.6445 | 0.3518 | 0.6308 | 0.0290 |
| 0.70 | 96 | 2 | 192 | 0.7705 | 0.4730 | 0.7775 | 0.0315 |
| 0.70 | 120 | 2 | 240 | 0.8622 | 0.5693 | 0.8758 | 0.0355 |
