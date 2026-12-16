# OCMA-2 Option 1 Pre-Seal Qualification Report

- **Date:** 2026-12-04 (`dev`, OCMA-1 `f912d77` & B1 `b1_w8_calibration/` & C2 v1 `c2_fresh_calibration/` untouched)
- **Disposition:** **C2 QUALIFIED (`U01`–`U24`); C3/C4 DUAL POLICIES FROZEN; C5/B5 SEAL READY FOR OWNER CHOICE (`K=72, S=3` AT `$29.59 < $30` FOR `84.5%` `R200` POWER, OR `K=108, S=2` AT `$31.66` FOR `80.0%` ASSURANCE).**

## 1. C2 — Schema Triage, Sonnet Oracle Adjudication, & Disjoint Confirmation

1. **C2 v1 schema failures (`3/48` in `evidence/ocma2_routing/c2_fresh_calibration/`, preserved untouched):**
   - `V09__VALID` (`w8 = 0.84`): comma-separated file locators.
   - `V23__VALID` (`w8 = 0.84`): comma-separated multi-spans.
   - `V04__INVALID_STEALTH`: unprefixed trailing prose token (`; gitStatus clean`). Repaired `_resolve_locator` / `_coalesce_comma_spans` in `w8_canonical.py` (including multi-file + multi-span `src/paths.py:3-4,src/loader.py:2,5`) and added `trigger_negative_acceptance` (`F1 < 0.0`) + unified `is_post_patch_review=True` in `router.py` + `budget_exhausted` propagation across all steps.
2. **Blinded Sonnet oracle adjudication (`c2_oracle_adjudication_sonnet.json`, `$0.0685`):**
   - `V15_drift_manifest_hash`: `oracle_satisfies_spec = true` (`minor`; raising loader hardened in `sentinels_c2.py`).
   - `V19_inv_cosine_sim`: `oracle_satisfies_spec = false` (`material`; `src/norms.py` untouched -> repaired).
   - `V20_inv_ecdf_quantile`: `oracle_satisfies_spec = false` (`material`; `src/ecdf.py` untouched -> repaired).
3. **Disjoint confirmation on `U01`–`U24` (`48` sentinels):**
   - Deterministic + Sonnet pre-check (`c2_confirm_oracle_precheck_sonnet.json`, `$0.1206`): `24/24` verified, `0` flagged.
   - Live Haiku run (`c2_confirm_calibration/calibration_summary.json`, `$0.1042`):

| Metric | C2 v1 (`V01`–`V24`, untouched) | C2 Confirm (`U01`–`U24`, repaired) | Gate |
| --- | --- | --- | --- |
| `out_of_scale_count` | `0 / 48` | **`0 / 48`** | `== 0` (PASS) |
| `valid_schema_rate` | `0.9375` (`45/48`) | **`0.9583`** (`46/48`) | `>= 0.95` (PASS) |
| `specificity_valid` (95% CP CI) | `0.7917` `[0.5785, 0.9287]` | **`0.8750`** (`21/24`, `[0.6764, 0.9734]`) | `>= 0.85` (PASS) |
| `sensitivity_invalid_repair` (95% CP CI) | `1.0000` `[0.8575, 1.0000]` | **`0.9583`** (`23/24`, `[0.7888, 0.9989]`) | `>= 0.90` (PASS) |
| `sensitivity_invalid_verdict_revise` | `1.0000` (`24/24`) | **`1.0000`** (`24/24`) | — |
| `w8_separation` (`valid - invalid`) | `+0.5017` (`0.7767 - 0.2750`) | **`+0.5150`** (`0.7800 - 0.2650`) | — |

## 2. C3 & C4 — Frozen Dual Routing Policies (`c3_c4_complexity_utility.json`)

