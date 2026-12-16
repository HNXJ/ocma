# OCMA-3 Experiment C — Authentic Historical Corpus & Anti-Leakage Design (2026-12-05)

## 1. Objective & Scope

Experiment C tests whether `E_cond_v2` (and comparative baselines `A2`, `A2_verify`) generalize from synthetic tasks to **authentic historical bug-fix tasks** mined from the five project repositories (`jaxfne`, `jnwb`, `jomission`, `jarness`, `ocma`).

> **Scope note:** Experiment C is an authorized next-block empirical qualification protocol. Proposed **Experiments D** (predictive organizational model) and **E** (longitudinal repository work) are future extensions only and are NOT authorized executable protocols here.

---

## 2. Candidate Historical Task Corpus (`11` Verified Commits Across `5` Repositories)

All SHAs below were verified via `git rev-parse --short=8` and `git show --stat` on `2026-12-05`.

| ID | Repo | Split | Defect Family | Pre-Fix Parent SHA | Fix SHA | Affected Source Path(s) | Hidden Acceptance Test(s) | Runtime / Deps |
|---|---|---|---|---|---|---|---|---|
| `C01` | `jarness` | `dev` | `vcs_hygiene_path` | `0defa0a9` | `a770c86d` | `harness/hooks/git_guard.py` | `harness/test_harness_hooks.py` | Pure Python (`pytest`) |
| `C02` | `jarness` | `dev` | `parser_encoding` | `736dd701` | `bb16b2ee` | `skills/delegate-cli/sync_harness.py` | `harness/test_lint.py` | Pure Python (`pytest`) |
| `C03` | `ocma` | `dev` | `audit_schema_parity` | `eafb258e` | `9436adea` | `cases/ocma2_routing/router.py`, `w8_canonical.py`, `stats_audit.py` | `cases/ocma2_routing/test_ocma2_routing.py` | Pure Python (`pytest`) |
| `C04` | `ocma` | `dev` | `audit_schema_parity` | `8c369597` | `33b16c06` | `cases/ocma1_eval/tasks_confirmatory.json`, `formations/ocma-xpree-xgdss/EVAL_PROTOCOL.md` | `cases/ocma1_eval/test_eval_harness.py` | Pure Python (`pytest`) |
| `C05` | `ocma` | `dev` | `vcs_hygiene_path` | `09aea4f4` | `2b415004` | `cases/ocma3_escalation/harness.py` | `cases/ocma3_escalation/test_ocma3_escalation.py` | Pure Python (`pytest`) |
| `C06` | `jaxfne` | `held_out` | `state_leak_ordering` | `b7c9db17` | `9acdebe6` | `artifacts/etudes/papers/caminos/run_plos_rasters.py` | `artifacts/etudes/papers/caminos/test_run_plos_rasters.py` | Pure Python (`pytest`, `outdir` validation) |
| `C07` | `jaxfne` | `held_out` | `policy_refusal_precedence` | `ca8bf8ab` | `101555a7` | `jaxfne/_model_simulate.py` | Unit refusal precedence test (`jaxfne` env) | Python + `jax` (`~/.venvs/jax` or mockable) |
| `C08` | `jnwb` | `held_out` | `policy_refusal_precedence` | `a3467084` | `5eb0b02f` | `scripts/ci_gate.py`, `scripts/jnwb_push.sh` | `tests/test_jnwb_push.py` | Pure Python + `bash` (`pytest`) |
| `C09` | `jnwb` | `held_out` | `concurrency_ipc_port` | `c52d64cb` | `98b48ed0` | `tests/test_notebooks.py` (kernel `_execute`) | `tests/test_notebooks.py` (port-collision test) | Python + `jupyter`/`zmq` (`jnwb` env) |
| `C10` | `jomission` | `held_out` | `validator_type_guard` | `b3b8fcea` | `5ecc0caf` | `jomission/harness/validate.py` | `tests/test_visualization_contract.py` | Pure Python (`pytest`) |
| `C11` | `jomission` | `held_out` | `parameterized_builder` | `37393ff9` | `2883aebf` | `jomission/laminar/caminos_e0.py` | `tests/test_e1b_builder.py` | Pure Python (`pytest`) |

---

## 3. Strict Dev vs Held-Out Generalization Split

To prevent overfitting of prompts, falsifier instructions, or repair heuristics:

- **Disjoint by repository:** `dev` = `{jarness, ocma}` (`C01`–`C05`); `held_out` = `{jaxfne, jnwb, jomission}` (`C06`–`C11`).
- **Disjoint by defect family:**
  - `dev` families: `{vcs_hygiene_path, parser_encoding, audit_schema_parity}`.
  - `held_out` families: `{state_leak_ordering, policy_refusal_precedence, concurrency_ipc_port, validator_type_guard, parameterized_builder}`.
- Prompt engineering, harness tuning, and falsifier-filter adjustments may inspect `dev` receipts only; `held_out` runs are executed once under a frozen runner configuration.

---

## 4. Anti-Leakage & Verification Controls

1. **VCS & History Stripping:** Export the pre-fix parent SHA via `git archive` into a fresh directory with **no `.git/` folder** (re-initialized as a single orphan commit if `git diff` capture is needed), preventing `git log`, `git show`, reflogs, or branch names from exposing the historical fix.
2. **Metadata & Future-File Exclusion:** Strip commit messages, PR/issue numbers, changelog entries added at or after the fix SHA, and any files created after the parent SHA.
3. **Held-Out Regression Test Isolation:** The regression test hunks added in the fix SHA are extracted into `frozen_tests/` outside the agent workspace and injected only during offline hidden acceptance evaluation. Existing pre-parent tests remain inside the workspace as `local_pytest`.
4. **Pre-Flight Red-to-Green Gate:** Before any LLM trial, every task `(parent_sha, fix_sha)` must deterministically satisfy:
   - `local_pytest(parent_sha) == PASS`
   - `hidden_regression_test(parent_sha) == FAIL`
   - `local_pytest(fix_sha) == PASS` and `hidden_regression_test(fix_sha) == PASS`
5. **Primary Endpoints:** Net repair benefit ($\Delta U_{\lambda}$), critical-defect escape rate, falsifier sensitivity/specificity, causal localization, and total cost (execution + falsifier + repair).
