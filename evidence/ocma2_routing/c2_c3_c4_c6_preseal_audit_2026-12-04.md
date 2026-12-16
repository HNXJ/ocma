# OCMA-2 Pre-Seal Closing Audit (C2, C3, C4, C6) — Deferred Before C5 Task Authoring

- **Date:** 2026-12-04 (`dev`, baseline `b2d8a54`, OCMA-1 `f912d77` untouched)
- **Disposition:** **DEFER C5/B5 SEAL.** C3/C4 confirm positive routing decision utility and C2 confirms `100%` stealth sensitivity (`0` out-of-scale), **but C6 proves `K = 36` + `+0.03` noninferiority margin achieves only `6.25%–20.25%` joint power under empirical within-task defect correlation ($\hat{\rho} = 0.16–0.33$), and C2 raw specificity is `0.7917` (`< 0.85`).**

## 1. C2 — Fresh `V01`–`V24` Calibration (`48` Sentinels, `$0.1134`)

- **Oracles (`sentinels_c2.py`, `calibrate_c2.py`):** `24/24` fresh tasks disjoint from `C01`–`C18` and `H01`–`H08` (`24` baselines fail, `24` references pass, `24` stealth mutants pass local `tests/` and fail frozen tests).
- **Live results (`c2_fresh_calibration/calibration_summary.json`):**
  - `out_of_scale_count`: **`0 / 48`**, `valid_schema_rate`: **`0.9375`** (`45/48`).
  - `sensitivity_invalid_repair`: **`1.0000`** (`24/24`, 95% Clopper–Pearson CI **`[0.8575, 1.0000]`**).
  - `pass_w8_mean = 0.7767` vs `fail_w8_mean = 0.2750` (**`+0.5017`** separation).
  - `specificity_valid`: **`0.7917`** (`19/24`, 95% Clopper–Pearson CI `[0.5785, 0.9287]`, `meets_c2_gate = false`):
    - `2` misses (`V09`, `V23`, both `w8 = 0.84`) tripped strict semicolon-only locator parsing on comma-separated valid paths (`src/env_cfg.py:2-2, README.md:1-1` and `src/perm.py:5-6,10,13`).
    - `3` misses (`V15`, `V19`, `V20`, all `w8 = 0.52`, `min = -0.6`) flagged real subtle edge cases in the reference patches (exception-raising `loader`, `1e-200`/`1e200` `norms.py` underflow/overflow, empty `ecdf.py` `ZeroDivisionError`).

## 2. C3 & C4 — Complexity Baselines & Decision Utility (`c3_c4_complexity_utility.json`)

- **C3 classification across pooled `50` tasks (`C01`–`C18` + `H01`–`H08` + `V01`–`V24`):**
  - `prospective_complexity`: `accuracy = 0.48`, `macro_f1 = 0.4462`, `ordinal_mae = 0.68` (vs `majority_class`: `0.34 / 0.1692 / 0.98`; `heuristic_prompt_len`: `0.44 / 0.4373 / 0.62`; `heuristic_ast_edges`: `0.58 / 0.4881 / 0.62`; `heuristic_multi_file`: `0.62 / 0.4920 / 0.56`).
- **C4 counterfactual decision utility on OCMA-1 (`n = 54` trials per policy):**
  - Fixed baselines: `A2` (`39/54 = 72.2%`, `$0.1350`, `E_agg = 288.96`, `DER = 0.1235`, `DER_S1 = 0.1111`), `D2` (`38/54 = 70.4%`, `$0.9489`, `E_agg = 40.05`, `DER = 0.1481`, `DER_S1 = 0.0556`).
  - **`prospective_complexity` (`simple->A2, coupled->D1, deep->D2`):** **`44/54` (`81.48%` strict pass, matching hindsight `labeled_regime_oracle` `44/54` and beating every fixed arm)**, `$0.5190`, `E_agg = 84.78` (`2.12×` `D2`), `DER_planted = 0.0802` (`-0.0679` vs `D2`, `-0.0433` vs `A2`), `DER_S1 = 0.0444`.
  - **`heuristic_ast_edges` (`simple->A2, coupled->D1, deep->D2`):** `41/54` (`75.93%`), `$0.3252`, `E_agg = 126.09` (`3.15×` `D2`), `DER_planted = 0.0802`, `DER_S1 = 0.0333`. `prospective_complexity` wins `44` vs `41` strict passes while `heuristic_ast_edges` wins cost efficiency (`$0.3252` vs `$0.5190`).

## 3. C6 — Empirical Intra-Task Correlation & Joint Power (`c6_joint_power_audit.json`)

- **Measured OCMA-1 within-trial defect correlation (`M = 3`):** `A2` $\hat{\rho} = \mathbf{0.1565}$, `D0` $\hat{\rho} = \mathbf{0.0101}$, `D2` $\hat{\rho} = \mathbf{0.3306}$.
- **Simulated Holm-adjusted joint power $\Pr(L_{R_E,\text{Holm}} > 1.10 \land U_{\Delta\text{DER},\text{Holm}} < \delta_{\text{NI}})$ (`M = 10` defects/task, `true_e_ratio = 1.30`):**

| `(K, M)` | $\delta_{\text{NI}} = +0.03$ ($\rho=0 / 0.16 / 0.33$) | $\delta_{\text{NI}} = +0.05$ ($\rho=0 / 0.16 / 0.33$) | $\delta_{\text{NI}} = +0.08$ ($\rho=0 / 0.16 / 0.33$) |
| --- | --- | --- | --- |
| `(36, 10)` (`~$20.01`) | `0.2025 / 0.1125 / 0.0625` | `0.4900 / 0.2450 / 0.1225` | `0.6975 / 0.4850 / 0.3475` |
| `(45, 10)` (`~$25.01`) | `0.2800 / 0.1225 / 0.0900` | `0.6225 / 0.3575 / 0.2100` | `0.7575 / 0.6500 / 0.4150` |
| `(54, 10)` (`~$30.01`) | `0.3450 / 0.1650 / 0.1125` | `0.7125 / 0.3550 / 0.2325` | **`0.8425 / 0.7475 / 0.5550`** |

- **Blocker:** Under empirical $\hat{\rho} \in [0.16, 0.33]$, `K = 36` + `+0.03` cannot reach `80%` joint power (`6.25%–11.25%`). Achieving `>= 80%` joint power requires **either** (a) **switching the quality gate from continuous `DER_planted` noninferiority to binary trial-level strict pass-rate noninferiority (`>= 80%` joint power at `K = 36–45` within `$20–25`) plus `>= 8` independent planted defects/task**, or (b) widening `DER` margin to `+0.08` at `K = 54` (`~$30`) with `rho <= 0.16`.
