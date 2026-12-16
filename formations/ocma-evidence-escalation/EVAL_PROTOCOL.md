# OCMA-3 Evaluation Protocol (`ocma-evidence-escalation`)

- **Status:** `PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE` (confirmatory `Exp D` / `D96` held pending Owner Seal; `Probe v6`, `Exp A/B`, and `Exp C` completed).
- **Owner-seal requirement:** No confirmatory OCMA-3 trial may execute until all prequalification blocks (`P1`–`P4`) pass independent dual-critic checkpoints and the project owner issues an exact-SHA Owner Seal.
- **Confirmatory bank disjointness & 4-bank separation:** Never reuse development or qualification banks for downstream evaluation:
  1. `Q24 v1` (`bank_q24.py`): preserved saturated pilot baseline (`A2 = 48/48`);
  2. `Q24 v2` (`bank_q24_v2.py`): development/calibration bank for harder reasoning-difficulty mechanisms;
  3. `Q24_qual`: fresh qualification bank generated after freezing `grammar_v2.py` to verify informative difficulty (`A2 <= 0.70`);
  4. `Confirmatory`: strictly disjoint `K`-task bank executed only after Owner Seal.
- **Reasoning-difficulty axes & simple controls:** Hard tasks target 7 reasoning-difficulty axes (`causal_diagnosis`, `distributed_dependencies`, `specification_reasoning`, `scientific_reasoning`, `evidence_insufficiency`, `repair_interference`, `context_integration`), while retaining `6/24` (`25%`) `simple_control` tasks so escalation specificity on unnecessary organization is measured.
- **4-sentinel deterministic oracle check:** Every hard `v2` task validates `baseline`, `naive_local_fix` (passes baseline tests, fails hidden acceptance), `stealth_mutant` (passes baseline tests, fails `S1_critical`), and `reference_patch` (passes all). Note the two distinct baseline metrics: `baseline_local_tests_pass_hard` counts the `18` hard tasks whose unpatched baseline passes Pass-1 local smoke tests (`tests/test_*.py`), whereas `baseline_visible_checks_fail` counts all `24/24` tasks whose unpatched baseline fails post-Pass-1 external visible checks (`verify/visible_checks.py`).

## 1. Deconfounded Comparators & Primary Contrasts

- **Uniform substrate (`claude-haiku-5-5`) & Pass-1 blinding:** All four arms use `claude-haiku-5-5` with Pass 1 blind to `verify/visible_checks.py` (injected post-Pass-1). Both `A2_verify` and `E_cond` allow at most `max_repair_rounds = 1`.
- **`A2`:** Single-pass `1×` worker + baseline local pytest.
- **`A2_retry` (`A2_retry_k`):** `k` (`k=2` frozen prospectively from prequalification) independent fresh-workspace `A2` passes with zero failure feedback, selected post-hoc via `verify/visible_checks.py` (tie-break: local pytest pass, lowest cost, then attempt index).
- **`A2_verify`:** Pass-1 `A2` + post-Pass-1 `verify/visible_checks.py` + `<= 1` single-worker repair on failure (isolates verification from organizational specialization).
- **`E_cond`:** Pass-1 `A2` + post-Pass-1 `verify/visible_checks.py` + pre-repair evidence trigger -> PASS exits; FAIL/UNKNOWN/triggered runs targeted `Critique -> repair -> verify` (`<= 1` repair round).
- **Inference unit & primary family (`m = 2`, Holm-Bonferroni $\alpha = 0.05$):** Task-clustered inference (`K` independent task clusters averaging `S` seeds/task). Primary contrasts: (1) `E_cond vs A2_verify` and (2) `E_cond vs A2_retry`, each via IUT requiring (a) $\Delta U_{\lambda_0} > 0$ (where $U_{\lambda_0} = Q - \lambda_0 C$, $Q \in \{0,1\}$ = `l1_l2_pass`, $\lambda_0$ pre-registered in passes/USD; sensitivity grid $\lambda \in \{0, 10, 25, 50\}$) AND (b) $\Delta \mathrm{DER}_{S_1} \le +0.03$. `E_cond vs A2` is secondary baseline reference.

## 2. Anti-Selection-Bias & Telemetry Invariants

1. **Frozen task construction:** Freeze task grammar, strata, and sampling rules **before** evaluating `A2`. Treat `A2 pass rate <= 0.70` as an assay-design target for task difficulty; **never** selectively remove tasks that `A2` solves.
2. **Visible vs hidden acceptance separation:** Agent-visible verification (`tests/test_*.py`, `verify/visible_checks.py`) is strictly disjoint from hidden external acceptance (`tests/_frozen_*.py` + blinded full-context v2 audit).
3. **Separate pre- and post-repair receipts:** Never overwrite pre-repair `W8` or trigger outputs with post-repair audits. Preserve `pre_repair_w8`, `post_repair_w8`, `pre_repair_triggers`, `post_repair_triggers`, `intermediate_patch_diff`, `final_patch_diff`, `pre_repair_hidden_pass`, and `final_hidden_pass`.
4. **Individual `W8` factor analysis:** Evaluate each factor `F1..F8` individually rather than using aggregate `W8` as a standalone acceptance gate.

## 3. Quantitative Pre-Seal Qualification Gates

1. **Assay-sensitivity benchmark gate:** On the frozen fresh qualification bank (`Q24_qual`, preserving `Q01`–`Q24` `Q24 v1` as archived baseline), `A2` (`1×`) must not saturate the assay-sensitivity target (`<= 0.70` pass rate, with `>= 10` multi-file tasks containing untouched already-correct baseline helpers).
2. **Full-context blinded auditor v2 gate:** Using `V3_ARM_LEAK_RE`-clean bundles (`baseline_files` + `git_diff` + `diff_truncated`, rejecting `verify/` and `tests/_frozen_`) on fresh target-bank sentinels (`Q01`–`Q24` `Q24 v1` already passed; re-verified on `Q24 v2` / `Q24_qual` sentinels), achieve `specificity >= 0.85` AND `sensitivity >= 0.90` with `arm_leak_hits == 0` and full `24/24` coverage (reporting overall and untouched-helper subset with 95% Clopper–Pearson CIs).
3. **Quantitative escalation-trigger gate (defined prior to calibration; P3 `S = 2` seeds = `48` trials/arm):**
   - Trigger sensitivity `>= 0.70` (fraction of `pre_repair_hidden_pass == False` trials escalated);
   - Trigger specificity `>= 0.80` (fraction of `pre_repair_hidden_pass == True` trials NOT escalated);
   - False-escalation cost ratio `<= 0.20` (`(escalation + critique + repair + post-audit USD on pre_repair_hidden_pass == True) / total arm USD`);
   - Defect-introduction rate `<= 0.03` (`(# trials with pre_repair_hidden_pass == True and final_hidden_pass == False) / (# trials with pre_repair_hidden_pass == True)`; also report conditional rate among falsely escalated passes).
4. **Prospective statistical sizing & alternating critics:** Derive sample size `K × S`, meaningful margins (`delta_p`, `delta_S1`, $\lambda_0$), joint power, Type-I calibration, and total cost budget prospectively prior to Owner Seal. Alternate an adversarial methodological critic and an independent evidence evaluator at checkpoints.

## 4. Non-Claims

- Until prequalification passes and confirmatory execution completes under an exact-SHA Owner Seal, `ocma-evidence-escalation` makes **zero empirical claims** of superiority over `A2`, `A2_retry`, or `A2_verify`.
