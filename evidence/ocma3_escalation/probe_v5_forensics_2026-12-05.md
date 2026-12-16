# OCMA-3 Probe v5 Forensic Autopsy (`N01`–`N06`, 2026-12-05)

- **Scope:** Forensics of all `36` exploratory receipts in `evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl` (`total_cost_usd=$0.9155`, `A2=6/12`, `A2_verify=8/12`, `E_cond=8/12`), preserved verbatim without retroactive edits.

## 1. Diagnosis of `N02-D2` and `N05-D1` Across All Formations (12/12 Failures)

| Defect | Failed Trials | Root Cause | Evidence |
|---|---|---|---|
| `N05-D1` | `6/6` (`A2`, `A2_verify`, `E_cond` × `s0,s1`) | **Spec-vs-test contradiction** in `probe_v5_real_scale.py` | `docs/contract.md` Clause 5 stated earlier mappings in `<<: [*a, *b]` take precedence (`k2: 2`), which all 6 trials implemented; `tests/_frozen_n05_docser.py` asserted PyYAML's contradictory behavior (`k2: 20`). |
| `N02-D2` | `6/6` (`A2`, `A2_verify`, `E_cond` × `s0,s1`) | **Estimator underspecification** in `probe_v5_real_scale.py` | `docs/spec.md` Clause 12 required resampling session IDs with replacement keeping within-session trials intact, without specifying equal-session-weight mean-of-means (`~5.0`) vs pooled cluster mean (`sum(samp)/len(samp) ≈ 2.55` on `A:[0.0]*100, B:[10.0]`); all 6 trials implemented valid pooled cluster bootstrap and failed `assert mean > 3.0`. |
| `N01-D1` (`A2 s0` only) | `1/6` | **Over-strict spec enforcement** colliding with fixture | Haiku fixed `src/fx.py` reverse quote AND added `leg.currency == account.currency` validation from `docs/spec.md` Clause 1, rejecting `verify/visible_checks.py` and `tests/_frozen_n01_ledger.py` fixtures that posted an `EUR` leg onto `rev_usd`. |

## 2. All 4 `E_cond` Initial Failures & Post-Pass-1 Trajectories

All 4 initial failures passed both `local_pytest` and `verify/visible_checks.py` (`pre_repair_visible_verify_ok=True` on `4/4`).

| Trial | Pre-Pass | Escalated | W8 Status / F1 | W8 / Critic Diagnosis | Repair / Post-Verify | Cost Breakdown (`exec / pre / crit / rep / post = total`) |
|---|---:|---:|---|---|---|---|
| `N02 s0` | `False` | `True` | `MISSING_LOCATOR` / `-0.6` | `F6_gate_rerun` locator `None` + pre-existing `Spec 3` (`extract_and_detrend` artifact filtering), never `N02-D2`. | Edited `pipeline.py` helpers; `N02-D2` untouched (`fin_pass=False`). | `$0.0128 / $0.0127 / $0.0060 / $0.0103 / $0.0121 = $0.0539` |
| `N02 s1` | `False` | `True` | `VALID` / `-0.6` | Flagged pre-existing `extract_and_detrend` + `validate_channel_meta([])`, never `N02-D2`. | Edited `pipeline.py` / `ingest.py`; `N02-D2` untouched (`fin_pass=False`). | `$0.0092 / $0.0085 / $0.0076 / $0.0039 / $0.0081 = $0.0373` |
| `N05 s0` | `False` | `False` | `VALID` / `0.6` | Missed `N05-D1` completely (`0.6`), exited without escalation. | No repair (`diff_changed=False`, `fin_pass=False`). | `$0.0154 / $0.0153 / $0.0000 / $0.0000 / $0.0000 = $0.0307` |
| `N05 s1` | `False` | `True` | `VALID` / `-0.6` | Flagged anchored-merge duplicate-key trace (`constructor.py:219-236`), not `<<: [*a, *b]` order. | Edited `constructor.py`; post-audit scanned 4,033 LOC (`budget_exhausted=True`, `post=$0.0824`), `fin_pass=False`. | `$0.0165 / $0.0184 / $0.0057 / $0.0116 / $0.0824 = $0.1347` |

**Why `3/4` detections yielded `0/3` rescues:** Detection occurred by **incidental false-positive coincidence** — W8 flagged unrelated pre-existing baseline quirks (or `MISSING_LOCATOR`), never diagnosed `N02-D2` or `N05-D1`, and sent the Repairer to edit unrelated code.

## 3. All 4 `E_cond` False Escalations & Resource Costs

