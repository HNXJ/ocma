# OCMA-2 B6 Confirmatory Results Report (Option B, 2026-12-04)

- **Sealed SHA:** `878a845e43c2f5382313695669660818afd4b2ee` (`B5_SEAL_MANIFEST.json` verified `7/7`)
- **Completed Trials:** `1080 / 1080` (`incomplete_budget_stop=False`)
- **Sole Primary Contrast (`m = 1`):** `R_comp vs D2*` -> **`FALSIFIED_QUALITY`**
  - `E_ratio = 1.3451` (one-sided 95% BCa lower bound `1.2167`, `p_E = 0.0008`)
  - `Delta p = -0.0139` (one-sided 95% BCa lower bound `-0.0463` vs `-0.08`, `p_NI_pass = 0.0001`)
  - `Delta DER_S1 = 0.0139` (one-sided 95% upper `0.037` vs `+0.03`, `p_NI_S1 = 0.123024`; relative to `D2*`, NOT absolute safety)
  - Absolute `DER_S1` (cluster 95% BCa CI): `R_comp = 0.1111` (`[0.0602, 0.1759]`), `D2* = 0.0972` (`[0.0463, 0.1574]`)
  - `p_holm_iut = 0.123024`, `assay_sensitivity_warning = True`

## 1. Arm-Level Summary

| Arm | Passes | Pass Rate (95% CP CI) | Cost (USD) | Passes/USD | DER_S1 (95% CP CI) | DER_planted | Exhausted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `A2` | `184/216` | `0.8519` `[0.7973, 0.8964]` | `$0.4985` | `369.14` | `0.0787` `[0.0465, 0.123]` | `0.0509` | `0` |
| `D0` | `184/216` | `0.8519` `[0.7973, 0.8964]` | `$1.4496` | `126.93` | `0.0880` `[0.0538, 0.134]` | `0.0509` | `0` |
| `D2*` | `182/216` | `0.8426` `[0.787, 0.8885]` | `$2.4339` | `74.78` | `0.0972` `[0.0612, 0.1448]` | `0.0556` | `0` |
| `R_comp` | `179/216` | `0.8287` `[0.7717, 0.8764]` | `$1.7797` | `100.58` | `0.1111` `[0.0725, 0.1608]` | `0.0586` | `0` |
| `R_ast` | `184/216` | `0.8519` `[0.7973, 0.8964]` | `$1.6134` | `114.04` | `0.0926` `[0.0575, 0.1394]` | `0.0509` | `0` |

## 2. Secondary Contrasts (Non-Confirmatory)

- `R_ast vs D2*`: `SUPPORTED` (`E_ratio=1.5251` [lo `1.3481`], `Delta p=0.0093` [lo `-0.0185`], `Delta DER_S1=-0.0046` [hi `0.0215`], `p_iut=0.002432`, `p_holm_iut=0.007296`, `assay_warning=True`)
- `R_comp vs D0`: `FALSIFIED_QUALITY` (`E_ratio=0.7924` [lo `0.6996`], `Delta p=-0.0231` [lo `-0.0556`], `Delta DER_S1=0.0231` [hi `0.0475`], `p_iut=1.0`, `p_holm_iut=1.0`, `assay_warning=True`)
- `R_ast vs D0`: `FALSIFIED_QUALITY` (`E_ratio=0.8984` [lo `0.7873`], `Delta p=0.0` [lo `-0.0417`], `Delta DER_S1=0.0046` [hi `0.0324`], `p_iut=0.9991`, `p_holm_iut=1.0`, `assay_warning=True`)

## 3. Regime-Specific Strict Pass Rate & Passes/USD

- **simple:** `A2`: `72/72` (`603.6`/USD), `D0`: `72/72` (`178.1`/USD), `D2*`: `72/72` (`110.0`/USD), `R_comp`: `72/72` (`535.9`/USD), `R_ast`: `72/72` (`602.6`/USD)
- **coupled:** `A2`: `58/72` (`378.5`/USD), `D0`: `57/72` (`124.5`/USD), `D2*`: `55/72` (`73.1`/USD), `R_comp`: `56/72` (`89.7`/USD), `R_ast`: `59/72` (`114.1`/USD)
- **deep:** `A2`: `54/72` (`239.0`/USD), `D0`: `55/72` (`93.6`/USD), `D2*`: `55/72` (`53.5`/USD), `R_comp`: `51/72` (`49.9`/USD), `R_ast`: `53/72` (`54.2`/USD)

## 4. Stratum, Routing Outcomes, & Full Cost Ledger

