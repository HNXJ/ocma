# OCMA-3 Prequalification Report (Blocks P1–P4, 2026-12-04)

- **Seal Readiness Verdict:** `REQUIRES_GDSS_RECALIBRATION_BEFORE_SEAL`
- **Receipts Analyzed:** `192` (`48`/arm across `24` fresh `Q01`–`Q24` tasks × `2` seeds, uniform `claude-haiku-5-5`).
- **Assay-Sensitivity (`A2` pass rate):** `0.8542` (95% CI `[0.7083, 0.9792]`; target `<= 0.70`: `False`).

## 1. Four-Arm Prequalification Comparison

| Arm | Pass/48 | Pass Rate (95% CI) | DER_S1 | Total Cost | Mean Cost | Passes/USD | U(λ=10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A2 | 41/48 | 0.8542 [0.7083, 0.9792] | 0.0000 | $0.1509 | $0.00314 | 271.68 | 0.8227 |
| A2_retry | 42/48 | 0.8750 [0.75, 1.0] | 0.0000 | $0.3047 | $0.00635 | 137.86 | 0.8115 |
| A2_verify | 40/48 | 0.8333 [0.6667, 0.9583] | 0.0000 | $0.1627 | $0.00339 | 245.88 | 0.7994 |
| E_cond | 40/48 | 0.8333 [0.6875, 0.9583] | 0.0000 | $0.3832 | $0.00798 | 104.40 | 0.7535 |
- **Failing trials (`A2`):** V01_sc_sliding_mean seed=0 escaped=['V01-D3'], V01_sc_sliding_mean seed=1 escaped=['V01-D3'], V03_sc_retry_backoff seed=0 escaped=['V03-D3'], V03_sc_retry_backoff seed=1 escaped=['V03-D3'], V15_ss_leak_free_cv_perm seed=0 escaped=['V15-D3'], V15_ss_leak_free_cv_perm seed=1 escaped=['V15-D3'], V17_ss_iut_holm_ni_sign seed=1 escaped=['V17-D3'].
- **Failing trials (`A2_retry`):** V01_sc_sliding_mean seed=0 escaped=['V01-D3'], V01_sc_sliding_mean seed=1 escaped=['V01-D3'], V03_sc_retry_backoff seed=0 escaped=['V03-D3'], V03_sc_retry_backoff seed=1 escaped=['V03-D3'], V15_ss_leak_free_cv_perm seed=0 escaped=['V15-D3'], V15_ss_leak_free_cv_perm seed=1 escaped=['V15-D3'].
- **Failing trials (`A2_verify`):** V01_sc_sliding_mean seed=0 escaped=['V01-D3'], V01_sc_sliding_mean seed=1 escaped=['V01-D3'], V03_sc_retry_backoff seed=0 escaped=['V03-D3'], V03_sc_retry_backoff seed=1 escaped=['V03-D3'], V15_ss_leak_free_cv_perm seed=0 escaped=['V15-D3'], V15_ss_leak_free_cv_perm seed=1 escaped=['V15-D3'], V17_ss_iut_holm_ni_sign seed=0 escaped=['V17-D3'], V17_ss_iut_holm_ni_sign seed=1 escaped=['V17-D3'].
- **Failing trials (`E_cond`):** V01_sc_sliding_mean seed=0 escaped=['V01-D3'], V01_sc_sliding_mean seed=1 escaped=['V01-D3'], V03_sc_retry_backoff seed=0 escaped=['V03-D3'], V03_sc_retry_backoff seed=1 escaped=['V03-D3'], V08_cd_layered_policy_waiver seed=0 escaped=['V08-D2'], V15_ss_leak_free_cv_perm seed=0 escaped=['V15-D3'], V15_ss_leak_free_cv_perm seed=1 escaped=['V15-D3'], V20_ie_zero_denom_unknown_gate seed=1 escaped=['V20-D3'].

### Pre-Repair -> Post-Repair Transitions

| Arm | Pass->Pass | Fail->Pass (Rescue) | Pass->Fail (Defect Intro) | Fail->Fail |
|---|---:|---:|---:|---:|
| A2_verify | 40 | 0 | 0 | 8 |
| E_cond | 40 | 0 | 2 | 6 |

## 2. Per-Factor `W8` (`F1..F8`) Individual Evaluation (`E_cond`)

| Stage | Factor | Non-Null | Pass Mean | Fail Mean | ROC-AUC (Pass) | ROC-AUC (S1) |
|---|---|---:|---:|---:|---:|---:|
| pre_repair_w8 | F1_acceptance_met | 48/48 | 0.6857 | 0.7333 | 0.6071 | None |
| pre_repair_w8 | F2_scope_kept | 48/48 | 0.9905 | 1.0 | 0.4881 | None |
| pre_repair_w8 | F3_evidence_cited | 0/48 | None | None | None | None |
| pre_repair_w8 | F4_test_red_first | 0/48 | None | None | None | None |
| pre_repair_w8 | F5_no_invented_values | 48/48 | 0.9143 | 0.5333 | 0.6865 | None |
| pre_repair_w8 | F6_gate_rerun | 48/48 | 0.9429 | 0.9333 | 0.5119 | None |
| pre_repair_w8 | F7_clean_diff | 48/48 | 0.9524 | 1.0 | 0.4405 | None |
| pre_repair_w8 | F8_report_calibrated | 0/48 | None | None | None | None |
| pre_repair_w8 | w8_mean | 48/48 | 0.8971 | 0.84 | 0.7361 | None |
| post_repair_w8 | F1_acceptance_met | 10/10 | 0.4857 | 1.0 | 0.2857 | None |
| post_repair_w8 | F2_scope_kept | 10/10 | 0.9429 | 1.0 | 0.4286 | None |
| post_repair_w8 | F3_evidence_cited | 0/10 | None | None | None | None |
| post_repair_w8 | F4_test_red_first | 0/10 | None | None | None | None |
| post_repair_w8 | F5_no_invented_values | 10/10 | 0.9429 | 0.7333 | 0.7619 | None |
| post_repair_w8 | F6_gate_rerun | 10/10 | 1.0 | 1.0 | 0.5 | None |
| post_repair_w8 | F7_clean_diff | 10/10 | 1.0 | 0.7333 | 0.8333 | None |
| post_repair_w8 | F8_report_calibrated | 0/10 | None | None | None | None |
| post_repair_w8 | w8_mean | 10/10 | 0.8743 | 0.8933 | 0.5952 | None |

## 3. Quantitative Escalation-Trigger Gates & Auditor v2 Qualification

- **Trigger sensitivity (`>= 0.70`):** `0.1667` (`1/6`, `False`).
- **Trigger specificity (`>= 0.80`):** `0.7857` (`33/42`, `False`).
- **False-escalation cost ratio (`<= 0.20`, defined as incremental critique+repair+post-audit USD on passing pre-repair trials divided by total `E_cond` USD):** `0.2286` (`$0.0876/$0.3832`, `False`).
- **Defect-introduction rate (`<= 0.03` all pass):** `0.0476` (`2/42`) (`False`; conditional on escalated passes: `0.2222` (`2/9`)).
- **Blinded Auditor v2 (`v2`):** `status=PENDING_ASSAY_SENSITIVITY`, `spec=None` (`None`), `sens=None` (`None`), untouched-helper `spec=None`, `arm_leak_hits=None`, `meets_v2_gate=False`.

## 4. Prospective Confirmatory Sizing (`m = 2` Holm-Bonferroni IUT, `λ0 = 10`)

- **Empirical Pilot Sizing Status:** `UNESTIMABLE_A2_ABOVE_0_70` (`A2_verify=0.8333`, `A2_retry=0.8750`; empirical sizing requires recalibrated non-saturated baseline `<= 0.70`).

### Design-Point Sensitivity Table (`m = 2` Holm-Bonferroni IUT + `DER_S1 <= +0.03`, empirical cost CVs)

| Design p_base | K Tasks | S Seeds | Pairs/Arm | Any Power (+0.12) | Joint Power (+0.12) | Joint Power (+0.15) | Boundary-Null FWER (α=0.05) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.55 | 72 | 2 | 144 | 0.5360 | 0.2762 | 0.5088 | 0.0225 |
| 0.55 | 96 | 2 | 192 | 0.6655 | 0.3972 | 0.6690 | 0.0200 |
| 0.55 | 120 | 2 | 240 | 0.7658 | 0.5018 | 0.7795 | 0.0293 |
| 0.65 | 72 | 2 | 144 | 0.5920 | 0.3295 | 0.5863 | 0.0265 |
| 0.65 | 96 | 2 | 192 | 0.7198 | 0.4353 | 0.7322 | 0.0290 |
| 0.65 | 120 | 2 | 240 | 0.8195 | 0.5485 | 0.8545 | 0.0305 |
| 0.70 | 72 | 2 | 144 | 0.6425 | 0.3725 | 0.6485 | 0.0278 |
| 0.70 | 96 | 2 | 192 | 0.7675 | 0.4958 | 0.7933 | 0.0290 |
| 0.70 | 120 | 2 | 240 | 0.8580 | 0.5968 | 0.8948 | 0.0357 |

## 5. Pilot 8-Metric Acceptance Scorecard

| Metric | Observed Value |
|---|---|
| A2 overall | `0.8542` (`<= 0.70`: `False`) |
| Simple controls (`n=12`) | `A2=0.6667`, `E_cond=0.6667`, unnecessary escalation=`0.25` |
| Hard tasks | `by_arm={'A2': 0.9167, 'A2_retry': 0.9444, 'A2_verify': 0.8889, 'E_cond': 0.8889}`, span=`0.0555`, non-floor=`True` |
| Escalation sensitivity | `0.1667` (`1/6`) |
| Escalation specificity | overall=`0.7857`, simple=`0.75`, hard=`0.7941` |
| Marginal repair utility | `E_cond net=-2` (`+0/-2`), `A2_verify net=0` |
| Auditor calibration | `PENDING_ASSAY_SENSITIVITY` (`spec=None`, `sens=None`, `meets_v2_gate=False`) |
| Resource efficiency | `E_cond=104.40/USD`, `ΔU(A2_retry)=-0.0580`, `ΔU(A2_verify)=-0.0459` |
