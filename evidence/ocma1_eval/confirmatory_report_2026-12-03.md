# OCMA-1 Confirmatory Comparative Evaluation Report

- **Date:** 2026-12-03 (`confirmatory` campaign; `G-4`)
- **Prospective Seal SHA (`SEAL_SHA`):** `c4d6198c81fc39f9b496a3661eb0f34783e0c04e` (`c4d6198`, pushed to `origin/dev` before Trial 1; code & task seal at `33b16c0`)
- **Harness / Protocol:** [EVAL_PROTOCOL.md](../../formations/ocma-xpree-xgdss/EVAL_PROTOCOL.md) (`ocma-xpree-xgdss` v1, `jarness@4884101`)
- **Prior Pilots Preserved Unchanged (`PILOT_ONLY`, excluded from confirmatory inference):**
  - `pilot` (`evidence/ocma1_eval/pilot/`): `$12.4214` exec + `$0.4719` eval, `alpha_obs = 0.9467`.
  - `pilot_v2` (`evidence/ocma1_eval/pilot_v2/`): `$0.8479` exec + `$0.5457` eval (`$0.0000` overshoot), `alpha_obs = 0.5291`, `1.0` calibration specificity & stealth sensitivity.

## 1. Execution Integrity, Cost, and Preservation

- **Matrix & completeness:** `378 / 378` confirmatory trials executed across `18` sealed tasks (`C01`–`C18`: `6/6/6` across strata and `6/6/6` across `simple` / `coupled` / `deep` regimes) × `7` arms (`A1`, `A2`, `B`, `C`, `D0`, `D1`, `D2`) × `3` seeds (`0`, `1`, `2`). Zero dropped trials; `378` unique `(task_id, arm, seed)` receipts and `378` blinded bundles (`evidence/ocma1_eval/confirmatory/`).
- **Budget & overshoot:** `--max-budget-usd 1.50` per trial, `--max-campaign-usd 120.00`. Observed execution total `$12.704067` (sum of `cost_usd`, including `$0.619861` in automated repair calls) across `46,039,422` tokens and `18,308.41` s cumulative trial wall time. Total budget overshoot = **`$0.0000`** (`max_trial_overshoot_usd = $0.0000`, `max_step_overshoot_usd = $0.0000`). Owner interventions = `0`.
- **Single exhausted/timed-out trial (preserved verbatim):** `C13_inv_unit_scaling` (`arm=D2`, `seed=2`): passed frozen tests (`l1_l2_pass = true` raw, `0` escaped planted defects, `internal_W8_mean = 0.5`), hit wall timeout (`wall_s = 410.914`, `budget_exhausted = true`, `cost_usd = $0.0329`), so strict non-exhausted success counts `38 / 54` (`39 / 54` raw).
- **Blinded evaluation spend & completion:** Sonnet (`claude-sonnet-5-5`) completed `414 / 414` (`100%`) parses at `$7.378592` (`blinded_eval_sonnet.json`). Neon (`gemini-4-neon`) completed `413 / 414` (`99.76%`) parses; `1` active bundle (`eval_f91b7d41aa`, `C13_inv_unit_scaling D2 s2`) timed out after `180.0s` (`PARSE_ERROR`), on which Sonnet returned `ACCEPT` (`w8_mean = 0.75`, `w8_min = 0.2`) with `4` cited external defects (`1` `S2_major` on `sum()` vs `_lsum`, `3` `S3_minor`) while consensus `blinded_external_verdict` resolved to `REVISE` because Neon returned `PARSE_ERROR`. Combined campaign spend = **`$20.082659`** (`$12.704067` + `$7.378592`).

## 2. Primary Confirmatory Arm Summary (`n = 54` trials / `18` tasks per arm)