- **bugfix_redfirst:** `A2`: `68/72` (`401.7`/USD), `D0`: `67/72` (`137.8`/USD), `D2*`: `67/72` (`79.7`/USD), `R_comp`: `67/72` (`106.6`/USD), `R_ast`: `68/72` (`116.2`/USD)
- **drift_repair:** `A2`: `66/72` (`477.3`/USD), `D0`: `68/72` (`162.9`/USD), `D2*`: `67/72` (`98.9`/USD), `R_comp`: `67/72` (`142.2`/USD), `R_ast`: `68/72` (`155.2`/USD)
- **invariant_check:** `A2`: `50/72` (`261.9`/USD), `D0`: `49/72` (`89.7`/USD), `D2*`: `48/72` (`52.4`/USD), `R_comp`: `45/72` (`66.2`/USD), `R_ast`: `48/72` (`81.3`/USD)

- **`R_comp` routing:** branches `{'A2_fast_with_escalation_guard': 84, 'D2_star': 104, 'xPREE_star': 28}`, escalated `{}`
- **`R_ast` routing:** branches `{'A2_fast_with_escalation_guard': 94, 'D2_star': 64, 'xPREE_star': 58}`, escalated `{'A2_fast_with_escalation_guard': 4}`

| Arm | Routing | Exec | Audit | Escalation | Repair | Verification | Failed-Subset | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `A2` | `$0.0000` | `$0.4985` | `$0.0000` | `$0.0000` | `$0.0000` | `$0.0000` | `$0.0000` | **`$0.4985`** |
| `D0` | `$0.0000` | `$1.4496` | `$0.0000` | `$0.0000` | `$0.0000` | `$0.0000` | `$0.0000` | **`$1.4496`** |
| `D2*` | `$0.0000` | `$1.7405` | `$0.5105` | `$0.0000` | `$0.0952` | `$0.0877` | `$0.0000` | **`$2.4339`** |
| `R_comp` | `$0.0000` | `$1.3147` | `$0.3424` | `$0.0000` | `$0.0638` | `$0.0589` | `$0.0000` | **`$1.7797`** |
| `R_ast` | `$0.0000` | `$1.1527` | `$0.3015` | `$0.0120` | `$0.0770` | `$0.0702` | `$0.0000` | **`$1.6134`** |

## 5. Blinded Sonnet Audit (`20261204`)

- Audited real trials: `758/1080` (initial `390`, expanded strata: `['A2::deep', 'D0::coupled', 'D0::deep', 'D2*::coupled', 'D2*::deep', 'R_ast::deep', 'R_comp::coupled', 'R_comp::deep']`)
- Sentinels: specificity `0.7315` `[0.6376, 0.8122]`, sensitivity `1.0` `[0.9664, 1.0]`, gate passed: `False`
- Discrepancies (`oracle_pass=True` & Sonnet `REVISE` w/ `S1_critical`, initial `390`-trial sample): `8/390` (`real_trial_oracle_sonnet_agreement = 0.7084` across all `758` audited trials)
- Total B6 spend: exec `$7.775077` + audit `$15.240094` = **`$23.015171`** (ceiling `$50.0`, `incomplete_audit_coverage=False`)

## 6. Limitations

- **Assay-sensitivity warning (`True`):** Single-pass `A2` (`184/216 = 0.8519`, `$0.4985`, `369.14/USD`, `DER_S1 = 0.0787`) matched or beat `D2*` (`182/216 = 0.8426`, `DER_S1 = 0.0972`) and `R_comp` (`179/216 = 0.8287`, `DER_S1 = 0.1111`) across the C5 bank, including on `coupled` and `deep` tasks.
- **Blinded Sonnet sentinel specificity (`0.7315 < 0.85`):** `b6_blinded_audit.py` sent `git_diff` without unchanged baseline files; on multi-file tasks where a named helper was already correct at baseline, Sonnet flagged the missing file in all `8/8` stored discrepancies (`observed`), and the overall `0.7315` valid-sentinel specificity drop is inferred to stem largely from this diff-only context (some strict-spec rejections also occurred). Primary strict pass and `S1_critical` endpoints come from the deterministic frozen test suite across `100%` of `1,080` trials.
- **OCMA-1 -> C5 routing-mix shift:** Frozen `R_comp` routed `52/108` (`48.1%`) C5 tasks to `D2*` (vs `16.7%` on OCMA-1), structurally compressing `E_ratio` to `1.3451`.
- **Relative safety margin scope:** `delta_S1 = 0.03` measures relative noninferiority vs `D2*`, not absolute safety; absolute `DER_S1` (`0.0787`–`0.1111`) is reported alongside paired `Delta DER_S1`.
