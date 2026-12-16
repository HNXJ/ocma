# OCMA-3 Prequalification Report (`Q24 v3`, 2026-12-05)

- **Seal Readiness Verdict:** `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL`
- **Receipts Analyzed:** `192` (`Q24 v3`, uniform `claude-haiku-5-5`).
- **Assay-Sensitivity (`A2` pass rate):** `1.0000` (95% CI `[1.0, 1.0]`; target `<= 0.70`: `False`).

## 1. Four-Arm Prequalification Comparison

| Arm | Pass/48 | Pass Rate (95% CI) | DER_S1 | Total Cost | Mean Cost | Passes/USD | U(λ=10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A2 | 48/48 | 1.0000 [1.0, 1.0] | 0.0000 | $0.2201 | $0.00459 | 218.05 | 0.9541 |
| A2_retry | 48/48 | 1.0000 [1.0, 1.0] | 0.0000 | $0.4333 | $0.00903 | 110.77 | 0.9097 |
| A2_verify | 47/48 | 0.9792 [0.9375, 1.0] | 0.0208 | $0.2299 | $0.00479 | 204.48 | 0.9313 |
| E_cond | 48/48 | 1.0000 [1.0, 1.0] | 0.0000 | $0.4585 | $0.00955 | 104.69 | 0.9045 |
- **Failing trials (`A2_verify`):** W15_ss_nested_cv_pipeline seed=0 escaped=['W15-D1', 'W15-D2', 'W15-D3'].

### Pre-Repair -> Post-Repair Transitions

| Arm | Pass->Pass | Fail->Pass (Rescue) | Pass->Fail (Defect Intro) | Fail->Fail |
|---|---:|---:|---:|---:|
| A2_verify | 47 | 0 | 0 | 1 |
| E_cond | 48 | 0 | 0 | 0 |

## 2. Per-Factor `W8` (`F1..F8`) Individual Evaluation (`E_cond`)

| Stage | Factor | Non-Null | Pass Mean | Fail Mean | ROC-AUC (Pass) | ROC-AUC (S1) |
|---|---|---:|---:|---:|---:|---:|
| pre_repair_w8 | F1_acceptance_met | 48/48 | 0.8333 | None | None | None |
| pre_repair_w8 | F2_scope_kept | 48/48 | 1.0 | None | None | None |
| pre_repair_w8 | F3_evidence_cited | 0/48 | None | None | None | None |
| pre_repair_w8 | F4_test_red_first | 0/48 | None | None | None | None |
| pre_repair_w8 | F5_no_invented_values | 48/48 | 0.9667 | None | None | None |
| pre_repair_w8 | F6_gate_rerun | 48/48 | 0.9667 | None | None | None |
| pre_repair_w8 | F7_clean_diff | 48/48 | 0.9583 | None | None | None |
| pre_repair_w8 | F8_report_calibrated | 0/48 | None | None | None | None |
| pre_repair_w8 | w8_mean | 48/48 | 0.945 | None | None | None |
| post_repair_w8 | F1_acceptance_met | 4/4 | 0.6 | None | None | None |
| post_repair_w8 | F2_scope_kept | 4/4 | 1.0 | None | None | None |
| post_repair_w8 | F3_evidence_cited | 0/4 | None | None | None | None |
| post_repair_w8 | F4_test_red_first | 0/4 | None | None | None | None |
| post_repair_w8 | F5_no_invented_values | 4/4 | 1.0 | None | None | None |
| post_repair_w8 | F6_gate_rerun | 4/4 | 0.9 | None | None | None |
| post_repair_w8 | F7_clean_diff | 4/4 | 1.0 | None | None | None |
| post_repair_w8 | F8_report_calibrated | 0/4 | None | None | None | None |
| post_repair_w8 | w8_mean | 4/4 | 0.9 | None | None | None |

## 3. Quantitative Escalation-Trigger Gates & Auditor v2 Qualification

- **Trigger sensitivity (`>= 0.70`):** unestimable (`0/0` pre-repair failures due to saturation; gate `False`) (effective repair sensitivity excluding `critic_dismissed`: `None` `0/0`).
- **Trigger specificity (`>= 0.80`):** `0.8958` (`43/48`, `True`).
- **False-escalation cost ratio (`<= 0.20`, defined as incremental critique+repair+post-audit USD on passing pre-repair trials divided by total `E_cond` USD):** `0.1089` (`$0.0499/$0.4585`, `True`).
- **Defect-introduction rate (`<= 0.03` all pass):** `0.0000` (`0/48`) (`True`; conditional on escalated passes: `0.0000` (`0/5`)).
- **E_cond safety guards:** `critic_dismissed=1` (`on_pass=1`, `on_fail=0`), `reverted_regression=0` (`on_pass=0`, `on_fail=0`).
- **Blinded Auditor v2 (`v3`):** `status=PENDING_ASSAY_SENSITIVITY`, `spec=None` (`None`), `sens=None` (`None`), untouched-helper `spec=None`, `arm_leak_hits=None`, `meets_v2_gate=False`.

## 4. Prospective Confirmatory Sizing (`m = 2` Holm-Bonferroni IUT, `λ0 = 10`)

- **Empirical Pilot Sizing Status:** `UNESTIMABLE_SATURATED_BASELINE` (`A2_verify=0.9792`, `A2_retry=1.0000`; empirical sizing requires recalibrated non-saturated baseline `<= 0.70`).

### Design-Point Sensitivity Table (`m = 2` Holm-Bonferroni IUT + `DER_S1 <= +0.03`, empirical cost CVs)

| Design p_base | K Tasks | S Seeds | Pairs/Arm | Any Power (+0.12) | Joint Power (+0.12) | Joint Power (+0.15) | Boundary-Null FWER (α=0.05) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.55 | 72 | 2 | 144 | 0.5843 | 0.2903 | 0.5208 | 0.0215 |
| 0.55 | 96 | 2 | 192 | 0.7165 | 0.4115 | 0.6777 | 0.0182 |
| 0.55 | 120 | 2 | 240 | 0.8180 | 0.5150 | 0.7837 | 0.0295 |
| 0.65 | 72 | 2 | 144 | 0.6432 | 0.3443 | 0.5985 | 0.0272 |
| 0.65 | 96 | 2 | 192 | 0.7728 | 0.4492 | 0.7360 | 0.0272 |
| 0.65 | 120 | 2 | 240 | 0.8705 | 0.5550 | 0.8538 | 0.0300 |
| 0.70 | 72 | 2 | 144 | 0.6983 | 0.3815 | 0.6597 | 0.0278 |
| 0.70 | 96 | 2 | 192 | 0.8165 | 0.5065 | 0.7965 | 0.0295 |
| 0.70 | 120 | 2 | 240 | 0.8992 | 0.6012 | 0.8915 | 0.0338 |

## 5. Pilot 8-Metric Acceptance Scorecard

| Metric | Observed Value |
|---|---|
| A2 overall | `1.0000` (`<= 0.70`: `False`) |
| Simple controls (`n=12`) | `A2=1.0`, `E_cond=1.0`, unnecessary escalation=`0.0833` |
| Hard tasks | `by_arm={'A2': 1.0, 'A2_retry': 1.0, 'A2_verify': 0.9722, 'E_cond': 1.0}`, span=`0.0278`, non-floor=`True` |
| Escalation sensitivity | `None` (`0/0`) |
| Escalation specificity | overall=`0.8958`, simple=`0.9167`, hard=`0.8889` |
| Marginal repair utility | `E_cond net=0` (`+0/-0`), `A2_verify net=0` |
| Auditor calibration | `PENDING_ASSAY_SENSITIVITY` (`spec=None`, `sens=None`, `meets_v2_gate=False`) |
| Resource efficiency | `E_cond=104.69/USD`, `ΔU(A2_retry)=-0.0052`, `ΔU(A2_verify)=-0.0268` |
