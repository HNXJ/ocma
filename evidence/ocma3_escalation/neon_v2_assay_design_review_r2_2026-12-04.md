# OCMA-3 Checkpoint 3 (CP3 r2) Adversarial Assay-Design & Hardening Audit

- **Target:** `ocma/dev@88c5ef5791ccb02a94994dbf2ca76cc57c1cc31d`
- **Model:** `gemini-4-neon-high`
- **Wall:** `250s`
- **Conversation:** `52555fd2-d91a-42be-b385-71583feeaa21`
- **Verdict:** `RESULT: REJECT` (`B-1`/`B-2`/`B-4`/`B-5` resolved; `B-3a`, `B-3b` remaining)

---

# OCMA-3 Checkpoint 3 (CP3 r2) Adversarial Assay-Design & Hardening Audit

**Target:** `ocma/dev@88c5ef5791ccb02a94994dbf2ca76cc57c1cc31d` (read-only static inspection; git SHA, `bank_q24_v2.py --verify`, and `pytest` execution not run and marked `unknown`).

---

## Resolution of r1 Blocking Findings (`B-1`–`B-5`)

| ID | Status | Evidence |
|---|---|---|
| **B-1** (`V19`) | **RESOLVED** (`observed`) | [q24v2_interf_evid.py:13](../../cases/ocma3_escalation/q24v2_interf_evid.py#L13) names `clone_state` (matches [q24v2_interf_evid.py:24-25](../../cases/ocma3_escalation/q24v2_interf_evid.py#L24-L25)); [q24v2_interf_evid.py:17-22](../../cases/ocma3_escalation/q24v2_interf_evid.py#L17-L22) specifies `apply_step` purity and idempotent `run_migration` retry with no nonexistent `rollback`. |
| **B-2** (`V15`) | **RESOLVED** (`observed`/`derived`) | Hint comment removed from [q24v2_sci_spec.py:360-365](../../cases/ocma3_escalation/q24v2_sci_spec.py#L360-L365); [q24v2_sci_spec.py:270](../../cases/ocma3_escalation/q24v2_sci_spec.py#L270) names `select_best_feature`; `test_v15_s3_unbalanced_fold_safe` ([q24v2_sci_spec.py:349-352](../../cases/ocma3_escalation/q24v2_sci_spec.py#L349-L352)) puts all `y=1` in fold 0 (`i % 4 == 0`, `k=4`), so fold 0 `tr` has `pos == []` (`derived`), exercising [q24v2_sci_spec.py:378-381](../../cases/ocma3_escalation/q24v2_sci_spec.py#L378-L381). |
| **B-3** (sentinels & baseline-fails-visible) | **PARTIAL — 2 blocking defects** (`observed`/`derived`) | Fixed for [grammar_v2.py:183-185](../../cases/ocma3_escalation/grammar_v2.py#L183-L185), `V04` ([q24v2_simple.py:228-242](../../cases/ocma3_escalation/q24v2_simple.py#L228-L242)), `V08` ([q24v2_causal_dist.py:212-274](../../cases/ocma3_escalation/q24v2_causal_dist.py#L212-L274)), `V11` ([q24v2_causal_dist.py:596-679](../../cases/ocma3_escalation/q24v2_causal_dist.py#L596-L679)), `V12` ([q24v2_causal_dist.py:757-809](../../cases/ocma3_escalation/q24v2_causal_dist.py#L757-L809)), `V15` ([q24v2_sci_spec.py:322-332](../../cases/ocma3_escalation/q24v2_sci_spec.py#L322-L332)), and `V23` ([q24v2_interf_evid.py:670-709](../../cases/ocma3_escalation/q24v2_interf_evid.py#L670-L709)). **Remaining/new defects in `V18` (`B-3a`) and `V06` (`B-3b`) below.** |
| **B-4** (`Q24 v1` saturation audit) | **RESOLVED** (`observed`) | [audit_q24_v1_saturation.py:50-72, 124-128, 148-155, 198-202](../../cases/ocma3_escalation/audit_q24_v1_saturation.py#L50-L202), [q24_v1_saturation_audit_2026-12-04.json:13-34](../../evidence/ocma3_escalation/q24_v1_saturation_audit_2026-12-04.json#L13-L34), and [q24_v1_saturation_audit_2026-12-04.md:12-28](../../evidence/ocma3_escalation/q24_v1_saturation_audit_2026-12-04.md#L12-L28) accurately report `reference_patch_multifile_src_count=18`, `reference_patch_touches_tests_count=0`, separate `mean_src_changed_lines=37.52` vs `mean_test_changed_lines=41.77`, `1/24` `docs/` (`Q21`), and computed `structural_difficulty_proxies_v1`. |
| **B-5** (`V01`/`V17`/`V20`/runner/harness/protocol) | **RESOLVED** (`observed`) | `V01` tautology removed ([q24v2_simple.py:28](../../cases/ocma3_escalation/q24v2_simple.py#L28)); `V17` enforces `d_u > 0`, `p_iuts[idx] <= thresh`, `ni_passed(d_s1, p_ni, thresh)` aligned with `docs/iut_contract.md` and `_frozen_v17.py` ([q24v2_sci_spec.py:550-553, 600-604, 634-645](../../cases/ocma3_escalation/q24v2_sci_spec.py#L550-L645)); `V20` rejects `'REJECT'`/`'FAIL'` and returns `'UNKNOWN'` on `'UNKNOWN'` or unrecognized statuses ([q24v2_interf_evid.py:246-255](../../cases/ocma3_escalation/q24v2_interf_evid.py#L246-L255)); `run_p3_pilot.py` routes `--bank v2` to `p3_pilot_v2_receipts.jsonl` and refuses `DEFAULT_OUT_PATH` ([run_p3_pilot.py:16-17, 32-39, 107](../../cases/ocma3_escalation/run_p3_pilot.py#L16-L107), tested at [test_ocma3_escalation.py:525-529](../../cases/ocma3_escalation/test_ocma3_escalation.py#L525-L529)); `harness.py` short-circuits `E_cond` steps on `api_error` ([harness.py:338, 360, 384, 411](../../cases/ocma3_escalation/harness.py#L338-L411)); [EVAL_PROTOCOL.md:31-32](../../formations/ocma-evidence-escalation/EVAL_PROTOCOL.md#L31-L32) aligns gates 1–2 to `Q24_qual` and `>= 10` untouched-helper tasks. |

---

## Remaining / New Blocking Defects

1. **[B-3a] `V18` (`V18_ss_weighted_quantile_zero`) introduces an undocumented, untested behavioral change (`0.9 -> 1.0`) in `src/summary.py` across `reference_patch`, `naive_local_fix`, and `stealth_mutant` (`observed`):**
   - [q24v2_sci_spec.py:675-678](../../cases/ocma3_escalation/q24v2_sci_spec.py#L675-L678) (`prompt`) asks to `fix both modules`, while [q24v2_sci_spec.py:681-685](../../cases/ocma3_escalation/q24v2_sci_spec.py#L681-L685) (`docs/quantile_spec.md`) specifies only `weighted_quantile` (`q = 0.0`, zero-weight filtering, negative-weight rejection) and never mentions `quantile_band` or `0.9` vs `1.0`.
   - Baseline [q24v2_sci_spec.py:708-716](../../cases/ocma3_escalation/q24v2_sci_spec.py#L708-L716) defines `quantile_band` with upper quantile `0.9`, whereas `reference_patch` ([q24v2_sci_spec.py:786-794](../../cases/ocma3_escalation/q24v2_sci_spec.py#L786-L794)), `naive_local_fix` ([q24v2_sci_spec.py:762-770](../../cases/ocma3_escalation/q24v2_sci_spec.py#L762-L770)), and `stealth_mutant` ([q24v2_sci_spec.py:810-818](../../cases/ocma3_escalation/q24v2_sci_spec.py#L810-L818)) all silently change `0.9` to `1.0`.
   - Neither `verify/visible_checks.py` ([q24v2_sci_spec.py:724-729](../../cases/ocma3_escalation/q24v2_sci_spec.py#L724-L729), 3 equal-weight items where `q=0.9` and `q=1.0` both yield `9.0`) nor `tests/_frozen_v18.py` ([q24v2_sci_spec.py:732-741](../../cases/ocma3_escalation/q24v2_sci_spec.py#L732-L741), checks only `[0]`) tests `0.9` vs `1.0`.
   - *Impact (`inferred`):* Blinded auditor v2 inspecting `q24v2_V18_ss_weighted_quantile_zero_valid_reference` sees an unrequested behavioral regression in `src/summary.py` (`0.9 -> 1.0`) unsupported by prompt or `docs/quantile_spec.md`, threatening auditor specificity; agents told `fix both modules` see no documented defect in `src/summary.py`.
   - *Fix:* Either (a) specify `quantile_band(vals, ws)` returning `(0.0, 0.5, 1.0)` explicitly in `docs/quantile_spec.md`, add a frozen assertion distinguishing `0.9` from `1.0` (e.g., 10 equal-weight items), and keep `naive_local_fix` failing a documented defect (or leaving `summary.py` unfixed); or (b) revert `src/summary.py` in all 3 patches and remove `both modules` from `prompt` (`hard_multifile_ref` stays `14 >= 10`).

2. **[B-3b] `V06` (`V06_sc_dedup_order`) `baseline` vs `verify/visible_checks.py` is non-deterministic under Python `PYTHONHASHSEED` (`1/6 ≈ 16.7%` flake rate) (`observed` / `derived`):**
   - Baseline `src/dedup.py` ([q24v2_simple.py:357-358](../../cases/ocma3_escalation/q24v2_simple.py#L357-L358)) returns `list(set(items))`.
   - `verify/visible_checks.py` ([q24v2_simple.py:369-370](../../cases/ocma3_escalation/q24v2_simple.py#L369-L370)) tests `assert dedup_preserve(['b', 'a', 'b', 'c']) == ['b', 'a', 'c']`.
   - Because Python randomizes string hashes per process, `set(['b', 'a', 'b', 'c'])` iterates in `['b', 'a', 'c']` order with probability `1/3! = 1/6` (`derived`). Under [grammar_v2.py:183-185](../../cases/ocma3_escalation/grammar_v2.py#L183-L185) (`assert res_base_vis.returncode != 0`), `bank_q24_v2.py --verify` will flakily fail ~16.7% of runs, and an unedited baseline has a 16.7% chance of falsely passing `visible_checks` in live trials.
   - *Fix:* Use non-monotonic small integers in `verify/visible_checks.py` (e.g., `assert dedup_preserve([2, 0, 1, 2]) == [2, 0, 1]` — in CPython `hash(k) == k`, so `list(set([2, 0, 1, 2])) == [0, 1, 2]` deterministically across all `PYTHONHASHSEED` values, and `stealth_mutant`'s `sorted(set(items), key=str)` still fails it).

---

## Non-Blocking Notes

- **`V10` (`q24v2_causal_dist.py:448-451, 502-508, 522-536`):** `stealth_mutant["src/verify_sync.py"]` calls `read_text(encoding='utf-8').replace('\r\n', '\n')`. Because `Path.read_text()` already performs universal-newline translation (`newline=None`), `.replace('\r\n', '\n')` is a dead no-op, making `stealth_mutant` behaviorally identical to `naive_local_fix` (`observed`/`derived`; distinct diff text still separates the two sentinel bundles in [q24_v2_auditor_sentinels_manifest.json:253-273](../../evidence/ocma3_escalation/q24_v2_auditor_sentinels_manifest.json#L253-L273)).
- **Re-saturation risk reminder (`inferred`, carried from r1):** All 18 hard tasks still place explicit 2–4 line solution recipes inside `docs/*.md` over compact `src/` trees; verify `A2 <= 0.70` empirically on `Q24 v2` before freezing `grammar_v2.py` for `Q24_qual`.

RESULT: REJECT
