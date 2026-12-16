# OCMA-3 Mechanism Probe v6 (`K01`–`K08`, 2026-12-05)

- **Receipts:** `80` (`total_cost_usd=$0.8657`, `budget_stopped=False`, `api_error_stopped=False`)

## Per-Task Pass Rates

| Task | Stratum | A2 | A2_retry | A2_verify | A2_self_test | E_cond_v2 |
|---|---|---:|---:|---:|---:|---:|
| `K01_reactive_dag_glitch` | `hard_coupled` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| `K02_priority_preempt_sched` | `hard_coupled` | 1/2 | 2/2 | 1/2 | 1/2 | 2/2 |
| `K03_tiered_mvcc_kv` | `hard_coupled` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| `K04_laminar_csd_pipeline` | `hard_coupled` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| `K05_interval_lease_ledger` | `hard_coupled` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| `K06_versioned_acl_policy` | `hard_coupled` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| `K07_simple_slug_normalizer` | `simple_control` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| `K08_simple_ring_buffer` | `simple_control` | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |

## Aggregate Arm Comparison & Utility $U_\lambda = \bar{Q} - \lambda \bar{C}$

| Arm | Pass | Cost | $U_0$ | $U_{10}$ | $U_{25}$ | $U_{50}$ | Reverted |
|---|---:|---:|---:|---:|---:|---:|---:|
| `A2` | 15/16 (0.938) | $0.0998 | 0.9375 | 0.8751 | 0.7816 | 0.6257 | 0 |
| `A2_retry` | 16/16 (1.000) | $0.2013 | 1.0000 | 0.8742 | 0.6854 | 0.3708 | 0 |
| `A2_verify` | 15/16 (0.938) | $0.1052 | 0.9375 | 0.8717 | 0.7731 | 0.6086 | 0 |
| `A2_self_test` | 15/16 (0.938) | $0.2635 | 0.9375 | 0.7728 | 0.5258 | 0.1141 | 0 |
| `E_cond_v2` | 16/16 (1.000) | $0.1959 | 1.0000 | 0.8776 | 0.6939 | 0.3878 | 0 |

## `E_cond_v2` Causal & Falsifier Breakdown

- **Outcomes:** `causal_tp=0`, `incidental_tp=0`, `fn_missed=0`, `fp_escalated=0`, `tn_retained=16`
- **Transitions:** `rescues=0`, `regressions=0`
- **Falsifier quality:** `valid=0`, `bogus=0`, `invalid_filtered=0`
- **Cost ratios:** `unconditional_falsifier_cost_ratio=0.4396`, `false_esc_repair_cost_ratio=0.0000`, `total_pass_overhead_ratio=0.4396`

## Scientific Disposition

- **Assay sensitivity:** **FAIL** (`A2` = 15/16 = 0.9375, near ceiling; `K01`–`K08` 100–200 LOC synthetic tasks with explicit 4–6 clause `docs/spec.md` contracts do not separate formations).
- **Falsifier specificity (`E_cond_v2`):** **16/16 (100%)** (`fp_escalated=0`, `bogus=0`, `invalid_filtered=0`, eliminating Probe v5 W8's `4/8` false escalations) at `unconditional_falsifier_cost_ratio=0.4396` (`$0.0861 / $0.1959`).
- **Falsifier sensitivity, causal defect ID, repair effectiveness, and live regression prevention:** **UNESTIMABLE / UNTESTED** (`0/0` initial `E_cond_v2` failures; `causal_tp=0`, `incidental_tp=0`, `fn_missed=0`, `rescues=0`, `regressions=0`).
- **Organizational benefit:** Not established. `A2` (`$0.0998`, $U_{25}=0.7816$) and `A2_verify` (`$0.1052`, $U_{25}=0.7731$) outperform `E_cond_v2` (`$0.1959`, $U_{25}=0.6939$) on cost-adjusted decision utility; confirmatory OCMA-3 remains **BLOCKED**.
- **Next step:** Decouple mechanism qualification from task generation via **Experiments A & B** (frozen defective/correct implementations) and **Experiment C** (authentic historical tasks from JaxFNE, JNWB, Jomission, Jarness, and OCMA).