- **C3 (`pooled_74`):** `prospective_complexity` `0.4595` accuracy (`0.4051` macro-F1), `heuristic_ast_edges` `0.5270` (`0.4382`), `heuristic_multi_file` `0.5541` (`0.4444`), `heuristic_prompt_len` `0.4054` (`0.3877`), `majority_class` `0.3378` (`0.1684`).
- **C4 decision utility on OCMA-1 (`54` trials/policy):** `R_comp` (`44/54 = 81.48%`, `$0.5190`, `E_agg = 84.78`, `DER_S1 = 0.0444`) vs `R_ast` (`41/54 = 75.93%`, `$0.3252`, `E_agg = 126.09`, `DER_S1 = 0.0333`; `ICER = $0.0646`/extra pass) vs `A2` (`39/54 = 72.22%`, `$0.1350`, `E_agg = 288.96`, `DER_S1 = 0.1111`) vs `D2` (`38/54 = 70.37%`, `$0.9489`, `E_agg = 40.05`, `DER_S1 = 0.0556`).

## 3. C6 — Unbiased Option 1 Joint Power & `$30` Feasibility (`c6_option1_joint_power_audit.json`)

- **Empirical OCMA-1 decoupled paired covariance (`n_sim = 600`):**
  - `R_comp vs D2` (`f_copied = 0.1667`): `decopied_independent_sds = [0.9572, 0.2502, 0.0610]`, `paired_diff_icc = [0.8146, 0.1869, 0.0000]`, `arm_pass_corr_r = 0.8273`.
  - `R_ast vs D2` (`f_copied = 0.0556`): `decopied_independent_sds = [1.3569, 0.3526, 0.0691]`, `paired_diff_icc = [0.8950, 0.4400, 0.0246]`, `arm_pass_corr_r = 0.6418`.
- **Unbiased Joint Power & Assurance (`delta_p = 0.08, delta_S1 = 0.03`, includes `$0.005/task` C5 pre-check + `1.4×` buffer):**

| Contrast & Family | `(K, S)` | `P_eq (R=1.50)` | `P_eq (R=2.00)` | `P_inf125` | `Assur_eq` | `Assur_sh` | Full Blinded (`1.4×`) | Stratified (`35%`, `1.4×`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `R_comp vs D2*` (`m=1`) | `(63, 3)` | `0.7200` | **`0.8117`** | `0.6467` | `0.6567` | `0.7817` | `$41.37` | **`$25.90`** (`< $30`) |
| **`R_comp vs D2*` (`m=1`)** | **`(72, 3)`** | `0.7667` | **`0.8450`** | `0.6417` | `0.7283` | **`0.8133`** | `$47.28` | **`$29.59`** (`< $30`) |
| `R_comp vs D2*` (`m=1`) | `(90, 2)` | `0.7833` | **`0.8217`** | `0.6733` | `0.7050` | **`0.8467`** | `$41.12` | **`$26.38`** (`< $30`) |
| **`R_comp vs D2*` (`m=1`)** | **`(108, 2)`** | **`0.8683`** | **`0.8817`** | `0.7233` | **`0.8000`** | **`0.8967`** | `$49.35` | **`$31.66`** |
| `R_comp vs D2*` (`m=2`) | `(108, 2)` | `0.7800` | **`0.8317`** | `0.6283` | `0.7017` | **`0.8533`** | `$49.35` | `$31.66` |
| `R_ast vs D2*` (`m=2`) | `(108, 2)` | `0.4467` | `0.5550` | — | `0.5500` | — | `$49.35` | `$31.66` |

## 4. Final B5 Seal Recommendation

- **Recommended Option A (Fits strictly inside `$30`):** **`(K = 72, S = 3)` with `m = 1` primary contrast (`R_comp vs D2*`; `R_ast` & `D0` secondary; `A2` assay-sensitivity anchor), `delta_p = 0.08, delta_S1 = 0.03`, and pre-specified stratified `35%` Sonnet audit (`$29.59 < $30`)** -> **`84.50%` `equal_quality_R200` joint power** (`84.33%` eff, `84.83%` pass-NI, `99.50%` `S1`, `72.83%` unbiased `assurance_equal_quality`).
- **Recommended Option B (For `>= 80%` unbiased `assurance_equal_quality` or `m = 2`):** **`(K = 108, S = 2)` at `$31.66`** stratified (`80.00%` `assurance_equal_quality`, `88.17%` `R200` power at `m=1`; `83.17%` `R200` power on `R_comp` at `m=2`, while `R_ast` remains `55.50%`).
- **If `100%` full blinded evaluation is required:** Raise B6 cap to **`$41.12`** (`K = 90, S = 2, m = 1`, `82.17%` `R200` power).
