# OCMA-3 Empirical Difficulty Mechanism Probe v5 (`N01`–`N06`, 2026-12-05)

- **Receipts:** `36` (`total_cost_usd=$0.9155`, `budget_stopped=False`, `api_error_stopped=False`)
- **Budget/Timeout Audit:** `all: budget_exhausted=1/36, timed_out=0/36` | `A2: budget_exhausted=0/12, timed_out=0/12`

## Per-Task Breakdown

| Task | Stratum | Files | LOC | A2 | A2_verify | E_cond | A2 Cost | E_cond Cost | BEx | TO | A2 Escaped | E_cond Escaped |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `N01_ledger_failover` | `bespoke_dense_spec` | 10 | 474 | 1/2 | 2/2 | 2/2 | $0.0330 | $0.1475 | 0 | 0 | `s0:['N01-D1']` | `-` |
| `N02_ephys_pipeline` | `bespoke_dense_spec` | 10 | 375 | 0/2 | 0/2 | 0/2 | $0.0211 | $0.0912 | 0 | 0 | `s0:['N02-D2']; s1:['N02-D2']` | `s1:['N02-D2']; s0:['N02-D2']` |
| `N03_query_vm` | `bespoke_dense_spec` | 10 | 477 | 2/2 | 2/2 | 2/2 | $0.0262 | $0.0481 | 0 | 0 | `-` | `-` |
| `N04_pluggy_hookbus` | `real_oss_scale` | 12 | 1585 | 2/2 | 2/2 | 2/2 | $0.0198 | $0.0963 | 0 | 0 | `-` | `-` |
| `N05_yaml_docser` | `real_oss_scale` | 15 | 4033 | 0/2 | 0/2 | 0/2 | $0.0320 | $0.1654 | 1 | 0 | `s0:['N05-D1']; s1:['N05-D1']` | `s0:['N05-D1']; s1:['N05-D1']` |
| `N06_packaging_verdep` | `real_oss_scale` | 20 | 10214 | 1/2 | 2/2 | 2/2 | $0.0251 | $0.0458 | 0 | 0 | `s1:['N06-D1', 'N06-D2', 'N06-D3']` | `-` |

## Per-Stratum Summary

### `bespoke_dense_spec`
- **`A2`:** `3/6` (`0.5000`), cost=`$0.0802`
- **`A2_verify`:** `4/6` (`0.6667`), cost=`$0.0894`
- **`E_cond`:** `4/6` (`0.6667`), cost=`$0.2868`
  - `E_cond` transitions: `pre_fail=2` (`vis_fail=0, silent_hidden_fail=2`), `rescues=0`, `regressions=0`, `critic_dismissed=0`, `reverted_regression=0`
  - `E_cond` triggers: `sensitivity=2/2 (1.0000)`, `specificity=2/4 (0.5000)`, `false_esc_cost_ratio=0.2731`

### `real_oss_scale`
- **`A2`:** `3/6` (`0.5000`), cost=`$0.0770`
- **`A2_verify`:** `4/6` (`0.6667`), cost=`$0.0745`
- **`E_cond`:** `4/6` (`0.6667`), cost=`$0.3075`
  - `E_cond` transitions: `pre_fail=2` (`vis_fail=0, silent_hidden_fail=2`), `rescues=0`, `regressions=0`, `critic_dismissed=1`, `reverted_regression=0`
  - `E_cond` triggers: `sensitivity=1/2 (0.5000)`, `specificity=2/4 (0.5000)`, `false_esc_cost_ratio=0.1622`

## Aggregate Summary

- **`A2`:** `6/12` (`0.5000`), cost=`$0.1572`
- **`A2_verify`:** `8/12` (`0.6667`), cost=`$0.1639`
- **`E_cond`:** `8/12` (`0.6667`), cost=`$0.5943`
  - `E_cond` transitions: `pre_fail=4` (`vis_fail=0, silent_hidden_fail=4`), `rescues=0`, `regressions=0`, `critic_dismissed=1`, `reverted_regression=0`
  - `E_cond` triggers: `sensitivity=3/4 (0.7500)`, `specificity=4/8 (0.5000)`, `false_esc_cost_ratio=0.2157`
