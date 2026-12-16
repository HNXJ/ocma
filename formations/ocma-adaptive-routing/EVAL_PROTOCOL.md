# OCMA-2 Prospective Evaluation Protocol (`ocma-adaptive-routing`, Option B Locked)

- **Goal:** `G-5` (`artifacts/goal_stack.md`)
- **Formation under test:** [ocma-adaptive-routing](README.md) (`jarness@4884101` aligned)
- **Status:** `OPTION_B_PRE_SEAL_READY / AWAITING_B5_OWNER_SEAL` (C2 confirmed on disjoint `U01`–`U24`; C5 `108`-task bank built & qualified `108/108`; B6 execution HELD pending Owner B5 Seal)
- **Seal manifest:** [B5_SEAL_MANIFEST.json](B5_SEAL_MANIFEST.json) (verifiable via `python -m cases.ocma2_routing.build_b5_seal --verify`)
- **Preservation rule:** Preserves all OCMA-1 fixtures, receipts, and protocols (`cases/ocma1_eval/`, `evidence/ocma1_eval/`, `formations/ocma-xpree-xgdss/`), frozen routers (`complexity.py`, `router.py`), and historical B1 (`b1_w8_calibration/`) and C2 (`c2_fresh_calibration/`, `c2_confirm_calibration/`) receipts unchanged.

## 1. Block B1 & C2 — Canonical `W8` Schema, Oracle Repair, & Disjoint Confirmation

- **Contract (`cases/ocma2_routing/w8_canonical.py`):** Exact 8 factors of `method/work_ontology.md`, canonical discrete scale `{-1.0, -0.6, 0.0, +0.2, +0.6, +1.0}` + `null`, per-factor `{score, locator, evidence}`, host-computed `w8_mean`, `w8_min`, `/100`, and separate `null`/`negative`/`veto` states.
- **Five separately tested repair triggers:** `trigger_invalid_output`, `trigger_low_aggregate` (`w8_mean < 0.6`), `trigger_critical_factor_veto` (any factor `-1.0`), `trigger_mandatory_gate_fail`, `trigger_negative_acceptance` (`F1_acceptance_met < 0.0`).
- **Unified auditor mode:** Live execution (`router.py`) uses `is_post_patch_review=True` (the exact 5-factor repo+diff+pytest mode calibrated on B1, `V01`–`V24`, and `U01`–`U24`), eliminating calibration-vs-runtime drift.
- **C2 v1 (`V01`–`V24`, preserved in `evidence/ocma2_routing/c2_fresh_calibration/`):** `48` sentinels (`$0.1134`), `0` out-of-scale, `valid_schema_rate = 0.9375` (`45/48`), `sensitivity_invalid_repair = 1.0000` (`[0.8575, 1.0000]`), `specificity_valid = 0.7917` (`19/24`, `[0.5785, 0.9287]`). Blinded Sonnet adjudication (`c2_oracle_adjudication_sonnet.json`, `$0.0685`) repaired `V15`/`V19`/`V20` and `_resolve_locator` / `_coalesce_comma_spans` in `w8_canonical.py`.
- **Disjoint confirmation (`U01`–`U24`, `evidence/ocma2_routing/c2_confirm_calibration/`):** Pre-checked by deterministic alignment + Sonnet (`0` flagged across `24` tasks, `$0.1206`). Live Haiku run (`48` sentinels, `$0.1042`): `out_of_scale_count = 0`, `valid_schema_rate = 0.9583` (`46/48`), **`specificity_valid = 0.8750`** (`21/24`, 95% Clopper–Pearson CI `[0.6764, 0.9734]`), **`sensitivity_invalid_repair = 0.9583`** (`23/24`, CI `[0.7888, 0.9989]`; `sensitivity_invalid_verdict_revise = 1.0000`), **`w8_separation = +0.5150`** (`0.7800` vs `0.2650`), `meets_c2_gate = true`.

## 2. Block B2 & C3/C4 — Dual Frozen Routing Policies (`R_comp` and `R_ast`)