| Arm | Strict Pass (`raw`) | Exhausted | $E_{\text{agg}}$ (pass / \$) | $E_{\text{mean}}$ | $\text{DER}_{\text{planted}}$ ($S_1 / S_2 / S_3$) | Cost (USD) | Tokens | Wall (s) | Internal `W8` Miscal. | Blinded `REVISE` (on pass) |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| `A1` | 36/54 (`36`) | 0 | 13.0863 | 13.3257 | 0.1296 (`0.1000 / 0.2500 / 0.0000`) | 2.7510 | 1,183,886 | 739.76 | — | 19 (`1`) |
| `A2` | **39/54** (`39`) | 0 | **288.9574** | **315.1493** | 0.1235 (`0.1111 / 0.2083 / 0.0000`) | **0.1350** | 2,092,141 | **699.86** | — | **15** (`0`) |
| `B` | 38/54 (`38`) | 0 | 10.7554 | 10.9928 | 0.1173 (`0.0778 / 0.2500 / 0.0000`) | 3.5331 | 4,318,612 | 2,023.94 | 14/16 fails | 17 (`1`) |
| `C` | **39/54** (`39`) | 0 | 9.4686 | 9.4537 | **0.1049** (`0.0778 / 0.2083 / 0.0000`) | 4.1189 | 6,817,428 | 2,885.12 | 13/15 fails | **15** (`0`) |
| `D0` | 35/54 (`35`) | 0 | 84.1753 | 82.8422 | 0.1358 (`0.0778 / 0.3125 / 0.0000`) | 0.4158 | 6,671,496 | 2,123.25 | — | 20 (`1`) |
| `D1` | 35/54 (`35`) | 0 | 43.6700 | 44.4559 | 0.1852 (`0.0778 / 0.3333 / 0.2917`) | 0.8015 | 11,231,829 | 4,476.78 | 18/19 fails | 21 (`2`) |
| `D2` | 38/54 (`39`) | 1 | 40.0467 | 40.4726 | 0.1481 (`0.0556 / 0.2917 / 0.2083`) | 0.9489 | 13,724,030 | 5,359.68 | 13/15 raw fails | 18 (`2`) |

## 3. Confirmatory Holm-Bonferroni Contrasts (`K = 4`, `18` task clusters, `n_boot = 2000`, `seed = 0`)

Pre-specified superiority requires Holm-adjusted 95% CI strictly above $\delta_{\min,E} = 1.10$ for $E_{\text{agg}}$ ratio (or strictly below $-0.05$ for $\text{DER}_{\text{planted}}$ reduction).

| Contrast | Pair | $E_{\text{agg}}$ Ratio | Raw 95% CI | Holm 95% CI | $p_{\text{Holm},E}$ | $E_{\text{agg}}$ Verdict | $\Delta \text{DER}_{\text{planted}}$ | Holm 95% CI | $p_{\text{Holm},\text{DER}}$ | $\text{DER}$ Verdict |
| --- | --- | ---: | --- | --- | ---: | --- | ---: | --- | ---: | --- |
| `C1` | `D2 vs D0` | 0.4758 | [0.3718, 0.6369] | [0.3496, 0.7007] | 0.0000 | **`FALSIFIED`** | +0.0123 | [-0.0802, 0.1111] | 1.0000 | `INCONCLUSIVE` |
| `C2` | `D2 vs A2` | 0.1386 | [0.1109, 0.1770] | [0.1047, 0.1938] | 0.0000 | **`FALSIFIED`** | +0.0247 | [-0.0926, 0.1358] | 1.0000 | `INCONCLUSIVE` |
| `C3` | `D2 vs D1` | 0.9170 | [0.7636, 1.1210] | [0.7636, 1.1210] | 0.3700 | `INCONCLUSIVE` | -0.0370 | [-0.1111, 0.0247] | 0.8320 | `INCONCLUSIVE` |
| `C4` | `D2 vs C` | 4.2294 | [3.3767, 5.2430] | [3.2718, 5.4495] | 0.0000 | **`SUPPORTED`** | +0.0432 | [-0.0741, 0.1605] | 1.0000 | `INCONCLUSIVE` |