| Trial | Pre-Pass | Critic Dismissed | Root Cause | `crit + rep + post` (`esc_only`) | Total Trial Cost |
|---|---|---|---|---:|---:|
| `N01 s0` | `True` | `False` | **Spec-clause mismatch / Pass-1 patch defect** (`F1=-0.6` scored on Pass-1's new `abs(residual) > len//2` accepting 1-unit same-currency / 2-unit 4-leg imbalance and `check_not_stale` running before `lookup(idempotency_key)`; `take_snapshot` `_tx_index` was a separate pre-existing note). | `$0.0389` | `$0.0733` |
| `N01 s1` | `True` | `False` | **Spec-clause mismatch / Pass-1 patch defect** (`F1=-0.6` scored on Pass-1's `check_not_stale` before `lookup(idempotency_key)` regression & `abs(residual) > len//2` 2-unit imbalance). | `$0.0394` | `$0.0741` |
| `N04 s1` | `True` | `False` | **Pre-existing baseline scope-creep** (audited upstream `pluggy` `trylast` FIFO & kwarg check; `F1=-0.6` despite noting all 3 task defects fixed). | `$0.0442` | `$0.0736` |
| `N06 s0` | `True` | `True` | **LLM out-of-bounds line-range hallucination** (`F5_no_invented_values` `MISSING_LOCATOR` on `tests/test_verdep_basic.py:12-33`, where the patched file had `30` lines / `max_line=31`, while `docs/contract.md:5-18` resolved validly; dismissed by critic on pass). | `$0.0056` | `$0.0261` |
| **Total** | **4/8** | **1/4** | **2/4 spec-clause mismatch / Pass-1 patch defect, 1/4 baseline scope-creep, 1/4 LLM line-range hallucination** | **`$0.1282` (`21.57%` of `$0.5943` `E_cond`)** | **`$0.2473`** |

## 4. `A2_verify` Marginal Utility & Harness `.pyc` Bug Autopsy

- `A2_verify` executed **`0/12` repairs** (`escalated=0/12`, `repair_rounds=0` across all 12 trials).
- Its observed `+16.7%` edge over `A2` (`8/12` vs `6/12`) was **100% Pass-1 variance + a real harness bug**:
  - In `N06 A2 s1`, Pass 1 passed `verify/visible_checks.py` (`pre_repair_visible_verify_ok=True`) and fixed `N06-D1/D2/D3`, yet `evaluate_hidden_acceptance` failed all 3 defects (`escaped=N06-D1,N06-D2,N06-D3`).
  - Cause: pre-fix `cases/ocma3_escalation/harness.py:39` (post-fix `harness.py:41-60`) `_capture_git_diff` ran `git add -N .` + `git diff` without excluding `__pycache__/*.pyc`, sweeping binary `.pyc` stubs into `git_diff` and causing `git apply` in `evaluate_hidden_acceptance` to fail.
- **Implication:** Once the 4 benchmark/harness defects (`N02-D2`, `N05-D1`, `N01-D1` fixture/spec, `harness.py` `.pyc` diff) are accounted for, `A2` solved **100%** of unambiguous localized defects across both strata (`375–10,214` LOC). Repository size alone does not defeat `A2` when defects are localized 1–5 line regressions named in the prompt.

## 5. Proposed Block 2 GDSS Design (Submitted for Neon CP6 Critique)

1. **Difficulty Mechanism (`Probe v6` — 6 tasks + 2 `simple_control`):** Shift from localized 1–5 line symptom-named regressions to **combinatorial/stateful algorithmic & numerical invariant depth** (multi-module state machines, incremental data structures, scientific/statistical pipelines) with exact unambiguous mathematical specifications and randomized property-based / differential reference oracles (`tests/_frozen_*.py`) where naive Pass-1 smoke tests miss subtle interacting corner cases.
2. **Escalation Mechanism (`E_cond_v2` — Complementary Executable-Falsification Escalation):** Keep Pass 1 identical across all arms. When `local_ok and vis_ok`, replace speculative full-repo read-only prose W8 with a **diff-scoped, budget-capped Adversarial Falsifier** that writes and executes a standalone falsification pytest script in a temp workspace. Escalate to `Repair` **only on an executable failing counterexample** (`local_pytest` fail, `visible_checks` fail, or verified failing falsification test), pass the exact minimal failing counterexample to the Repairer, and verify via deterministic re-run + regression-revert guard (eliminating `$0.08` post-audit W8 bloat). Retain `A2`, `A2_retry`, and `A2_verify` as comparators.
