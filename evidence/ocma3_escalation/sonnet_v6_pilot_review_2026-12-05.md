# Sonnet CP8 review of GDSS Block 2 (Probe v6)

**RESULT: ACCEPT.** The receipts, report, and disposition all check out. I could not re-run `pytest` or the pre-flight sentinel verification here, so those two items rest on code reading and the Neon CP7 audit. That is a limitation of this review, not a defect.

## 1. Receipts against the report

I checked all 80 rows with a temporary read-only script (`<local-temp-cache>/v.py`) outside the repo.

| Check | Recomputed from the 80 rows | Report (`probe_v6_falsify_report_2026-12-05.md`) | Match |
|---|---|---|---|
| Rows | 80: 5 arms × 8 tasks × 2 seeds (0 and 1) | L3 `80` | yes |
| `total_cost_usd` | 0.86574927 | L3 `$0.8657` | yes |
| Substrate | all `claude-haiku-5-5` | — | — |
| `budget_stopped` / `api_error_stopped` | 0 rows with `api_error`, 0 with `budget_exhausted`, 0 with `timed_out` | L3 `budget_stopped=False`, `api_error_stopped=False` | yes |

Per-arm results, recomputed with U_λ = pass rate − λ·(mean cost per trial):

| Arm | Pass | Total cost | U0 / U10 / U25 / U50 | Reverted | Report lines |
|---|---|---|---|---|---|
| `A2` | 15/16 | $0.0998 | .9375 / .8751 / .7816 / .6257 | 0 | L22 |
| `A2_retry` | 16/16 | $0.2013 | 1.0 / .8742 / .6854 / .3708 | 0 | L23 |
| `A2_verify` | 15/16 | $0.1052 | .9375 / .8717 / .7731 / .6086 | 0 | L24 |
| `A2_self_test` | 15/16 | $0.2635 | .9375 / .7728 / .5258 / .1141 | 0 | L25 |
| `E_cond_v2` | 16/16 | $0.1959 | 1.0 / .8776 / .6939 / .3878 | 0 | L26 |

- **Cost column:** the "Cost" column in the report is the arm's total cost over 16 trials. U_λ uses the mean per trial. Both match my numbers.
- **Per-task counts (L9–L16):** these match. The only sub-2/2 cells are `K02`, where `A2`, `A2_verify` and `A2_self_test` each score 1/2. The single `A2` failure is `K02` seed 0, escaping defect `K02-D3`.
- **`E_cond_v2` breakdown (L30–L33):**
  - All 16 rows have `causal_outcome=tn_retained`, `falsifier_status=NO_COUNTEREXAMPLE`, `escalated=False` and `trigger_reason=none`.
  - That gives `causal_tp`, `incidental_tp`, `fn_missed`, `fp_escalated`, `rescues`, `regressions`, `valid`, `bogus` and `invalid_filtered` all at 0, and `tn_retained=16`.
  - The `E_cond_v2` ledger sums to falsifier $0.08613 and exec $0.10978, with repair $0 and self-test $0.
  - The ratio 0.08613 / 0.19590 = 0.4396 matches the report.
  - `false_esc_repair_cost_ratio=0.0000` is consistent, since repair cost is zero.
  - `total_pass_overhead_ratio=0.4396` equals the unconditional falsifier ratio, as expected when nothing escalates.

## 2. `harness_v2.py`

- **Arms and ledger:** `ARMS_V2` has five arms at `harness_v2.py:29`. The four cost buckets sum into `total_cost_usd` at L52–62.
- **`_classify_falsifier_outcome` (L65–83):**
  - Timeout, return codes 2–5, and syntax or import errors map to `INVALID_TEST`.
  - A block whose last frame is `test_falsify.py` with `TypeError`, `AttributeError` or `NameError` also maps to `INVALID_TEST`.
  - Everything else is `VALIDATED_COUNTEREXAMPLE`.