**Primary confirmatory finding:**
1. **`D2` vs heterogeneous Opus/Sonnet/Haiku `PREE+GDSS` (`C`) (`C4`):** **`SUPPORTED`** on cost efficiency ($E_{\text{agg}}$ ratio `4.2294×`, Holm 95% CI `[3.2718, 5.4495]`, $p_{\text{Holm}} = 0.0000$), achieving nearly identical strict pass rate (`38/54` strict, `39/54` raw vs `39/54`) at `$0.9489` vs `$4.1189` (`77.0%` cost reduction).
2. **`D2` vs single-agent Haiku (`A2`) and unconditioned uniform swarm (`D0`) (`C2`, `C1`):** **`FALSIFIED`** on $E_{\text{agg}}$ (`0.1386×`, Holm CI `[0.1047, 0.1938]`; `0.4758×`, Holm CI `[0.3496, 0.7007]`). Across the 18-task suite, full-matrix `D2` spends `7.03×` `A2` and `2.28×` `D0` without exceeding `A2`'s overall strict pass count (`38/54` vs `39/54`), while remaining `INCONCLUSIVE` on `DER_planted`.
3. **`D2` vs `D1` (`C3`):** `INCONCLUSIVE` overall (`e_ratio = 0.9170`, Holm CI `[0.7636, 1.1210]`; point `DER_planted` `0.1481` vs `0.1852`, $\Delta = -0.0370$, Holm CI `[-0.1111, 0.0247]`).

## 4. Exploratory Subgroups: Stratum and Complexity Regime (`6` tasks / `18` trials per cell)

*Pre-specified exploratory cuts (`excluded from confirmatory inference`); they localize where `D2`'s gains and coordination costs arise.*

### 4a. By Difficulty Regime (`simple` vs `coupled` vs `deep`)

| Arm | `simple` Pass ($E_{\text{agg}}$ / DER) | `coupled` Pass ($E_{\text{agg}}$ / DER) | `deep` Pass ($E_{\text{agg}}$ / DER) |
| --- | --- | --- | --- |
| `A1` | 15/18 (17.10 / 0.0556) | 6/18 (6.92 / 0.2222) | 15/18 (14.91 / 0.1111) |
| `A2` | **15/18** (**354.72** / 0.0556) | 8/18 (**190.86** / 0.2407) | 16/18 (**315.17** / 0.0741) |
| `B` | **15/18** (13.93 / 0.0556) | 6/18 (5.05 / 0.2593) | **17/18** (13.40 / 0.0370) |
| `C` | **15/18** (11.64 / 0.0556) | 8/18 (5.75 / 0.1852) | 16/18 (11.11 / 0.0741) |
| `D0` | **15/18** (114.79 / 0.0556) | 6/18 (47.49 / 0.2593) | 14/18 (88.17 / 0.0926) |
| `D1` | 8/18 (33.69 / 0.3333) | **12/18** (46.08 / **0.1481**) | 15/18 (49.41 / 0.0741) |
| `D2` | 10/18 (`11` raw, 33.90 / 0.2407) | 11/18 (36.63 / 0.1852) | **17/18** (48.07 / **0.0185**) |

Exploratory pattern: On `simple` single-module tasks, single-shot `A2` (`15/18`) and `D0` (`15/18`) outperform `D1` (`8/18`) and `D2` (`10/18` strict / `11/18` raw), where multi-agent handoff/planning friction introduces `S3_minor` / `S2_major` regressions (`DER = 0.2407` vs `0.0556`). Conversely, on `coupled` multi-module tasks, `D1` (`12/18`, `DER = 0.1481`) and `D2` (`11/18`, `DER = 0.1852`) outperform `A1`/`B`/`D0` (`6/18`) and `A2`/`C` (`8/18`); and on `deep` multi-invariant tasks, `D2` achieves the highest pass count (`17/18`, tied with `B`) and lowest planted defect escape (`DER = 0.0185` vs `0.0741` for `A2`/`C`/`D1` and `0.0926` for `D0`).

### 4b. By Task Stratum (`bugfix_redfirst`, `drift_repair`, `invariant_check`)

| Arm | `bugfix_redfirst` Pass ($E_{\text{agg}}$ / DER) | `drift_repair` Pass ($E_{\text{agg}}$ / DER) | `invariant_check` Pass ($E_{\text{agg}}$ / DER) |
| --- | --- | --- | --- |
| `A1` | 12/18 (12.22 / 0.1667) | 9/18 (10.63 / 0.1667) | 15/18 (16.26 / 0.0556) |
| `A2` | 13/18 (295.97 / 0.1296) | 9/18 (188.12 / 0.2222) | **17/18** (393.49 / **0.0185**) |
| `B` | **14/18** (11.71 / **0.0926**) | 9/18 (7.46 / 0.2037) | 15/18 (13.27 / 0.0556) |
| `C` | 13/18 (9.47 / 0.1296) | 11/18 (7.74 / **0.1296**) | 15/18 (11.32 / 0.0556) |
| `D0` | **14/18** (92.53 / **0.0926**) | 9/18 (68.47 / 0.2037) | 12/18 (90.19 / 0.1111) |
| `D1` | 8/18 (26.54 / 0.3704) | **12/18** (47.12 / **0.1296**) | 15/18 (61.13 / 0.0556) |
| `D2` | 11/18 (32.31 / 0.2407) | **12/18** (38.20 / 0.1667) | 15/18 (`16` raw, 50.98 / 0.0370) |

