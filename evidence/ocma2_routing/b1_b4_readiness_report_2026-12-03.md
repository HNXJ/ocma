# OCMA-2 / G-5 Blocks B1–B4 Readiness Report (Awaiting B5 Owner Seal)

- **Date:** 2026-12-03
- **Baseline OCMA-1 SHA (untouched):** `f912d77760f33195fbde74d78eca41f93521cfd4`
- **Protocol:** [EVAL_PROTOCOL.md](../../formations/ocma-adaptive-routing/EVAL_PROTOCOL.md) (`PROPOSED / AWAITING_B5_OWNER_SEAL`)
- **Formation Spec:** [formations/ocma-adaptive-routing/README.md](../../formations/ocma-adaptive-routing/README.md)

## 1. Block B1 — Canonical `W8` Repair & Held-Out Calibration

- **Schema & triggers (`cases/ocma2_routing/w8_canonical.py`):** Exact 8 factors of `method/work_ontology.md`, discrete signed scale `{-1.0, -0.6, 0.0, +0.2, +0.6, +1.0, null}` via JSON Schema enum, host-computed `w8_mean`/`w8_min`/`score_100`, non-zero locator resolution, full `task["prompt"]` injection, and 4 separate repair triggers (`trigger_invalid_output`, `trigger_low_aggregate`, `trigger_critical_factor_veto`, `trigger_mandatory_gate_fail`).
- **Disjoint validation (`cases/ocma2_routing/sentinels_b1.py`, `cases/ocma2_routing/calibrate_w8.py`):**
  - Constructed `8` brand-new held-out calibration tasks (`H01`–`H08`) disjoint from OCMA-1 (`8/8` baselines fail, `8/8` references pass frozen tests, `8/8` stealth mutants pass local `tests/` while failing frozen tests).
  - Live calibration spent **`$0.0504`** on the final calibrated run (`$0.1065` cumulative B1 spend across pass-1 `$0.0561` + pass-2 `$0.0504`, well under `$2.00` cap) across `22` sentinels (`6` `dev_regression` + `16` `heldout_validation`):
    - **Dev regression (`6`):** `out_of_scale = 0`, `valid_schema_rate = 1.0000`, `specificity_valid = 0.6667` (`C01__VALID` flagged for `10**400` `OverflowError` before `isfinite`), `sensitivity_invalid_repair = 1.0000`, `w8_separation = +0.4800` (`0.7867` vs `0.3067`).
    - **Held-out validation (`16`):** `out_of_scale = 0`, `valid_schema_rate = 0.8125`, `specificity_valid = 0.7500` (`H02__VALID` and `H05__VALID` scored `0.84` and `0.92` on `W8` but tripped strict locator string parsing on `'cmd:git diff (src/edges.py, tests/test_hist.py)'` and `'git diff against baseline'`), `sensitivity_invalid_repair = 1.0000`, `sensitivity_invalid_verdict_revise = 1.0000`, **`pass_w8_mean = 0.9100` vs `fail_w8_mean = 0.3625` (`+0.5475` separation vs `+0.065` in OCMA-1)**.

## 2. Block B2 — Leak-Free Prospective Complexity Predictors

- Implemented strictly pre-execution extractor & deterministic classifier in `cases/ocma2_routing/complexity.py` reading ONLY `task["prompt"]` and baseline `repo_dir` AST/import graph (static anti-leakage tests verify zero outcome symbols).
- Baseline-only audit (`b2_prospective_audit.json`): `3/8` (`0.375`) exact match on `H01`–`H08` and `9/18` (`0.500`) on OCMA-1 baseline repos without threshold tuning against outcomes.

## 3. Block B3 — Deterministic Router (`R_adapt`), `D2*`, and Full Cost Accounting

- `cases/ocma2_routing/router.py` isolates `D2*` (canonical `W8` repair only) from `R_adapt` (prospective router + max `1` bounded escalation), sharing identical `claude-haiku-5-5` substrate, `extended` tier, and `--safe-mode --strict-mcp-config` isolation (`--audit-controls` `5/5` parity checks `true`).
- Every trial tracks all 7 cost buckets (`routing`, `exec`, `audit`, `escalation`, `repair`, `verification`, `failed_steps`).

## 4. Block B4 — Statistical Calibration & Held-Out Power Sizing

- Implemented paired task-cluster sign-flip permutation test + Holm-adjusted BCa CIs + quality-constrained verdict (`cases/ocma2_routing/stats_audit.py`, `b4_stats_power_audit.json`):
  - Sharp-null simulation (`400` runs, `k = 24`): `empirical_perm_type1_error = 0.0425` (nominal `0.05`), `empirical_bca_95_coverage = 0.9375`.
  - Empirical OCMA-1 `SD(DER_diff) = 0.224` (`M = 3` defects/task): `K = 27` (`324` trials, `~$15.01`) gives `82.09%` efficiency power (`1.25x`); `K = 36` (`432` trials, `~$20.01`) gives `92.38%` power. Increasing invariant density to `M = 10` orthogonal checks/task cuts `projected_m10_sd_der_diff` to `0.1227` (`k_noninf_m10_005_80pct = 54`; `62.43%` power at `K = 36`, `72.75%` at `K = 45` `~$25.01`), tested directly via one-sided shifted permutation `paired_cluster_noninferiority_test`.
- **Pre-B6 engineering fixes applied cleanly:** `_resolve_locator` splits multi-locators on `;` only (preserving `cmd:git diff (src.py, test.py)` parentheses) and accepts `git diff` prefixes; `router.py` captures builder/reductivist reports into `run_canonical_w8_audit(..., worker_report=...)` with matching `F3`/`F8` nullability.

## 5. B5 Owner Seal Decision Queue

Before authoring the disjoint held-out B6 task bank or spending B6 confirmatory funds:
1. Approve `K = 27` (est. `$15.01`), `K = 36` (est. `$20.01`), or `K = 45` (est. `$25.01`) balanced held-out tasks (multiples of 9).
2. Approve authoring **`M = 10` orthogonal invariants per held-out task** with margin `0.05` (or `K = 54` for `80%` noninferiority power under `paired_cluster_noninferiority_test`), rather than underpowered `M = 3` tasks.
3. Authorize exact B5 protocol SHA on `dev` after review.
