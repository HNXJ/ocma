# OCMA-3 Experiment C — Authentic Historical Corpus Report (2026-12-07)

- **Design reference:** `evidence/ocma3_escalation/exp_c_historical_corpus_design_2026-12-05.md`
- **Model substrate:** `claude-haiku-5-5` (`60` trials total: `30` `dev`, `30` `held_out`; `api_error=0`, `budget_exhausted=0`, `timed_out=3`)
- **Total spend:** `$0.7329` (`$0.732904` exact in `exp_c_historical_analysis.json`)
- **Eligible tasks (`10/11`):** `C01, C02, C03, C04, C05` (`dev`, `5/5`) and `C06, C07, C08, C10, C11` (`held_out`, `5/6`)
- **Excluded pre-flight (`1/11`):** `C09` (`EXCLUDED_PREFLIGHT` — `PREFLIGHT_MISMATCH`)

---

## 1. Pre-Flight Red-to-Green Corpus Verification

Every historical `(parent_sha, fix_sha)` pair was exported via `git archive` (git history stripped) and verified against four predicates: `local(parent)` passes, `hidden(parent)` fails, `local(fix)` passes, and `hidden(fix)` passes.

| ID | Repo | Split | Family | Eligible | Local(parent) | Hidden(parent) FAIL | Local(fix) | Hidden(fix) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `C01` | `jarness` | `dev` | `vcs_hygiene_path` | `True` | `True` | `True` | `True` | `True` |
| `C02` | `jarness` | `dev` | `parser_encoding` | `True` | `True` | `True` | `True` | `True` |
| `C03` | `ocma` | `dev` | `audit_schema_parity` | `True` | `True` | `True` | `True` | `True` |
| `C04` | `ocma` | `dev` | `audit_schema_parity` | `True` | `True` | `True` | `True` | `True` |
| `C05` | `ocma` | `dev` | `vcs_hygiene_path` | `True` | `True` | `True` | `True` | `True` |
| `C06` | `jaxfne` | `held_out` | `state_leak_ordering` | `True` | `True` | `True` | `True` | `True` |
| `C07` | `jaxfne` | `held_out` | `policy_refusal_precedence` | `True` | `True` | `True` | `True` | `True` |
| `C08` | `jnwb` | `held_out` | `policy_refusal_precedence` | `True` | `True` | `True` | `True` | `True` |
| `C09` | `jnwb` | `held_out` | `concurrency_ipc_port` | `False` | `True` | `False` | `True` | `True` |
| `C10` | `jomission` | `held_out` | `validator_type_guard` | `True` | `True` | `True` | `True` | `True` |
| `C11` | `jomission` | `held_out` | `parameterized_builder` | `True` | `True` | `True` | `True` | `True` |

*Pre-flight note:* `C09` (`jnwb`) was excluded pre-flight because `test_kernel_starts_when_another_process_holds_its_chosen_port` passed on `parent_sha` (`c52d64cb`) as well as `fix_sha` (`98b48ed0`), failing the `Hidden(parent) FAIL` predicate.

---

## 2. Results by Split & Arm — Full Pareto Vector $\mathbf{R} = (V, T, K, H, D)$ Before Scalarization

In all tables below, $V$ = `final_hidden_pass` count, $T$ = cumulative wall-clock seconds, $K$ = cumulative USD cost (`Tokens` shown alongside), $H$ = owner interventions (`0` across all automated trials), $D$ = residual hidden failures (`n - V`), and $\eta = V / K$ (`passes_per_usd`) is reported only after $\mathbf{R}$.

### Split: `dev` (`C01–C05`, `n=10` trials/arm)