- Strictly pre-execution (`task["prompt"]` + baseline `repo_dir` only; outcome-free allowlist enforced in `cases/ocma2_routing/complexity.py` and `test_ocma2_routing.py`, empty diff vs `c954c60`):
  - **`R_comp` (`prospective_complexity`, alias `R_adapt`):** Multi-feature rule classifier (`import_edges`, `repo_py_files`, `predicted_scope_count`, `has_numeric_or_stat_invariant`, `has_doc_or_schema_sync`, `spec_requirement_clauses`, `baseline_src_loc`).
  - **`R_ast` (`heuristic_ast_edges`):** Frozen AST-edge heuristic (`import_edges == 0 -> simple`, `1 -> coupled`, `>= 2 -> deep`).
- **C4 decision utility (`evidence/ocma2_routing/c3_c4_complexity_utility.json`):** On OCMA-1 (`54` trials), `R_comp` (`44/54`, `$0.5190`, `E_agg = 84.78`, `DER_S1 = 0.0444`) gains `3` strict passes over `R_ast` (`41/54`, `$0.3252`, `E_agg = 126.09`, `DER_S1 = 0.0333`) at `$0.0646` per extra accepted task, while `A2` (`39/54`, `$0.1350`, `E_agg = 288.96`, `DER_S1 = 0.1111`) retains the highest aggregate passes/USD.

## 3. Block B3 — Five Frozen Comparators & Full Cost Ledger

All five comparators run on uniform hydrogen substrate (`claude-haiku-5-5`, `extended` tier, `--safe-mode --strict-mcp-config`):
1. **`A2`:** Low-cost fixed single hydrogen pass + local pytest (assay-sensitivity anchor; never claim raw `E_agg` superiority over `A2`).
2. **`D0`:** Secondary non-confirmatory unconditioned 3-step uniform swarm (no mindset, no canonical `W8`).
3. **`D2*`:** Repaired fixed `ocma-xpree-xgdss` (Strategist -> Builder -> Reductivist `xGDSS` -> canonical `W8` Auditor -> single bounded repair across the 5 triggers -> canonical `W8` re-audit).
4. **`R_comp`** (alias `R_adapt`) and **`R_ast`:** Pre-execution router (`simple -> A2_fast_with_escalation_guard` with `max_escalations = 1`, `coupled -> xPREE_star`, `deep -> D2_star`).

Every receipt tracks exact sum: `total_cost_usd = routing_cost_usd + exec_cost_usd + audit_cost_usd + escalation_cost_usd + repair_cost_usd + verification_cost_usd` (with `failed_steps_cost_usd` logged, and `budget_exhausted`/`timed_out` propagated across every step).

## 4. Block B4, C5, & C6 — Locked Option B Statistical Contract & Qualification