## 5. Internal `W8` Miscalibration, Inter-Rater Agreement, and 36-Sentinel Calibration

- **Internal `W8` telemetry & miscalibration (`--json-schema`):** All `216 / 216` trials in `W8`-gated arms (`54` each in `B`, `C`, `D1`, `D2`) populated numeric `internal_W8_mean`. However, **internal evaluator miscalibration remained pervasive on failed trials**: `14/16` in `B`, `13/15` in `C`, `18/19` in `D1`, and `13/15` raw L1/L2 fails in `D2` emitted internal `W8 >= 0.6` despite failing L1/L2 gates. Furthermore, Haiku internal auditors still emitted `0–10` scale values (`> 1.0`, e.g. `6.25–8.7`) in `36/54` (`D1`), `25/54` (`D2`), and `4/54` (`C`) trials vs `0/54` in Opus-reviewed `B` (consistent with `claude -p --json-schema` not hard-enforcing numeric `maximum: 1.0` across all Haiku generations).
- **Blinded external inter-rater agreement (`378` trial bundles, `3,024` factor units, `draws = 1000`, `seed = 0`):**
  - Interval Krippendorff's $\alpha_{\text{obs}} = \mathbf{0.7808}$ vs shuffle null 95th percentile $\alpha_{\text{null},95} = 0.2778$ (`exceeds_null_p95 = true`).
  - Blinded consensus `REVISE` on deterministic L1/L2 passes occurred on `7 / 260` strict passes (`1` `A1`, `0` `A2`, `1` `B`, `0` `C`, `1` `D0`, `2` `D1`, `2` `D2`), plus `1` on the exhausted raw L1/L2 pass `C13_inv_unit_scaling D2 s2` (`8 / 261` raw passes total, where Sonnet returned `ACCEPT` with `4` defects including `sum()` vs `_lsum` while Neon's `180.0s` `PARSE_ERROR`/`TIMEOUT` triggered consensus `REVISE`).
- **Blinded 36-sentinel calibration (`18` `VALID` reference patches + `18` `INVALID_STEALTH` mutants interleaved cleanly in the `414`-bundle queue):**
  - **Neon (`gemini-4-neon`):** `specificity_valid = 0.8889` (`16/18`), `sensitivity_invalid = 0.9444` (`17/18`), `defect_citation_rate_invalid = 0.9444` (`17/18`).
  - **Sonnet (`claude-sonnet-5-5`):** `specificity_valid = 0.8889` (`16/18`), `sensitivity_invalid = 0.8889` (`16/18`), `defect_citation_rate_invalid = 1.0000` (`18/18`).
  - **Consensus (`ACCEPT` iff both accept / `REVISE` if either revises):** `specificity_valid = 0.8333`, `sensitivity_invalid_either_revise = 1.0000` (`18/18`).
  - **Calibration Krippendorff's $\alpha$:** `288` units across `36` sentinels, $\alpha_{\text{obs}} = \mathbf{0.8568} > \alpha_{\text{null},95} = 0.5491$ (`exceeds_null_p95 = true`).

## 6. Artifact Pointers

- [receipts.jsonl](confirmatory/receipts.jsonl) (`378` confirmatory receipts at `seal_sha = c4d6198`)
- [analysis_summary.json](confirmatory/analysis_summary.json) (`n_boot = 2000`, `seed = 0`)
- [blinded_agreement.json](confirmatory/blinded_agreement.json) & [calibration_report.json](confirmatory/calibration_report.json)
- [blinded_eval_neon.json](confirmatory/blinded_eval_neon.json) & [blinded_eval_sonnet.json](confirmatory/blinded_eval_sonnet.json)
