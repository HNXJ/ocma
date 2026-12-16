# OCMA-2 Complexity-Adaptive Swarm Routing (`ocma-adaptive-routing`)

- **Goal:** `G-5` (`artifacts/goal_stack.md`)
- **Status:** `OPTION_B_PRE_SEAL_READY` (`AWAITING_B5_OWNER_SEAL`; B1–B4, C5 `108`-task bank, & Option B safeguards complete; held-out B6 confirmatory execution gated on **B5 Owner Seal**)
- **Preservation rule:** Preserves all OCMA-1 fixtures, receipts, and conclusions (`cases/ocma1_eval/`, `evidence/ocma1_eval/`, `formations/ocma-xpree-xgdss/`) completely unchanged.

## 1. Scientific Rationale & Hypothesis

Confirmatory OCMA-1 (`c4d6198`) established that unconditional `ocma-xpree-xgdss` (`D2`) outperforms stratified `PREE+GDSS` (`C`) on efficiency (`4.23x`), yet is falsified overall against single-agent Haiku (`A2`, `0.1386x`) and unconditioned swarm (`D0`, `0.4758x`). Forensic diagnosis of OCMA-1 separated two distinct questions:
1. **Implementation repair (`D2*`):** OCMA-1's internal `W8` schema allowed unbounded floats (`0–10` scale drift in `65/216` trials), omitted `task["prompt"]` from internal auditors, and missed low-score repair triggers.
2. **Architectural routing hypothesis (`R_comp`, alias `R_adapt`, and `R_ast`):** Complexity-adaptive orchestration with calibrated canonical `W8` auditing and single bounded escalation achieves quality-constrained efficiency gains over repaired uniform `D2*` on held-out tasks (with `D0` as secondary unconditioned swarm reference and `A2` as low-cost fixed baseline).

## 2. Canonical `W8` Ontology & Host Aggregation

Both `D2*` and `R_adapt` enforce the exact canonical 8 factors of [work_ontology.md](../../method/work_ontology.md) and signed scale of [ontology_core.md](../../method/ontology_core.md):
- **Factors (`F1..F8`):** `F1_acceptance_met`, `F2_scope_kept`, `F3_evidence_cited`, `F4_test_red_first`, `F5_no_invented_values`, `F6_gate_rerun`, `F7_clean_diff`, `F8_report_calibrated`.
- **Signed discrete scale:** `{-1.0, -0.6, 0.0, +0.2, +0.6, +1.0}` plus `null` (applicable only where defined, never confused with `0.0`).
- **Host-computed aggregation:** Auditors emit per-factor `{score, locator, evidence}`; host code (`cases/ocma2_routing/w8_canonical.py`) validates scale membership, locator resolution on non-zero scores, and computes `W = mean(non-null)`, `min_factor`, and `/100 = round(50 * (W + 1))`.
- **Five explicit repair triggers (independently unit-tested):**
  1. `trigger_invalid_output` (`status != "VALID"`),
  2. `trigger_low_aggregate` (`w8_mean < 0.6`),
  3. `trigger_critical_factor_veto` (any factor `== -1.0`),
  4. `trigger_mandatory_gate_fail` (`not gate_pass`),
  5. `trigger_negative_acceptance` (`F1_acceptance_met < 0.0`).

## 3. Prospective Complexity Routing & Bounded Escalation

Routing (`cases/ocma2_routing/complexity.py`, `cases/ocma2_routing/router.py`) uses **only prospectively available pre-execution inputs** (`task["prompt"]` + baseline repository AST/import graph & static files — never actual touched files or trial outcomes):
- **`simple` -> Builder pass + local pytest:** Escalates at most once (`max_escalations = 1`) to canonical `W8` Audit + bounded repair ONLY if local pytest fails or runtime diff exceeds single-file scope (`> 2` changed source files).
- **`coupled` -> `xPREE*`:** Strategist -> Builder -> Canonical `W8` Auditor (+ single bounded repair if triggered).
- **`deep` -> `D2*`:** Strategist -> Builder -> Reductivist `xGDSS` -> Canonical `W8` Auditor (+ single bounded repair if triggered).

Every trial accounts **full end-to-end cost**: `total_cost_usd = routing_cost_usd + exec_cost_usd + audit_cost_usd + escalation_cost_usd + repair_cost_usd + verification_cost_usd` (with `failed_steps_cost_usd` logged separately as a non-additive subset).

## 4. Comparators, Quality-Constrained Objective & Lifecycle (`B1–B6`)

- **Comparators (`5` arms, Option B locked):** `A2` (low-cost fixed single hydrogen), `D0` (secondary unconditioned swarm), **`D2*`** (repaired fixed `ocma-xpree-xgdss`), **`R_comp`** (`prospective_complexity`, alias `R_adapt`), and **`R_ast`** (`heuristic_ast_edges`).
- **Locked Option B allocation & primary contrast (`m = 1`):** `K = 108` independent tasks × `S = 2` repetitions (`216` pairs/arm; [EVAL_PROTOCOL.md](EVAL_PROTOCOL.md), [B5_SEAL_MANIFEST.json](B5_SEAL_MANIFEST.json)); **`R_comp vs D2*`** is the sole confirmatory primary contrast (`R_ast` and `D0` are secondary; `A2` is the low-cost assay-sensitivity baseline). Expected cost `$31.66` (`35%` stratified Sonnet audit, seed `20261204`), with contingency budget up to `$49.35` if critical-oracle invalidations trigger stratum expansion.
- **Quality-constrained efficiency objective (Option 1 IUT + Holm-Bonferroni):** `R_comp` establishes `SUPPORTED` superiority against `D2*` only when:
  1. Efficiency (`E_agg = sum_passes / sum_total_cost`) one-sided BCa lower bound `> 1.10` with ratio-of-totals permutation $p_E < 0.05$, **AND**
  2. Primary quality noninferiority holds on strict pass rate ($\Delta p \ge -\delta_p$, $\delta_p = 0.08$) and relative critical-defect noninferiority holds vs `D2*` ($\Delta\text{DER}_{S_1\text{ critical}} \le +\delta_{S1}$, $\delta_{S1} = 0.03$, relative to `D2*` rather than an absolute safety guarantee), with `DER_planted` and absolute `DER_S1` reported alongside assay-sensitivity checks vs `A2`.
- **Blocks:** `B1` (`GDSS` canonical `W8` & held-out calibration `<= $2.00`) -> `B2` (`PREE` prospective predictors) -> `B3` (`PREE` router + `D2*`) -> `B4` (`GDSS` statistical validity, Type-I/BCa & power sizing) -> **`B5` (Owner Seal hard stop — C5 `108/108` qualified, manifest ready)** -> `B6` (held-out confirmatory campaign, awaiting seal). Unvalidated comparative claims stay flagged as unverified until B6 completes.
