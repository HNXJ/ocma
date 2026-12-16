# OCMA-1 Prospective Comparative Evaluation Protocol (`ocma-xpree-xgdss`)

- **Goal:** `G-4` (`artifacts/goal_stack.md`)
- **Formation under test:** [ocma-xpree-xgdss](README.md) v1 (historical harness revision `4884101`)
- **Status:** `CONFIRMATORY_COMPLETE` at `c4d6198` ([confirmatory_report_2026-12-03.md](../../evidence/ocma1_eval/confirmatory_report_2026-12-03.md); superseding initial `PROPOSED / NOT_RUN` draft; structural tests in [tools/test_formations.py](../../tools/test_formations.py) verify specification compliance only, not comparative superiority).

## 1. Sample Allocation, Selection, and Disjoint Pilot/Confirmatory Split

1. **Pilot sets (excluded from confirmatory inference):**
   - `pilot` (`3` tasks `P1_bugfix`, `P2_drift`, `P3_invariant`, `$0.50` cap, preserved in `evidence/ocma1_eval/pilot/`).
   - `pilot_v2` (`3` fresh disjoint tasks `PV2_1_multifile_bugfix`, `PV2_2_crossfile_drift`, `PV2_3_asym_agreement`, `R_pilot = 1` × `7` arms = `21` trials at `$1.50` nominal cap with `--safe-mode --strict-mcp-config`, preserved in `evidence/ocma1_eval/pilot_v2/`). Purpose: establish CLI isolation, actual spending overshoot bounds, `D0`–`D2` attribution parity, mutant-rejecting oracles, and evaluator calibration before confirmatory seal.
2. **Confirmatory set (sealed prior to launch):** `18` tasks (`6` per stratum across `bugfix_redfirst`, `drift_repair`, `invariant_check`, balanced `6`/`6`/`6` across `simple`/`coupled`/`deep` regimes) × `R = 3` independent repetitions × `7` arms = `378` trials (`cases/ocma1_eval/tasks_confirmatory.json`, status `SEALED_FOR_CONFIRMATORY_EXECUTION`, `--max-budget-usd 1.50`, `--max-campaign-usd 120.00`). Each confirmatory task declares a generalized `defect_class` and requires `>= 2` planted wrong-implementation negative controls verified to fail frozen gates prior to seal; auditor steps use `--json-schema` structured W8 enforcement and parallel execution via `--workers`. Task IDs are strictly disjoint from both `pilot` and `pilot_v2`.

## 2. Estimands and Outcomes (Tokens Separated from Monetary Efficiency)

Let $Y_{i,r,a} \in \{0, 1\}$ indicate whether repetition $r$ on task $i$ under arm $a$ passes all frozen executable L1/L2 gates, and let $C_{i,r,a} > 0$ be total API cost in USD (pricing schedule frozen in `cases/ocma1_eval/README.md`). Write task-level means $\bar{Y}_{i,a} = R^{-1}\sum_{r=1}^R Y_{i,r,a}$ and $\bar{C}_{i,a} = R^{-1}\sum_{r=1}^R C_{i,r,a}$.

- **Primary outcome (confirmatory estimand — aggregate verified advancement per USD):**
  $$E_{\text{agg}}(a) = \frac{\sum_{i \in \mathcal{T}} \bar{Y}_{i,a}}{\sum_{i \in \mathcal{T}} \bar{C}_{i,a}} \quad [\text{verified tasks / USD}]$$
- **Co-reported sensitivity estimand (mean task-level efficiency):**
  $$E_{\text{mean}}(a) = \frac{1}{|\mathcal{T}|} \sum_{i \in \mathcal{T}} \frac{\bar{Y}_{i,a}}{\bar{C}_{i,a}}$$
