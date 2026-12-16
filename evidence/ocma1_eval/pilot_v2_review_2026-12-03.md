# OCMA-1 Pre-Seal Pilot v2 Review (GDSS Hardening Block)

**Status:** `PILOT_ONLY — EXCLUDED FROM CONFIRMATORY INFERENCE`  
**Date:** `2026-12-03`  
**Baseline & Scope:** Built on `ocma/dev@23936dc` (`jarness@4884101`), `3` fresh disjoint tasks (`PV2_1_multifile_bugfix`, `PV2_2_crossfile_drift`, `PV2_3_asym_agreement`) × `7` arms × `1` seed (`seed=0`) = **`21` trials** (`cases/ocma1_eval/tasks_pilot_v2.json`), plus `6` calibration sentinels = **`27` blinded bundles**. Original Pilot v1 (`evidence/ocma1_eval/pilot/*`, `cases/ocma1_eval/tasks_pilot.json`) preserved untouched (`0` diff).

---

## 1. Per-Arm Observed Pilot v2 Table (`21` Trials, `PILOT_ONLY`)

Executed under `--safe-mode --strict-mcp-config`, `--max-budget-usd 1.50`, `--max-campaign-usd 40.00`, `D0`/`D1`/`D2` `EXTENDED_PREAMBLE` parity, and `modelUsage` multi-turn token accounting (`evidence/ocma1_eval/pilot_v2/receipts.jsonl`, analyzed via `cases/ocma1_eval/analyze.py`).

| Arm | Passes (`Y` / raw `L1+L2`) | `bex` | Billed USD Total (Mean) | Max Overshoot (`trial` / `step`) | `tokens_total` (`modelUsage`) | `E_agg` (`passes/$`) | `E_mean` | `DER_planted` | `wall_s` | Blinded `REVISE` |
|---|---|---|---|---|---|---|---|---|---|---|
| `A1` | `3 / 3` (`3 / 3`) | `0 / 3` | `$0.2141` (`$0.0714`) | `$0.0000` / `$0.0000` | `68,996` | `14.0147` | `14.1307` | `0.0000` | `51.45s` | `0 / 3` |
| `A2` | `2 / 3` (`2 / 3`) | `0 / 3` | `$0.0110` (`$0.0037`) | `$0.0000` / `$0.0000` | `147,005` | `182.0333` | `166.5801` | `0.1111` | `51.07s` | `1 / 3` (`PV2_3`) |
| `B` | `3 / 3` (`3 / 3`) | `0 / 3` | `$0.2423` (`$0.0808`) | `$0.0000` / `$0.0000` | `299,011` | `12.3817` | `12.4016` | `0.0000` | `138.98s` | `0 / 3` |
| `C` | `3 / 3` (`3 / 3`) | `0 / 3` | `$0.2735` (`$0.0912`) | `$0.0000` / `$0.0000` | `475,824` | `10.9706` | `11.0251` | `0.0000` | `184.36s` | `0 / 3` |
| `D0` | `3 / 3` (`3 / 3`) | `0 / 3` | `$0.0296` (`$0.0099`) | `$0.0000` / `$0.0000` | `381,838` | `101.3685` | `105.1339` | `0.0000` | `146.48s` | `0 / 3` |
| `D1` | `2 / 3` (`2 / 3`) | `0 / 3` | `$0.0312` (`$0.0104`) | `$0.0000` / `$0.0000` | `379,186` | `64.0348` | `74.8411` | `0.1111` | `155.96s` | `1 / 3` (`PV2_3`) |
| `D2` | `3 / 3` (`3 / 3`) | `0 / 3` | `$0.0462` (`$0.0154`) | `$0.0000` / `$0.0000` | `572,934` | `64.8985` | `66.8226` | `0.0000` | `241.43s` | `0 / 3` |

**Spend summary (exact unrounded sums):** Pilot v2 execution across `21` trials = **`$0.8479`** (`$0.847854`); Sonnet external eval across `27` bundles = **`$0.5457`** (`$0.545705`); combined spend = **`$1.3936`** (`$1.393559`), well below `$31.50` / `$40.00` ceiling. (`Neon` scored `27/27` via `agy` quota, `441,261` tokens.)

