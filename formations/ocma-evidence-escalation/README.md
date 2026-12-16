# OCMA-3 Evidence-Conditioned Escalation (`ocma-evidence-escalation`)

- **Status:** `PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE` (confirmatory `Exp D` / `D96` execution remains held pending Block P1–P4 checkpoints and exact-SHA Owner Seal; `Probe v6`, `Exp A/B`, and `Exp C` (`0/20` repairs) completed).
- **Preservation rule:** Preserves all OCMA-1 (`cases/ocma1_eval/`, `evidence/ocma1_eval/`, `formations/ocma-xpree-xgdss/`) and OCMA-2 (`cases/ocma2_routing/`, `evidence/ocma2_routing/`, `formations/ocma-adaptive-routing/`, `FALSIFIED_QUALITY`, original `0.7315` auditor specificity, `A2` assay-sensitivity warning) frozen artifacts and receipts untouched.
- **Confirmatory bank disjointness & 4-bank separation:** `Q24 v1` (`bank_q24.py`) preserves the saturated baseline; `Q24 v2` (`bank_q24_v2.py`) calibrates the 7 reasoning-difficulty axes + `simple_control` retention (`25%`); `Q24_qual` verifies informative difficulty on a fresh bank after freezing `grammar_v2.py`; confirmatory execution MUST run on a freshly generated, strictly disjoint `K`-task confirmatory bank from the frozen grammar (never reusing `Q01`–`Q24` or `Q24 v2`).

## 1. Central Hypothesis & Motivation

Confirmatory OCMA-2 (`b6_confirmatory_report_2026-12-04.md`) and its GDSS diagnostic campaign (`evidence/ocma2_routing/b6_gdss_diagnostics_2026-12-04.md`) established four empirical constraints:
1. **Assay saturation & cheap baseline performance:** `A2` (`1×` Haiku) achieved `184/216` (`85.19%`, `369.14 passes/USD`, `DER_S1=0.0787`), including `72/72` (`100%`) on `simple` tasks, empirically outperforming `D0` (`85.19%`, `126.93/USD`), `R_ast` (`85.19%`, `114.04/USD`), `R_comp` (`82.87%`, `100.58/USD`), and `D2*` (`84.26%`, `74.78/USD`) on point estimates (paired trial-level McNemar tests show no evidence of quality benefit from additional organization).
2. **Shallow local tests masked hidden defects:** `local_pytest_ok` was `216/216` (`100%`) in every arm while `14.81%–17.13%` of trials failed hidden acceptance (`l1_l2_pass == False`). Consequently, `R_comp`'s static guard (`local_pytest_ok` / `>2` files) fired `0/84` times.
3. **Unconditional multi-agent orchestration regressions:** Paired `(task_id, seed)` concordance showed `D2*` had `6` rescues and `8` regressions relative to `A2` (`McNemar p=0.7905`); `R_comp` had `3` rescues and `8` regressions (`p=0.2266`).
4. **Final post-repair (`aud2`) `W8` lacked discriminative validity:** Across `474` audited trials (`82` of which ran bounded repair before `aud2` overwrote `w8_validation`/`repair_triggers`, leaving `21` with residual `should_repair == True`), final post-repair `ROC-AUC(w8_mean -> l1_l2_pass) = 0.5932`, `w8_mean >= 0.6` yielded `specificity = 0.0104` (`1/96` failures caught), and residual `should_repair` caught `7/63` (`11.11%`) `S1_critical` escapes.

OCMA-3 tests the **evidence-conditioned escalation** utility hypothesis: additional organization should be invoked only when observable execution evidence $x$ indicates expected marginal quality benefit exceeds marginal cost:

$$U_{\mathrm{escalate}}(x) = \mathbb{E}[\Delta Q \mid x] - \lambda \mathbb{E}[\Delta C \mid x]$$

where scalar $Q_i \in \{0, 1\}$ is external strict acceptance (`l1_l2_pass`), $C_i$ is total resource cost (`cost_usd`), and $\lambda$ has units `passes per USD` (pre-registered $\lambda_0$ from prequalification plus sensitivity grid $\lambda \in \{0, 10, 25, 50\}$ passes/USD). Critical-defect rate `DER_S1` is enforced as a separate noninferiority safety constraint ($\Delta \mathrm{DER}_{S_1} \le +0.03$).

## 2. Deconfounded Four-Arm Comparator Suite

All four arms run on the **uniform hydrogen substrate (`claude-haiku-5-5`)** so `E_cond vs A2_verify` cleanly isolates organizational specialization from model-tier upgrades (cross-tier escalation per [decision_tiers.md](../../method/decision_tiers.md) is deferred to a separate future ablation). Pass 1 runs in an identical workspace (`src/` + baseline `tests/test_*.py`, blind to `verify/visible_checks.py`) across all four arms; `verify/visible_checks.py` is injected **only post-Pass-1**:

1. **`A2` (minimum-cost baseline):** Single-pass hydrogen worker (`1×`) + baseline local pytest.
2. **`A2_retry` (alias `A2_retry_k`, matched-budget retries):** Runs `k` (`k=2` frozen prospectively from prequalification, NEVER derived from confirmatory escalation spend) completely independent fresh-workspace `A2` passes with zero failure feedback between attempts; selects winning patch post-hoc via `verify/visible_checks.py` (tie-break: local pytest pass, lowest cost, then attempt index).
3. **`A2_verify` (verification-only comparator):** Pass-1 `A2` + post-Pass-1 `verify/visible_checks.py` deterministic verification; if checks fail, runs at most `max_repair_rounds = 1` single-worker repair without specialized organizational roles.
4. **`E_cond` (`ocma-evidence-escalation`):** Pass-1 `A2` + post-Pass-1 `verify/visible_checks.py` + pre-repair `W8` factor inspection; PASS with no verified evidence trigger exits at `1×`; FAIL / UNKNOWN / verified trigger runs targeted `Critique -> repair -> verify` (`max_repair_rounds = 1`).

## 3. Telemetry & Verification Separation Invariants

- **Strict verification separation:** Agent-visible checks (`tests/test_*.py`, `verify/visible_checks.py`) never import, copy, or leak hidden external acceptance (`tests/_frozen_*.py` + blinded v2 audit).
- **No telemetry overwriting:** Every trial logs `pre_repair_w8`, `post_repair_w8`, `pre_repair_triggers`, `post_repair_triggers`, `intermediate_patch_diff`, `final_patch_diff`, `pre_repair_local_ok`, `pre_repair_visible_verify_ok`, `post_repair_visible_verify_ok`, `pre_repair_hidden_pass` (evaluated offline from `intermediate_patch_diff`), `final_hidden_pass`, and additive `cost_ledger`.
- **Per-factor `W8` evaluation:** `F1..F8` are evaluated individually (pre- and post-repair ROC-AUC, precision/recall, null rate) rather than relying on aggregate `W8` as a standalone acceptance gate.