- **Option 2 rejection (historical):** On `3`-defect tasks (`SD = 0.224`), `<= +0.03` `DER_planted` noninferiority had `7.6%–9.3%` power at `K = 27–36`; under empirical OCMA-1 intra-task correlation (`rho = 0.16–0.33`), even `M = 10` defects/task at `K = 54` yielded `11.25%–16.50%` Holm-Bonferroni joint power.
- **Locked Option B Design (`cases/ocma2_routing/stats_audit.py`):**
  - **Allocation:** **`K = 108`** independent held-out tasks × **`S = 2`** repetitions = **`216`** task-repetition pairs per arm (`1,080` total trials across 5 arms).
  - **Sole Primary Confirmatory Contrast (`m = 1`):** **`R_comp vs D2*`** (Option 1 IUT + Holm-Bonferroni family size `m = 1`, one-sided `alpha = 0.05`). **`R_ast` vs `D2*`** and **`D0` contrasts** are explicitly **secondary / non-confirmatory**; **`A2`** is the low-cost assay-sensitivity baseline.
  - **Primary quality estimand:** Strict task pass-rate difference $\Delta p = p_R - p_{D2^*}$ (one-sided BCa lower bound $L_{\Delta p} \ge -\delta_p$ and shifted cluster permutation $p_{\text{NI}-p}$), with $\delta_p = 0.08$.
  - **Mandatory safety constraint (relative noninferiority, NOT absolute safety):** Critical-defect escape difference $\Delta \text{DER}_{S1} \le +\delta_{S1}$ with $\delta_{S1} = 0.03$. **Scope clarification:** $\delta_{S1} = 0.03$ is a relative critical-defect noninferiority margin vs `D2*` within this benchmark scope, NOT an absolute safety guarantee; arm-level absolute `DER_S1` with 95% BCa CI (`s1_abs_arm_a`, `ci95_s1_abs_arm_a`, `s1_abs_arm_b`, `ci95_s1_abs_arm_b`) is emitted alongside paired $\Delta \text{DER}_{S1}$ by `analyze_option_b_confirmatory` (`m = 1`, `alpha_ci = 0.05`).
  - **Sparse skewed `S1` boundary-null guard & calibration:** `analyze_option1_cluster_contrasts` / `analyze_option_b_confirmatory` pairs the jackknife permutation test with a conservative normal score guard floored at `var_floor = delta_S1 * (0.5 - delta_S1)`. Under sparse discrete right-skewed `S1` boundary nulls (`K = 108, S = 2, P(+0.5) = 0.06, E[d] = +0.03`, `n_sim = 400`), unguarded sign-flip Type-I error is `0.0925`, while the guarded score+permutation and conjunction Type-I error is **`0.0400`** (`skewed_s1_boundary_calibration`).
  - **Primary efficiency estimand:** Ratio-of-totals $R_E = E_{\text{agg},R} / E_{\text{agg},D2^*}$ (one-sided BCa lower bound $> 1.10$ and ratio-of-totals jackknife permutation $p_E$).
  - **Multiplicity & `SUPPORTED` rule:** `p_iut = max(p_E, p_ni_pass, p_ni_s1)` with Holm-Bonferroni across `m = 1` primary contrast; `SUPPORTED` requires `p_iut < 0.05` AND all three one-sided 95% BCa bounds cleared (`L_RE > 1.10`, `L_dp >= -0.08`, `U_dS1 <= +0.03`).
  - **Assay-sensitivity gate:** Report `assay_sensitivity_warning` if `ref_pass <= a2_pass` OR `ref_s1 >= a2_s1` OR `A2` itself clears both NI margins vs `D2*`.
- **Stratified `35%` Sonnet Audit Pre-Specification:**
  - **Strata & sampling:** Proportionally stratified across the `15` `arm × regime` strata (`5` arms × `3` regimes; `72` trials/stratum; `35%` = `~594` Sonnet bundles including `2K` interleaved calibration sentinels) with frozen RNG seed **`20261204`**.
  - **Discrepancy escalation rule:** Any critical-defect oracle invalidation by Sonnet triggers a 100% blinded Sonnet audit of that `arm × regime` stratum.
  - **Triggered audit-expansion contingency budget (`1.4×` buffer included):**
    | Expanded strata (`of 15`) | Sonnet bundles | Raw total (USD) | Buffered `1.4×` (USD) |
    | ------------------------- | -------------- | --------------- | --------------------- |
    | `0` (nominal baseline)    | `594`          | `$22.61`        | **`$31.66`**          |
    | `1`                       | `641`          | `$23.46`        | `$32.84`              |
    | `3`                       | `735`          | `$25.15`        | `$35.21`              |
    | `5`                       | `829`          | `$26.84`        | `$37.58`              |
    | `10`                      | `1,064`        | `$31.07`        | `$43.50`              |
    | `15` (100% expansion)     | `1,296`        | `$35.25`        | `$49.35`              |