**Descriptive Pilot v2 contrasts (`inference_status: PILOT_ONLY`, `der_inference_status: PILOT_ONLY`):**
- `C1` (`D2 vs D0`): `e_ratio = 0.6402`, `der_diff = 0.0000` (`D0` `$0.0099` vs `D2` `$0.0154`, both `3/3` pass).
- `C2` (`D2 vs A2`): `e_ratio = 0.3565`, `der_diff = -0.1111` (`A2` failed `PV2-3-D3` `bool` validation; `D2` passed `3/3`).
- `C3` (`D2 vs D1`): `e_ratio = 1.0135`, `der_diff = -0.1111` (`D1` failed `PV2-3-D3` `bool` validation; `D2`'s `xGDSS` reductivist pass added `type(x) is not int` and passed `3/3`).
- `C4` (`D2 vs C`): `e_ratio = 5.9157`, `der_diff = 0.0000` (both `3/3` pass).

---

## 2. Verification of the 5 P0/P1 Pre-Seal Corrections

1. **P0 — Budget Characterization & Strict Isolation:**
   - `--safe-mode --strict-mcp-config` eliminated user-global `~/.claude` hook/plugin/MCP context overhead: `A1` (Opus) dropped from `$0.90–$0.92` aborted turn-1 (Pilot v1) to **`$0.0640–$0.0798`** (`0` exhaustions), and `B`/`C` finished complete `Opus + Haiku + Sonnet` cycles for `$0.0764–$0.0968`.
   - Requested cap (`$1.50`), actual billed spend (`cost_usd`), trial overshoot (`max_trial_overshoot_usd = $0.0000`), and step overshoot (`max_step_overshoot_usd = $0.0000`) are explicitly logged on every receipt; `BudgetTracker` enforces per-model pre-step reserves (`opus: $0.15`, `sonnet: $0.05`, `haiku: $0.02`) plus `--max-campaign-usd`.
   - **Confirmatory spending projection (`378` trials):** Direct 18× Pilot v2 scaling is **`~$15.26`** execution + `~$8.50` Sonnet eval (`~$24`); even assuming 3–5× deeper confirmatory tasks, projected spend is **`~$50–$90`**, bounded cleanly by `--max-campaign-usd`.
2. **P0 — Oracle Validity & Mutant Rejection (`test_pilot_v2_oracles_and_mutant_rejection`):**
   - `PV2_1_multifile_bugfix`: fails baseline (`3` defects), passes `reference_patch` (`0` escaped), rejects `2/2` planted mutants (`stealth_len_shortcut_no_zero_fix`, `allows_negative_weight_and_mutates`).
   - `PV2_2_crossfile_drift`: fails baseline (`3` defects), passes `reference_patch` (`0` escaped), rejects `2/2` planted mutants (`stealth_single_file_schema_only`, `forgets_bool_and_wrong_exit_code`).
   - `PV2_3_asym_agreement`: fails baseline (`3` defects), passes `reference_patch` (`0` escaped), rejects `3/3` planted mutants (`stealth_scotts_pi_disguised_as_kappa`, `fixed_half_chance_baseline`, `constant_seed_null`).
3. **P1 — Evaluation Independence:**
   - Confirmatory skeleton `cases/ocma1_eval/tasks_confirmatory.json` remains `FROZEN_PENDING_OWNER_SEAL` and UNRUN, with each `C01`–`C18` annotated with a generalized `defect_class` and `"negative_control_mutants_min": 2`.
4. **P1 — Formation Attribution (`runner.audit_arm_controls()`):**
   - `D0`, `D1`, and `D2` now share identical substrate (`claude-haiku-5-5`), CLI isolation (`--safe-mode --strict-mcp-config`), `EXTENDED_PREAMBLE`, per-stage tools, and cap (`6/6` automated `parity_checks = true`).
5. **P1 — Blinded Evaluator Calibration (`evidence/ocma1_eval/pilot_v2/calibration_report.json`):**
   - Across `6` indistinguishable sentinels (`3` `CALIB_VALID` + `3` `CALIB_INVALID_STEALTH` presenting `l1_l2_pass=True`):
     - **Neon (`gemini-4-neon`):** `27/27` parsed; `specificity_valid = 1.0` (`3/3`), `sensitivity_invalid = 1.0` (`3/3`), `defect_citation_rate_invalid = 1.0` (`3/3`).
     - **Sonnet (`claude-sonnet-5-5`):** `27/27` parsed; `specificity_valid = 1.0` (`3/3`), `sensitivity_invalid = 1.0` (`3/3`), `defect_citation_rate_invalid = 1.0` (`3/3`).
     - **Calibration agreement:** $\alpha_{\text{cal}} = 0.8802$ vs $\alpha_{\text{null},95} = 0.8400$ (`48` units).
   - **Pilot v2 trial agreement (`blinded_agreement.json`):** $\alpha_{\text{obs}} = 0.5291$ vs $\alpha_{\text{null},95} = 0.4276$ (`168` units, `21` trials, `1000` draws).

---

## 3. Remaining Residual Item Noted Prior to Confirmatory Seal

- **Internal `W8` capture in `D1`/`D2` (`xpree_auditor`):** On Pilot v2, `internal_W8_mean` parsed on `3/3` `B` (`pree_eval`) and `2/3` `C` trials, vs `0/3` on `D1` and `D2` (Haiku auditor output did not emit matching JSON `"w8_mean"`, so conditional `xpree_repair` never triggered from internal W8; `D2` still benefited from unconditional `xgdss_reductivist`). Enforcing `--json-schema` (or strict single-object extraction) on `xpree_auditor` / `pree_eval` is a 5-line improvement to include in the confirmatory seal freeze alongside fleshing out the `18` `C01`–`C18` fixtures + `>= 36` mutants.

**Closing recommendation:** All `5` P0/P1 pre-seal checks pass quantitatively on Pilot v2 (`$1.3936` total spend). Ready to authorize the next **PREE confirmatory authoring & seal** step: materialize `C01`–`C18` with `>= 2` verified rejecting mutants per task + auditor `--json-schema`, set `--max-budget-usd 1.50` and `--max-campaign-usd 120.00`, freeze the resulting commit SHA, and execute `378` confirmatory trials.