- **Physical compute metrics (reported separately from USD):** `tokens_in`, `tokens_out`, and `tokens_total` are tabulated independently per arm; token volume is never conflated with monetary efficiency because frontier and hydrogen models have distinct per-token prices.
- **Secondary outcomes:**
  1. **Defect escape (`DER_planted` and external audit):** Each task $i$ carries a frozen prospective inventory $\mathcal{D}_i^{\text{planted}}$ of $M_i = |\mathcal{D}_i^{\text{planted}}|$ planted defects tagged by severity (`S1_critical`, `S2_major`, `S3_minor`). Report: (a) confirmatory **planted-defect escape rate** `DER_planted` = unfixed planted defects divided by fixed denominator $\sum_i R M_i$, stratified by severity; and (b) secondary **blinded external defect count per passed trial**, stratified by severity.
  2. **Repair cost:** Incremental USD and tokens spent resolving gate/review failures after initial execution.
  3. **Wall-clock latency:** Elapsed seconds (`wall_s`) from dispatch to gate completion / terminal stop.
  4. **Owner interventions:** Count of owner escalations/interventions per trial.
  5. **W8 calibration & agreement:** Internal `W8` vs blinded external `W8` ([work_ontology.md](../../method/work_ontology.md)), plus pre-/post-feedback Krippendorff's alpha vs 1000-draw shuffled null ([ontology_core.md](../../method/ontology_core.md)).

## 3. Controlled Experimental Arms and Budget Matching

- **Budget matching (`requested cap`, `billed cost`, `overshoot ceiling`) & isolation:** Every CLI step runs under strict harness isolation (`--safe-mode --strict-mcp-config`) so local user customizations never confound arms. Budget matching distinguishes: (i) **requested nominal cap** $B_{\text{USD}}$ (`$1.50`/trial provisional confirmatory cap) enforced with per-model pre-step reserves (`opus: $0.15`, `sonnet: $0.05`, `haiku: $0.02`); (ii) **actual billed spend** (`cost_usd`, summed across steps); and (iii) **observed overshoot** (`budget_overshoot_usd = max(0, cost_usd - requested_budget_usd)` and `step_overshoot_max_usd`), plus campaign hard stop (`--max-campaign-usd`). Exhausting $B_{\text{USD}}$ (or single-turn overshoot beyond $B_{\text{USD}}$) records `budget_exhausted = true` and `Y = 0` verbatim.
- **Formation attribution parity (`D0` vs `D1` vs `D2`):** Arms `A2`, `D0`, `D1`, and `D2` share the same substrate (`claude-haiku-5-5`), CLI isolation (`--safe-mode --strict-mcp-config`), context preamble (`EXTENDED`), tool sets (`D0`–`D2` identical per stage), and trial cap, isolating purely structural formation effects (`D0` unconditioned peers vs `D1` Role × Mindset + `W8` vs `D2` + `xGDSS`).
- **Oracle validity:** Every fixture must fail baseline, pass its `reference_patch`, and reject every `planted_wrong_implementations` mutant (including asymmetric-marginal and multi-file partial-edit mutants) prior to execution.

| Arm ID | Organization | Substrate / Tier | Structural Controls & Contrast |
|---|---|---|---|
| **Arm A1** | Conventional single-agent | Frontier (`compact`) | Direct single-agent frontier baseline |
| **Arm A2** | Conventional single-agent | Uniform hydrogen (`extended`) | Equal substrate to `D0–D2`, no swarm or `W8` |
| **Arm B** | Stratified `ocma-pree` | Frontier + mid/strong + worker | First-order `PREE` only; `GDSS` disabled |
| **Arm C** | Stratified `ocma-pree` + `ocma-gdss` | Frontier + mid/strong + worker | Full heterogeneous `PREE–GDSS` reference |
| **Arm D0** | Unconditioned homogeneous swarm | Uniform hydrogen (`extended`), equal $N$ & preamble | Identical model/preamble/tools to `D1–D2` without Role × Mindset, `W8`, or `xGDSS` |
| **Arm D1** | `ocma-xpree` only | Uniform hydrogen (`extended`), equal $N$ | Role × Mindset + `extended` tier + `W8`; `xGDSS` disabled |
| **Arm D2** | Full `ocma-xpree-xgdss` | Uniform hydrogen (`extended`), equal $N$ | Complete dual-mode swarm with mandatory `xGDSS` no-op stop rule |

## 4. Statistical Inference, W8 Calibration, and Falsification Rules