- **External falsifier:** `ext/test_falsify.py` lives outside the repo (L93–101, L338). It is re-run by the harness on a clean baseline plus diff (L366, L403).
- **Strict closure gate (L406–413):** the candidate is accepted only if local checks, visible checks and the falsifier all pass. Otherwise the harness reverts to the intermediate diff and sets `reverted_regression=True`.
- **Offline `reference_patch` validation (L120–130, L422–427):**
  - This is the ground-truth check for whether a flagged counterexample is real.
  - It was not exercised in the live run, because `E_cond_v2` produced no `VALIDATED_COUNTEREXAMPLE`.
- **Causal partition (L429–440):** it is logically exhaustive.
- **Non-blocking observations (agree with Neon):**
  - The Path B visible-check apply at L400 does not catch `CalledProcessError`.
  - The pytest hint to the repairer omits `visible_checks.py`.
  - Neither affected the receipts.

## 3. `probe_v6_falsify.py`

- **Tasks:** `K01`–`K06` are `hard_coupled`, and `K07`–`K08` are `simple_control`. This matches the report table.
- **Reference patches:** every task has a `reference_patch` (e.g. L227, L502, L791, L1002, L1212, L1412, L1543, L1625).
- **Sentinel logic (`verify_probe_tasks`, L1721–1765):** the four sentinels are baseline, reference, `naive_local_fix` and `stealth_mutant`.
  - Baseline must fail every planted defect.
  - The reference must pass everything in under 2 s.
  - `naive_local_fix` must pass the visible checks yet fail at least one hidden defect.
  - `stealth_mutant` must fail the S1 defect.
- **Not re-run:** `verify_probe_tasks()` could not run here. `python3 -m pytest` reports "No module named pytest", and I found no venv or alternative interpreter that has it. Spec-versus-oracle alignment is therefore verified by code reading and the Neon CP7 audit, not by re-execution.

## 4. `test_ocma3_v2_harness.py`

- It contains 8 `def test_` functions, which matches the expected count.
- I could not execute them for the same missing-`pytest` reason.
- The Neon audit lists the coverage gaps: no direct tests for Path B success, the `incidental_tp`, `fn_missed` and `tn_retained` outcomes, the `A2` and `A2_retry` paths, or return code 5 and timeout. None of these are blocking for a null-result disposition.

## 5. Neon CP7 audit

`neon_probe_v6_prerun_audit_2026-12-05.md` (27 lines) cites harness line ranges consistent with what I read, such as L65–83, L228–237 and L406–413. It lists only non-blocking observations. I did not re-read its `RESULT:` line separately, and I'm taking its ACCEPT from your description.

## 6. Scientific disposition (report L35–41)

All six claims are supported by the data:

- **Assay sensitivity FAIL.** `A2` scores 15/16 = 0.9375, near ceiling, and the five arms do not separate. A 1/16 gap on `K02` is within noise at n=16.
- **Falsifier specificity 16/16.** `fp_escalated=0`, bogus=0 and `invalid_filtered=0` are all supported.
  - The claimed elimination of Probe v5's 4/8 false escalations is a comparison I did not independently check.
  - A 16/16 specificity at near-ceiling baseline is weak evidence, but the report does not overclaim it.
- **Sensitivity, causal defect ID, repair effectiveness and live regression prevention: UNESTIMABLE / UNTESTED.** This is correct. No `E_cond_v2` trial had a failure to detect: `pre_repair_hidden_pass` was true in all 16 rows, and `fn_missed=0`, `causal_tp=0`, `rescues=0` and `regressions=0`.
- **Organizational benefit not established.** `E_cond_v2`'s U25 of 0.6939 is below `A2` (0.7816) and `A2_verify` (0.7731), so confirmatory OCMA-3 remaining `BLOCKED` follows.
- **Tone.** The report states the null result plainly and does not spin it.

## Caveats (non-blocking)

- I could not re-run `pytest`, the 8 unit tests, or `verify_probe_tasks()`, because this environment has no `pytest`. I recommend re-running them in the project's normal environment before sealing.
- `E_cond_v2` passed `K02` 2/2 while `A2` passed 1/2, even though `E_cond_v2` never escalated. That is a difference between independent Pass-1 draws, not a mechanism effect. The report does not claim otherwise.
- Git status shows all the reviewed files as untracked and unmodified by me. The only things I created are scratch scripts in `<local-temp-cache>/`.

RESULT: ACCEPT
