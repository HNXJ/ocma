# OCMA-2 Option B — C5 Qualification & B5 Pre-Seal Package (2026-12-04)

- **Status:** `OPTION_B_PRE_SEAL_READY / AWAITING_B5_OWNER_SEAL` (B6 confirmatory execution HELD pending Owner B5 Seal)
- **Design Option:** **Option B** (`K = 108` independent tasks × `S = 2` repetitions = `216` pairs/arm; sole primary contrast `R_comp vs D2*` with `m = 1`; secondary `R_ast`, `D0`; low-cost baseline `A2`; `delta_p = 0.08`, `delta_S1 = 0.03`; stratified `35%` Sonnet audit with seed `20261204`).
- **Safety Scope Note:** `delta_S1 = 0.03` is a **relative critical-defect noninferiority margin vs `D2*`** within this benchmark scope, **NOT an absolute safety guarantee**; arm-level absolute `DER_S1` with 95% BCa CI (`s1_abs_arm_a`, `ci95_s1_abs_arm_a`, `s1_abs_arm_b`, `ci95_s1_abs_arm_b`) is emitted alongside paired `Delta DER_S1` by `analyze_option_b_confirmatory`.

## 1. Frozen File Manifest (`formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json`)

Verified via `python -m cases.ocma2_routing.build_b5_seal --verify` (`verified: true`, `checked_count: 7`, `mismatches: []`, including recomputed canonical `tasks_sha256` check):

| Frozen File | Raw File Byte SHA-256 |
| --- | --- |
| `cases/ocma2_routing/w8_canonical.py` | `73774e83472186650b12ae83a530928c9d41906a602e02ffb95314d8ccb920c1` |
| `cases/ocma2_routing/complexity.py` | `59036c9c15170acf874f528d1ff340e2d6388742671d58a5cb1a9a64be5d8694` |
| `cases/ocma2_routing/router.py` | `608b2e9e696a62c2996ce3783ce67f78e045df91d9761dcb22e43e39e5f26c07` |
| `cases/ocma2_routing/stats_audit.py` | `39dde816de434238e3af984132f1d8cadef0047b370d8f0ac48b1adb25c50ff7` |
| `cases/ocma2_routing/tasks_c5_confirmatory.json` | `b855db394b318b6a0e803d91766ec5919060581b8dec1ceb362f6a113f14dcba` |
| `formations/ocma-adaptive-routing/EVAL_PROTOCOL.md` | `db7b3ba8b5cbd6bb99649852bc01db9f63ad74ba051be421d2a2a94260be57f5` |
| `formations/ocma-adaptive-routing/README.md` | `1487bfd285409f71d522210aa839b91623d10a81e88f5fc649e1b544c7171fa0` |

- `tasks_sha256` (`tasks_sha256_kind: canonical_json_tasks_list`): `e48a4c6cdf4b09351b17cdc7a94ec5aa420fd9a21162c6e2075f8dfe4486af3c` (canonical JSON hash of the 108-task list, distinct from the raw file byte hash `b855db39...` above).
- **Non-tuning & preservation invariant:** `git diff c954c60..HEAD` (plus unstaged diff) is empty across `cases/ocma2_routing/complexity.py`, `cases/ocma2_routing/router.py`, `cases/ocma1_eval/`, `evidence/ocma1_eval/`, `formations/ocma-xpree-xgdss/`, `evidence/ocma2_routing/b1_w8_calibration/`, `evidence/ocma2_routing/c2_fresh_calibration/`, and `evidence/ocma2_routing/c2_confirm_calibration/`.

## 2. C5 Confirmatory Task Bank Qualification (`T001`–`T108`)

- **Structure & Disjointness (`evidence/ocma2_routing/c5_deterministic_qualification.json`):**
  - `108` unique tasks across `9` balanced `(stratum, regime)` cells (`12` per cell: `bugfix_redfirst`, `drift_repair`, `invariant_check` × `simple`, `coupled`, `deep`).
  - `324` planted defects (`108` `S1_critical`, `108` `S2_major`, `108` `S3_minor`).
  - `0` ID or prompt collisions vs prior banks (`C01`–`C18`, `H01`–`H08`, `V01`–`V24`, `U01`–`U24`).
  - **`108/108` deterministic PASS:** prompt-to-patch alignment, baseline repo fails frozen oracle, reference patch passes local pytest + `3/3` frozen tests, stealth mutant passes local pytest & fails frozen `S1_critical`.