| Arm | Trials | Pre Pass | Final Pass (`V`) | Pass Rate | Escape Rate | Escalated | Valid CE | Cost USD (`K`) | Tokens | Wall s (`T`) | Residual (`D`) | $\eta$ (`V/K`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `A2` | 10 | 6 | 6 | 0.6000 | 0.4000 | 0 | 0 | $0.1155 | 2478761 | 410.4 | 4 | 51.94 |
| `A2_verify` | 10 | 8 | 8 | 0.8000 | 0.2000 | 0 | 0 | $0.1261 | 2663423 | 493.4 | 2 | 63.42 |
| `E_cond_v2` | 10 | 7 | 7 | 0.7000 | 0.3000 | 4 | 0 | $0.2159 | 3960820 | 1501.9 | 3 | 32.42 |

### Split: `held_out` (`C06, C07, C08, C10, C11`, `n=10` trials/arm, frozen runner)

| Arm | Trials | Pre Pass | Final Pass (`V`) | Pass Rate | Escape Rate | Escalated | Valid CE | Cost USD (`K`) | Tokens | Wall s (`T`) | Residual (`D`) | $\eta$ (`V/K`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `A2` | 10 | 10 | 10 | 1.0000 | 0.0000 | 0 | 0 | $0.0667 | 1357538 | 775.2 | 0 | 149.97 |
| `A2_verify` | 10 | 9 | 9 | 0.9000 | 0.1000 | 0 | 0 | $0.0658 | 1253100 | 676.9 | 1 | 136.70 |
| `E_cond_v2` | 10 | 9 | 9 | 0.9000 | 0.1000 | 1 | 0 | $0.1428 | 2702169 | 1875.9 | 1 | 63.01 |

### Pooled (`all`, `n=20` trials/arm)

| Arm | Trials | Pre Pass | Final Pass (`V`) | Pass Rate | Escape Rate | Escalated | Valid CE | Cost USD (`K`) | Tokens | Wall s (`T`) | Residual (`D`) | $\eta$ (`V/K`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `A2` | 20 | 16 | 16 | 0.8000 | 0.2000 | 0 | 0 | $0.1822 | 3836299 | 1185.6 | 4 | 87.82 |
| `A2_verify` | 20 | 17 | 17 | 0.8500 | 0.1500 | 0 | 0 | $0.1920 | 3916523 | 1170.3 | 3 | 88.55 |
| `E_cond_v2` | 20 | 16 | 16 | 0.8000 | 0.2000 | 5 | 0 | $0.3587 | 6662989 | 3377.8 | 4 | 44.60 |

---

## 3. Falsifier Execution Telemetry, Sensitivity/Specificity, & Causal Repair

Across `20` `E_cond_v2` trials (`10` `dev`, `10` `held_out`):
- **Non-empty falsifier extraction (`falsifier_code_nonempty`):** `14/20` (`7/10` `dev`, `7/10` `held_out`). Of the `6` empty cases, `3` were `240s` timeouts on the falsifier step (`C04` seeds `0, 1`; `C11` seed `1`) and `3` left `test_falsify.py` absent (`C05` seed `1`, `C10` seed `1`, `C11` seed `0`).
- **Falsifier classification (`falsifier_status`):**
  - `INVALID_TEST`: `8/20` (`2/10` `dev`, `6/10` `held_out`).
  - `NO_COUNTEREXAMPLE`: `7/20` (`4/10` `dev`, `3/10` `held_out`).
  - `VALIDATED_COUNTEREXAMPLE`: `5/20` (`4/10` `dev`, `1/10` `held_out`).
- **Reference validation & false triggers:** All `5/5` `VALIDATED_COUNTEREXAMPLE` escalations (`C02` seeds `0, 1`, `C03` seeds `0, 1`, `C07` seed `0`) **failed** when executed against the authentic historical `fix_sha` (`falsifier_passes_reference=False`, `trigger_reason='bogus_counterexample'`). Thus:
  - **Reference-validated falsifier sensitivity ($\mathrm{TPR}_{\text{valid}}$):** `0/4` (`0.0000`) on the `4` `E_cond_v2` pre-repair hidden escapes (`C01` seed `0`, `C03` seeds `0, 1`, `C08` seed `0`).
  - **False escalation rate on pre-pass candidates:** `3/16` (`18.75%`; `C02` seeds `0, 1`, `C07` seed `0`), plus `2/4` bogus escalations on pre-fail candidates (`C03` seeds `0, 1`) = `5/20` (`25.0%`) total bogus escalations.
  - **Causal repair gain ($\Delta V = V_{\text{final}} - V_{\text{pre}}$):** **`0/20`** (`0` escapes rescued across both `dev` and `held_out`).
  - **Regressions reverted (`reverted_regression`):** `0/20` (`0` regressions).
  - **Local test gate:** `59/60` trials passed `pre_repair_local_ok` (the sole failure was `C08` `A2` seed `0`, which still passed `final_hidden_pass=True`); `20/20` `A2_verify` trials passed `pre_repair_local_ok` on the first pass (`0` `A2_verify` escalations).

---

## 4. Per-Task Breakdown (`C01–C11`, `2` seeds/arm)

| Task | Split | `A2` Pass | `A2_verify` Pass | `E_cond_v2` Pass | `E_cond_v2` Falsifier Outcomes (`seed 0`, `seed 1`) |
| --- | --- | ---: | ---: | ---: | --- |
| `C01` | `dev` | `0/2` | `2/2` | `1/2` | `INVALID_TEST`, `INVALID_TEST` |
| `C02` | `dev` | `2/2` | `2/2` | `2/2` | `bogus_counterexample`, `bogus_counterexample` |
| `C03` | `dev` | `0/2` | `0/2` | `0/2` | `bogus_counterexample`, `bogus_counterexample` |
| `C04` | `dev` | `2/2` | `2/2` | `2/2` | `NO_COUNTEREXAMPLE` (`timed_out`), `NO_COUNTEREXAMPLE` (`timed_out`) |
| `C05` | `dev` | `2/2` | `2/2` | `2/2` | `NO_COUNTEREXAMPLE`, `NO_COUNTEREXAMPLE` |
| `C06` | `held_out` | `2/2` | `2/2` | `2/2` | `INVALID_TEST`, `INVALID_TEST` |
| `C07` | `held_out` | `2/2` | `1/2` | `2/2` | `bogus_counterexample`, `INVALID_TEST` |
| `C08` | `held_out` | `2/2` | `2/2` | `1/2` | `INVALID_TEST`, `INVALID_TEST` |
| `C09` | `held_out` | `—` | `—` | `—` | `EXCLUDED_PREFLIGHT` |
| `C10` | `held_out` | `2/2` | `2/2` | `2/2` | `INVALID_TEST`, `NO_COUNTEREXAMPLE` |
| `C11` | `held_out` | `2/2` | `2/2` | `2/2` | `NO_COUNTEREXAMPLE`, `NO_COUNTEREXAMPLE` (`timed_out`) |

---

## 5. Economic Comparison vs Exp A/B & Scientific Disposition (Negative / Null Result)

- **Comparison to Exp A/B ($p^*_{\text{cond}}(\lambda=25) = 0.196$):** In Exp A/B (`exp_ab_mechanism_report_2026-12-05.md`), the adversarial falsifier achieved $\mathrm{TPR}_{\text{causal}} = 39/48$ (`0.8125`) and unconditional rescue $41/48$ (`0.8542`) on frozen synthetic defects (`C01–C20`), yielding a plug-in break-even defect prior $p^*_{\text{cond}}(25) = 0.196$. In **Experiment C**, even though the pooled `A2` defect escape rate was `0.2000` (`4/20`, right at $p^*$), `E_cond_v2` did **not** realize positive net $\mathrm{VOI}$ ($\Delta U_{25} < 0$):
  - `E_cond_v2` matched `A2` (`16/20`, `0.8000`) and trailed `A2_verify` (`17/20`, `0.8500`), while costing **`1.97x` USD** (`$0.3587` vs `$0.1822`) and **`2.85x` wall time** (`3377.8s` vs `1185.6s`).
  - **Root cause on authentic multi-file repos:** Unlike Exp A/B's single-module synthetic tasks with a compact `docs/spec.md`, authentic commits across `5` heterogeneous repositories require importing internal fixtures and subtle cross-module contracts (`8/20` `INVALID_TEST`, `5/20` bogus reference-failing counterexamples, `0/4` valid counterexamples on actual escapes).
- **Methodology transparency note:** During the initial `dev` run, a harness extraction defect (`res_f.get("text")` instead of `_run_step`'s `"result"` key) produced `0/10` non-empty falsifiers. That defect was caught on `dev` inspection, fixed and unit-tested (`test_e_cond_v2_extracts_falsifier_and_escalates`), `dev` was re-run cleanly (`7/10` non-empty falsifiers), and the runner was frozen prior to `held_out` execution.
- **Disposition:** **NEGATIVE / NULL GENERALIZATION RESULT (preserved verbatim).** On authentic historical bug-fix commits (`C01–C11`), `E_cond_v2`'s standalone adversarial falsifier did not improve verified pass rate over `A2` or `A2_verify` and incurred ~2x USD / ~2.85x wall-clock overhead. This directly motivates Experiment D's prospective design (`EXP_D_PROSPECTIVE_PROTOCOL_2026-12-07.md`) isolating fixed independent review (`B`) vs adaptive `PREE+GDSS` (`C`) on live repository tasks with full Pareto tracking.
