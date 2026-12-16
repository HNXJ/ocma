The numbers, CIs and costs I could check all match their sources. I'm accepting, with a few caveats below. I checked the three documents against the five evidence files, and against `c6_option1_joint_power_audit.json` on disk where your pasted C6 summary left rows out.

**Checks that match**
- **B4 calibration** (`b4_stats_power_audit.json` lines 1-30): the `K=36`, `n_sim=400` boundary-null run gives type-I error 0.06 and BCa coverage 0.9375, as the protocol states.
- **C2 v1** (`c2_fresh_calibration`): schema rate 0.9375, specificity 0.7917 `[0.5785, 0.9287]`, sensitivity 1.0 `[0.8575, 1.0]`, separation +0.5017 (0.7767 vs 0.275), cost $0.1134, and `meets_c2_gate: false`.
- **C2 confirm** (`c2_confirm_calibration`): schema rate 0.9583, specificity 0.875 `[0.6764, 0.9734]`, sensitivity 0.9583 `[0.7888, 0.9989]`, verdict-revise 1.0, separation +0.515 (0.78 vs 0.265), cost $0.1042, and `meets_c2_gate: true`.
- **Sonnet adjudication:** the cost of $0.0685 matches, as do the three verdicts. V15 is true/minor, and V19 and V20 are false/material with the untouched `norms.py` and `ecdf.py` defects described.
- **C3 pooled-74 accuracy and macro-F1:** all five policies match.
- **C4 on OCMA-1 (54 trials):** all four arms match. `R_comp` is 44/54, $0.519, `E_agg` 84.78 and `DER_S1` 0.0444. `R_ast` is 41/54 and $0.3252. `A2` is 39/54 and `D2` is 38/54. The ICER of $0.0646 is (0.5190−0.3252)/3, and the "3 extra passes" claim is 44−41.
- **C6 paired pilot:**
  - `decopied_independent_sds`, `paired_diff_icc` and `arm_pass_corr_r` match for both `R_comp` and `R_ast` vs `D2`.
  - `f_copied` matches at 0.1667 and 0.0556.
  - `pass_diff_icc` is 0.1869 and `s1_diff_icc` is 0.0 for `R_comp`.
- **C6 power rows** match the pasted summary for (63,3), (90,2), (108,2) at m=1 and (108,2) at m=2. This covers `P_eq`, `P_inf125`, assurance and both budgets.
- **Option A, (72,3):** this row isn't in your pasted summary, but it is in the file on disk. It matches on every figure:
  - `P_eq` is 0.7667 at R150 and 0.845 at R200.
  - Efficiency power is 0.8433, pass-NI is 0.8483, and S1 is 0.995.
  - `P_inf125` is 0.6417, assurance is 0.7283 and 0.8133, and the budgets are $47.28 and $29.59.
  - The $0.36 pre-check is 72 × $0.005.
- **`R_ast` at m=2, (108,2):** also in the file on disk, and it matches. R150 is 0.4467, R200 is 0.555, assurance is 0.55, and stratified cost is $31.66. The 65.50% at (108,3) and its $44.38 also match.

**Caveats (none is an error)**
1. Your pasted C6 summary was truncated. It has no (72,3) row, and it shows `R_ast_m2` as `null`. Option A and the `R_ast` numbers verify only against the JSON on disk, so make sure that file is the final artifact.
2. I did not verify these claims, because none of the provided sources covers them:
   - the OCMA-1 forensics in the README (4.23x, 0.1386x, 0.4758x, and the 65/216 scale drift);
   - the historical Option 2 power figures (7.6–9.3%, 11.25–16.50%, the `$30.01` figure);
   - the V15/V19/V20 "w8 = 0.52, min = −0.6" detail.
3. The headline of 84.5% power for Option A is the most favorable of the metrics, and the document does list the weaker ones. R150 power is 76.7%. Assurance is 72.8% (shrunk 81.3%). SD-inflated power is 64.2%. Keep those next to the headline when the owner chooses at the seal.
4. The confirm run passes the gate narrowly. Its 21/24 specificity has a lower CI bound of 0.676, well under the 0.85 gate, so the pass rests on the point estimate. The reports state the CI, but "C2 QUALIFIED" should not be read as stronger than that.

VERDICT: ACCEPT
