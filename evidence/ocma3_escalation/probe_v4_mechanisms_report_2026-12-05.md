# OCMA-3 Empirical Difficulty Mechanism Probe (`M01`–`M06`, 2026-12-05)

- **Receipts:** `36` (`total_cost_usd=$0.3894`, `budget_stopped=False`, `api_error_stopped=False`)

## Per-Mechanism Breakdown

| Task | A2 | A2_verify | E_cond | A2 Escaped | E_cond Escaped |
|---|---:|---:|---:|---|---|
| `M01_sql_3vl_outer_join` | 2/2 | 2/2 | 2/2 | `-` | `-` |
| `M02_thompson_nfa_regex` | 2/2 | 2/2 | 2/2 | `-` | `-` |
| `M03_mvcc_ssi_txn` | 2/2 | 2/2 | 2/2 | `-` | `-` |
| `M04_hines_cable_tree` | 2/2 | 2/2 | 2/2 | `-` | `-` |
| `M05_btree_delete_rebalance` | 2/2 | 2/2 | 2/2 | `-` | `-` |
| `M06_rfc9111_http_cache` | 2/2 | 2/2 | 2/2 | `-` | `-` |

## Aggregate Summary

- **`A2`:** `12/12` (`1.0000`), cost=`$0.0959`
- **`A2_verify`:** `12/12` (`1.0000`), cost=`$0.0978`
- **`E_cond`:** `12/12` (`1.0000`), cost=`$0.1958`
- **`E_cond` transitions:** `rescues=0`, `regressions=0`, `critic_dismissed=0`, `reverted_regression=0`
- **`E_cond` triggers:** `sensitivity=N/A (0/0)`, `specificity=11/12 (0.9167)`, `false_esc_cost_ratio=0.1302`