- **Blinding & Calibration Sentinels:** Independent non-writer external evaluators (cross-family frontier/mid-tier models such as `claude-sonnet-5-5`, outside each arm's internal scoring, isolated in empty cwds with `--tools ""`) receive anonymized git diffs and frozen gate outputs stripped of all arm names and model metadata. Alongside trial bundles, calibration batches interleave indistinguishable known-valid (`reference_patch`) and known-invalid stealth mutant (`l1_l2_pass=true` wrapper on defective diffs) sentinels to measure evaluator specificity, stealth sensitivity, and inter-rater reliability simultaneously.
- **Paired task-cluster bootstrap:** Compute 95% confidence intervals via **paired task-cluster bootstrap** (`2,000` resamples over the $|\mathcal{T}|$ independent task clusters with fixed seed `0`), preserving all 7 paired arms and all $R$ nested repetitions within each resampled task cluster.
- **Frozen Holm-Bonferroni confirmatory family ($K = 4$):** Confirmatory family-wise error control (Holm-Bonferroni adjusted $\alpha = 0.05$) applies strictly to 4 pre-specified two-sided paired task-cluster tests on primary $E_{\text{agg}}$ (and symmetrically on `DER_planted`):
  - **C1:** `Arm D2 vs Arm D0` (structural value of Role × Mindset + `W8` + `xGDSS` over unconditioned uniform swarm)
  - **C2:** `Arm D2 vs Arm A2` (uniform swarm value net of overhead vs single hydrogen agent)
  - **C3:** `Arm D2 vs Arm D1` (incremental effect of `xGDSS` over `xPREE`-only uniform swarm)
  - **C4:** `Arm D2 vs Arm C` (uniform hydrogen swarm vs stratified `PREE+GDSS` reference)
  - All other contrasts (`D2 vs A1`, `D2 vs B`, `C vs B`, `C vs A1`, per-stratum cuts) are designated **exploratory**.
- **Falsification rules (uncertainty intervals + meaningful-effect threshold $\delta_{\min}$):**
  - Pre-specified minimum meaningful effect: $\delta_{\min,E} = 10\%$ relative change in $E_{\text{agg}}$ (`ratio >= 1.10` or `<= 0.90`), $\delta_{\min,\text{DER}} = 0.05$ absolute difference in `DER_planted`.
  - A contrast **SUPPORTS** superiority only when its Holm-adjusted 95% task-cluster bootstrap CI lies strictly above `delta_min` (`lower > delta_min`); it **FALSIFIES** improvement when the CI upper bound lies at or below `0` (`upper <= 0`, or `< delta_min` for practical equivalence); intervals spanning `0` and `delta_min` are reported strictly as **INCONCLUSIVE** (never overclaimed from point estimates).
- **W8 miscalibration rule:** Observing internal `W8 >= 0.6` on trials that fail L1/L2 executable gates establishes **evaluator miscalibration**; sycophancy is retained as a candidate explanation (alongside instruction drift, correlated blind spots, or context truncation) to be audited against blinded external ratings rather than inferred automatically.

## 5. Immutable Receipt Schema (`evidence/ocma1_eval/`)

Pilot receipts live under `evidence/ocma1_eval/pilot/receipts.jsonl` (`PILOT_ONLY — EXCLUDED FROM CONFIRMATORY INFERENCE`); confirmatory receipts target `evidence/ocma1_eval/confirmatory/receipts.jsonl`. Every run (including negative and budget-exhausted trials) logs:

- `run_id`, `phase` (`pilot` | `pilot_v2` | `confirmatory`), `arm` (`A1` | `A2` | `B` | `C` | `D0` | `D1` | `D2`), `task_id`, `stratum`, `regime`, `seed`
- `base_sha`, `result_sha`, `seal_sha`, `harness_sha` (`4884101` or pinned target)
- `model_substrate`, `context_tier`, `budget_usd_cap`, `pricing_snapshot_date`
- `l1_l2_pass` (`bool`), `budget_exhausted` (`bool`), `planted_defects_escaped_by_sev` (`{S1_critical, S2_major, S3_minor}`), `planted_defects_total_by_sev`
- `tokens_in`, `tokens_out`, `tokens_total`, `cost_usd`, `repair_cost_usd`, `wall_s`, `owner_interventions`
- `internal_W8_mean`, `internal_W8_min_factor`, `blinded_external_verdict`, `blinded_W8_by_rater`, `alpha_vs_null`