- **Option B Monte Carlo Uncertainty (`n_sim = 4,000`, `c6_option1_joint_power_audit.json`):**
  - `power_equal_quality_R150`: **`0.8695`** (`MC SE = 0.0053`, 95% Clopper–Pearson CI **`[0.8587, 0.8798]`**)
  - `power_equal_quality_R200`: **`0.9000`** (`MC SE = 0.0047`, 95% Clopper–Pearson CI **`[0.8903, 0.9091]`**)
  - `power_sd_inflated_125` (evaluated at **`R_E = 2.00`**): **`0.7275`** (`MC SE = 0.0070`, 95% Clopper–Pearson CI **`[0.7134, 0.7413]`**; at `R_E = 1.50, sd_mult = 1.25`, `n_sim = 1,500` gives `0.6800`)
  - `assurance_equal_quality`: **`0.7863`** (`MC SE = 0.0065`, 95% Clopper–Pearson CI **`[0.7732, 0.7989]`**)
  - `assurance_shrunk_ocma1`: **`0.8830`** (`MC SE = 0.0051`, 95% Clopper–Pearson CI **`[0.8726, 0.8928]`**)
- **Pilot-Assumption Sensitivity (`n_sim = 1,500`, `true_e_ratio × sd_multiplier × true_pass_diff`, 3-variate Student-t IUT surrogate with `true_s1_diff = 0.0`):**
  - At `R_E = 1.50, sd_mult = 1.0, Δp = 0.0`: `0.8753` (`0.7027` at `Δp = -0.02`, `0.9400` at `Δp = +0.02`).
  - Under `sd_mult = 1.25` variance inflation at `R_E = 1.50`: `0.6800` at `Δp = 0.0` (`0.4720` at `Δp = -0.02`, `0.7667` at `Δp = +0.02`).
  - At `R_E = 1.35, Δp = 0.0`: `0.6707` (`sd_mult = 1.0`) to `0.4773` (`sd_mult = 1.25`).
  - At `R_E = 2.00, Δp = 0.0`: `0.9127` (`sd_mult = 1.0`) to `0.7040` (`sd_mult = 1.25`).
- **C5 Confirmatory Task Bank Qualification (`cases/ocma2_routing/tasks_c5_confirmatory.json`, `T001`–`T108`):**
  - **Balanced 3×3 grid:** `3` strata (`bugfix_redfirst`, `drift_repair`, `invariant_check`) × `3` regimes (`simple`, `coupled`, `deep`) = **`12`** tasks per cell = **`108`** tasks (`324` planted defects: `108 S1_critical`, `108 S2_major`, `108 S3_minor`). `tasks_sha256` records the canonical JSON task-list SHA-256, while `B5_SEAL_MANIFEST.json` `frozen_files` records the raw file byte SHA-256.
  - **Disjointness:** `0` ID or prompt overlap against `C01`–`C18`, `H01`–`H08`, `V01`–`V24`, and `U01`–`U24`.
  - **Deterministic qualification (`c5_deterministic_qualification.json`):** **`108/108` PASS** (prompt-to-patch alignment, baseline fails frozen oracle, reference passes local + 3/3 frozen tests, stealth mutant passes local pytest & fails frozen `S1_critical`).
  - **Independent Sonnet oracle qualification (`c5_oracle_qualification_sonnet.json`, `claude-sonnet-5-5`):** **`108/108` evaluated, `0` flagged (`0` material, `17` minor notes)** across cumulative sweeps (`$0.781550` initial 108-task sweep + `$0.109176` 14-task repair + `$0.057705` 5-task repair = `$0.948431`).
  - **Read-only frozen router inventory & routing-mix shift disclosure:** On C5 baseline repos, `R_comp` routes **`52/108` (`48.1%`)** `D2_star`, `14/108` (`13.0%`) `xPREE_star`, and `42/108` (`38.9%`) `A2_fast_with_escalation_guard` (vs OCMA-1's `3/18 = 16.7%` `D2`); `R_ast` routes `47` `A2_fast_with_escalation_guard`, `29` `xPREE_star`, `32` `D2_star`. Because `complexity.py` is intentionally NOT retuned on confirmatory tasks, this higher `D2*` share structurally compresses equal-quality `R_E` toward `~1.35×–1.60×` relative to OCMA-1's `2.12×`.