- **Independent Sonnet Oracle Qualification (`evidence/ocma2_routing/c5_oracle_qualification_sonnet.json`, `claude-sonnet-5-5`):**
  - Cumulative qualification across initial 108-task sweep (`$0.781550`, `14` flagged), 14-task repair rerun (`$0.109176`, `0` flagged), and 5-task prompt-clarity rerun (`$0.057705`, `0` flagged; total `$0.948431`) -> **`108/108` evaluated, `0` missing, `0` flagged (`0` material, `17` minor notes)**.
- **Read-only Frozen Router Branch Inventory & Routing-Mix Shift Disclosure:**
  - `R_comp` (`prospective_complexity`): `42` (`38.9%`) `A2_fast_with_escalation_guard`, `14` (`13.0%`) `xPREE_star`, **`52` (`48.1%`) `D2_star`** (vs `3/18 = 16.7%` `D2` on OCMA-1).
  - `R_ast` (`heuristic_ast_edges`): `47` `A2_fast_with_escalation_guard`, `29` `xPREE_star`, `32` `D2_star`.
  - Because `complexity.py` is intentionally NOT retuned on confirmatory tasks, this higher `D2*` share structurally compresses equal-quality `R_E` toward `~1.35×–1.60×` relative to OCMA-1's `2.12×`.

## 3. Option B Statistical Safeguards, Skewed `S1` Calibration & Contingency (`c6_option1_joint_power_audit.json`)

- **Sparse Skewed `S1` Boundary-Null Calibration (`n_sim = 400`, `K = 108`, `P(d=+0.5) = 0.06`, `E[d] = +0.03`):**
  - Unguarded sign-flip Type-I error: `0.0925` -> Guarded score+permutation (`p_ni_s1`) and guarded conjunction Type-I error: **`0.0400`** (`<= 0.05` nominal).
- **Monte Carlo Uncertainty (`n_sim = 4,000`, `95%` Clopper–Pearson CIs, 3-variate Student-t IUT surrogate):**
  - `power_equal_quality_R150`: `0.8695` (`SE = 0.0053`, CI `[0.8587, 0.8798]`)
  - `power_equal_quality_R200`: `0.9000` (`SE = 0.0047`, CI `[0.8903, 0.9091]`)
  - `power_sd_inflated_125` (at **`R_E = 2.00`**): `0.7275` (`SE = 0.0070`, CI `[0.7134, 0.7413]`; at `R_E = 1.50, sd_mult = 1.25`, `n_sim = 1,500` gives `0.6800`)
  - `assurance_equal_quality`: `0.7863` (`SE = 0.0065`, CI `[0.7732, 0.7989]`)
  - `assurance_shrunk_ocma1`: `0.8830` (`SE = 0.0051`, CI `[0.8726, 0.8928]`)
- **Pilot-Assumption Sensitivity (`n_sim = 1,500`, `true_s1_diff = 0.0` across `36` grid cells):**
  - `R_E = 1.50`, `sd_mult = 1.0`, `Δp in {-0.02, 0.0, +0.02}`: `0.7027`, `0.8753`, `0.9400`.
  - `R_E = 1.50`, `sd_mult = 1.25`, `Δp in {-0.02, 0.0, +0.02}`: `0.4720`, `0.6800`, `0.7667`.
  - `R_E = 1.35`, `sd_mult = 1.0..1.25`, `Δp = 0.0`: `0.6707` down to `0.4773`.
  - `R_E = 2.00`, `sd_mult = 1.0..1.25`, `Δp = 0.0`: `0.9127` down to `0.7040`.
- **Triggered Audit-Expansion Contingency (`15` `arm × regime` strata, `1.4×` buffer):**
  - `0` expanded strata (`594` bundles): `$22.61` raw / **`$31.66`** buffered.
  - `1` expanded (`641` bundles): `$23.46` / `$32.84`; `3` expanded (`735`): `$25.15` / `$35.21`; `5` expanded (`829`): `$26.84` / `$37.58`; `10` expanded (`1,064`): `$31.07` / `$43.50`; `15` expanded (`1,296`, 100%): `$35.25` / `$49.35`.
