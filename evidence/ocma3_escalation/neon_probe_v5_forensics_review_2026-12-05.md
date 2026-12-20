## 1. Verdict

`RESULT: ACCEPT`

All Part A Block 1 artifacts reconcile with primary receipts and source files (`observed` / `derived` below). No blocking defects found.

---

## 2. Blocking Findings

None.

### Part A Verification Summary (`observed` / `derived`)

- **Receipt & report reconciliation:** All `36` lines of [probe_v5_real_scale_receipts.jsonl](../../evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl) reconcile exactly to 4 decimals against [probe_v5_real_scale_report_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_real_scale_report_2026-12-05.md#L3-L39) and [probe_v5_forensics_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_forensics_2026-12-05.md#L3-L42) (`derived` from exact unrounded sums):
  - Grand total: `$0.15723446 (A2) + $0.16393546 (A2_verify) + $0.59431764 (E_cond) = $0.91548756` (`$0.9155`).
  - Pass counts: `A2=6/12`, `A2_verify=8/12`, `E_cond=8/12`; `budget_exhausted=1/36` ([probe_v5_real_scale_receipts.jsonl](../../evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl#L36)), `timed_out=0/36`.
  - `A2_verify` repairs: `0/12` (`escalated=false`, `repair_rounds=0` across all 12 rows: L2, L4, L6, L8, L11, L12, L19, L22, L24, L27, L30, L31).
  - `E_cond` 4 initial failures (`pre_repair_visible_verify_ok=True` on `4/4`): `N02 s0` (L17, `MISSING_LOCATOR`/`F1=-0.6`, `$0.0539`), `N02 s1` (L13, `VALID`/`F1=-0.6`, `$0.0373`), `N05 s0` (L33, `VALID`/`F1=0.6`, unescalated, `$0.0307`), `N05 s1` (L36, `VALID`/`F1=-0.6`, `budget_exhausted=true`, `post=$0.0824`, `$0.1347`). `0/3` rescues; none diagnosed `N02-D2` or `N05-D1`.
  - `E_cond` 4 false escalations: `N01 s0` (L15, `esc_only=$0.0389`, total `$0.0733`), `N01 s1` (L20, `esc_only=$0.0394`, total `$0.0741`), `N04 s1` (L35, `esc_only=$0.0442`, total `$0.0736`), `N06 s0` (L34, `critic_dismissed=true`, `F5` `MISSING_LOCATOR` on `tests/test_verdep_basic.py:12-33` where patched file is `30` lines and `max_line=31` per [w8_ocma3.py](../../cases/ocma3_escalation/w8_ocma3.py#L74-L78), `esc_only=$0.0056`, total `$0.0261`). Exact sums: `esc_only=$0.12819968` (`$0.1282`, `21.57%` of `$0.59431764`), total `$0.24725689` (`$0.2473`).
- **Root-cause diagnoses (`observed`):**
  - `N05-D1` (`6/6`): [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L2208-L2209) Clause 5 requires earlier-mapping precedence (`k2: 2`, implemented in all 6 receipts: L23, L24, L26, L27, L33, L36); [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L2250-L2257) asserts `'k2': 20`.
  - `N02-D2` (`6/6`): [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L749-L750) Clause 12 leaves pooled cluster mean vs equal-session mean unspecified; all 6 receipts (L5, L6, L7, L8, L13, L17) implement pooled cluster mean (`derived` expectation `0.25*0 + 0.5*(10/101) + 0.25*10 = 2.5495 ≈ 2.55`), failing `assert mean > 3.0` ([probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L1206-L1208)).
  - `N01-D1` (`A2 s0`): [probe_v5_real_scale_receipts.jsonl](../../evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl#L1) fixed reverse quote AND added `leg.currency != account.currency` validation, rejecting the `'EUR'`-on-USD-account fixtures in [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L625-L629) and [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L649-L654).
  - `N06 A2 s1` `.pyc` bug: [probe_v5_real_scale_receipts.jsonl](../../evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl#L29) contains all 3 correct source fixes plus 10 binary `src/verdep/__pycache__/*.cpython-315.pyc` diff hunks, causing `git apply` failure in [harness.py](../../cases/ocma3_escalation/harness.py#L117-L127).
- **Harness fix & unit test (`observed`):** [harness.py](../../cases/ocma3_escalation/harness.py#L32-L34) writes `.git/info/exclude` (`__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.mypy_cache/`) and [harness.py](../../cases/ocma3_escalation/harness.py#L41-L60) adds explicit `:(exclude)` pathspecs in `_capture_git_diff`. [test_ocma3_escalation.py](../../cases/ocma3_escalation/test_ocma3_escalation.py#L795-L826) tests a raw binary `.pyc` under `src/__pycache__/` and verifies clean `evaluate_hidden_acceptance` pass. (Execution not run: read-only review.)
- **Exploratory preservation (`observed`):** [probe_v4_mechanisms.py](../../cases/ocma3_escalation/probe_v4_mechanisms.py#L1852-L2010), [probe_v4_mechanisms_report_2026-12-05.md](../../evidence/ocma3_escalation/probe_v4_mechanisms_report_2026-12-05.md#L1-L22), [probe_v4_mechanisms_receipts.jsonl](../../evidence/ocma3_escalation/probe_v4_mechanisms_receipts.jsonl#L1-L5) (`36` lines), [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py), [probe_v5_real_scale_receipts.jsonl](../../evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl), and [probe_v5_real_scale_report_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_real_scale_report_2026-12-05.md) retain all original planted defects, receipts, and saturated/failed counts with zero retroactive edits.

---

## 3. Non-Blocking Observations & Mechanistic Critique of Part B (`Probe v6` + `E_cond_v2`)

### A. Minor Non-Blocking Notes on Part A
1. **Minor citation/method-name slips in forensics (`observed`):**
   - [probe_v5_forensics_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_forensics_2026-12-05.md#L11): names `rev_usd` for both fixtures; `rev_usd` is in `visible_checks.py` ([probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L625-L628)), while `_frozen_n01_ledger.py` names the USD account `'b'` ([probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L650-L653)).
   - [probe_v5_forensics_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_forensics_2026-12-05.md#L31): attributes `N01 s1` to `check_not_stale`; in [probe_v5_real_scale_receipts.jsonl](../../evidence/ocma3_escalation/probe_v5_real_scale_receipts.jsonl#L20), `N01 E_cond s1` kept `check_and_advance_epoch` (`check_not_stale` was `N01 s0`, L15).
   - [probe_v5_forensics_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_forensics_2026-12-05.md#L22): "post-audit scanned 4,033 LOC" is `inferred` (receipt L36 logs `budget_exhausted=true`, `post_audit_cost_usd=$0.08243312`, `INVALID_SCHEMA`, not file-read traces).
2. **Harness hygiene (`observed`):** [harness.py](../../cases/ocma3_escalation/harness.py#L16) has an unused `_git_diff` import. Also, [test_ocma3_escalation.py](../../cases/ocma3_escalation/test_ocma3_escalation.py#L795-L826) tests `.git/info/exclude` + pathspecs together; the `:(exclude)` pathspec fallback is not independently exercised with `.git/info/exclude` absent.

---

### B. Mechanistic Critique of Proposed Block 2 ([probe_v5_forensics_2026-12-05.md](../../evidence/ocma3_escalation/probe_v5_forensics_2026-12-05.md#L44-L47))

#### 1. False Falsification ("Executable" ≠ "Valid" Counterexample) & Forced Regression Risk
- **Mechanism (`inferred`):** On the uniform `claude-haiku-5-5` substrate, the Adversarial Falsifier has no access to `tests/_frozen_*.py` and must derive test assertions from `docs/spec.md`. On hard combinatorial/numerical tasks (where Pass-1 Haiku fails), a Falsifier Haiku can easily produce an **executable failing test that is itself wrong** (miscomputed oracle value, invented edge-case exception, or undocumented behavior) — failing on *both* Pass-1 and `reference_patch`.
- **Failure mode:** Feeding a bogus failing counterexample to the Repairer induces **forced regression**: the Repairer mutates a passing Pass-1 patch to satisfy the bogus test. Because the deterministic regression-revert guard only checks shallow `local_pytest` + `visible_checks`, it will **not** catch regressions against `tests/_frozen_*.py`.
- **Required controls before Block 2:**
  1. **Harness-owned re-execution & failure-type filter:** Never trust the Falsifier's self-reported exit code or allow it to edit `src/`/`tests/`. Extract only the standalone falsification test script and re-run it inside a clean `baseline + inter_diff` workspace via the harness. Reject collection/syntax/import/fixture errors (`SyntaxError`, `ImportError`, `AttributeError` on nonexistent symbols) — escalate only on genuine behavioral/assertion failures.
  2. **Require `post_local_ok and post_vis_ok and post_falsifier_ok` to accept Repair:** If Repairer cannot even make the falsification test pass (while keeping local + visible green), revert to `inter_diff` rather than keeping an unverified mutation.
  3. **Offline Falsifier Validity telemetry:** Persist every generated falsification script in receipts and evaluate it offline against `task["reference_patch"]`. Report `falsifier_valid_rate` (fails `inter_diff` AND passes `reference_patch`) vs `falsifier_bogus_rate` (fails `reference_patch`). Without this decomposition, genuine rescues and bogus-test thrashing are indistinguishable.
  4. **Prefer axiomatic/metamorphic/small-N differential properties:** Prompting the Falsifier to write metamorphic invariants or brute-force small-N checks directly stated in `docs/spec.md` avoids Haiku hand-computation errors.

#### 2. Unconditional Falsifier Cost & `false_esc_cost_ratio` Accounting Loophole
- **Mechanism (`observed` + `inferred`):** In [probe_v5_real_scale.py](../../cases/ocma3_escalation/probe_v5_real_scale.py#L2624-L2629), `false_spend` sums only `critique + repair + post_audit` on `pre_pass and escalated`, excluding `pre_audit_cost_usd`. In `E_cond_v2`, replacing read-only W8 with a tool-using (`Write`+`Bash`) Adversarial Falsifier running unconditionally on every `local_ok and vis_ok` trial (`100%` of `simple_control` and passing hard trials) creates a large unconditional overhead (`~$0.008–$0.020`/trial, comparable to Pass 1).
- **Confound:** If Falsifier cost is booked in `pre_audit_cost_usd`, `E_cond_v2` can appear to pass `false_esc_cost_ratio <= 0.20` while spending `>40%` of total budget on passing trials and losing badly on $U_{\lambda_0} = Q - \lambda_0 C$ against `A2_verify` and `A2_retry`.
- **Required controls:**
  1. Log `falsifier_cost_usd` in its own `cost_ledger` bucket, enforce a strict `--max-budget-usd` cap (e.g., `$0.04–$0.05`) and pytest timeout (`<= 15s`), and report **both** `false_esc_cost_ratio` (repair spend on passes) and `unconditional_falsifier_overhead_ratio` (`falsifier_cost_usd` on `pre_hidden_pass == True` / total `E_cond_v2` spend).
  2. Verify `A2_retry` (`k=2`) vs `E_cond_v2` total spend ratio empirically in Probe v6 before freezing `k` for `Q24_qual` ([EVAL_PROTOCOL.md](../../formations/ocma-evidence-escalation/EVAL_PROTOCOL.md#L17)).

#### 3. Confounding "Organizational Role Separation" with "Fuzz-Test Prompting Asymmetry"
- **Mechanism (`inferred`):** Pass-1 `A2` / `A2_verify` is prompted to "keep changes minimal... run pytest" ([harness.py](../../cases/ocma3_escalation/harness.py#L214-L218)), whereas `E_cond_v2`'s Falsifier is explicitly told to write adversarial property/falsification tests against `docs/spec.md`.
- **Confound:** If `Probe v6` uses randomized property-based oracles and `E_cond_v2` beats `A2_verify`, a reviewer can object that the gain came from telling `E_cond_v2` to write property tests (prompt/hint asymmetry) rather than fresh-context escalation.
- **Mitigation:** Either (a) keep the Pass-1 prompt identical and explicitly frame the `E_cond_v2` intervention as *fresh-context adversarial falsification + conditional repair* (while checking `E_cond_v2 vs A2_retry` to control for raw extra compute), and/or (b) add a cheap diagnostic ablation on Probe v6 where `A2` gets a one-line property-testing instruction so you confirm `A2` doesn't immediately re-saturate when prompted to self-test.

#### 4. High Risk of Repeating `Probe v4` Saturation (`12/12`) on Textbook Algorithms
- **Evidence (`observed`):** In [probe_v4_mechanisms_report_2026-12-05.md](../../evidence/ocma3_escalation/probe_v4_mechanisms_report_2026-12-05.md#L9-L18), `A2` scored **`12/12 (1.0000)`** on SQL 3VL, Thompson NFA, MVCC SSI, Hines cable tree, B-tree delete/rebalance, and RFC9111 HTTP cache — all stateful algorithmic/numerical tasks with clean specs.
- **Root cause (`inferred`):** Textbook algorithms with 1-to-1 symptom lists in the prompt are memorized from pretraining. Shifting to "algorithmic & numerical invariant depth with exact unambiguous mathematical specifications" will re-saturate `A2` at `~0.90–1.00` unless `Probe v6` specifically includes:
  1. **Non-textbook coupled state machines / domain rules** where pretraining recall cannot supply the patch.
  2. **Un-itemized failure symptoms** (avoiding a 3-clause checklist in the prompt that maps 1-to-1 onto 3 isolated bugs).
  3. **Coupled multi-operation invariants** (e.g., randomized operation sequences of length `20–50` mixing mutations, rollbacks, compactions, and queries) tested by **deterministic-seed** (`random.Random(seed)`) differential reference oracles in `tests/_frozen_*.py` (runtime `< 2s`, strictly deterministic across reruns).

#### 5. Diff-Scoping Blind Spot on Omission Bugs & Spec-Clause Cleanliness Gate
- **Blind spot (`inferred`):** A strictly "diff-scoped" Falsifier that only tests functions touched in `inter_diff` will miss **omission defects** where Pass-1 failed to touch a defective module at all. Conversely, unrestricted repo-wide auditing caused the `N02`/`N04` false escalations because `docs/spec.md` contained clauses that even `reference_patch` did not implement (`N02` Clauses 1–2, `N04` Clauses 6, 11, 15).
- **Required design rules for `Probe v6`:**
  1. **Zero unimplemented/contradictory spec clauses:** Every single clause in `docs/spec.md` MUST be satisfied by `reference_patch`, and no fixture in `visible_checks` or `tests/_frozen_*.py` may violate any clause of `docs/spec.md` (prevents `N01-D1`, `N02-D2`, `N05-D1`, `N04` repeats). Run a pre-execution **Spec-vs-Oracle + 4-Sentinel Audit** (`baseline`, `naive_local_fix`, `stealth_mutant`, `reference_patch`) before spending LLM budget.
  2. **Scope the Falsifier to `inter_diff` symbols $\cup$ public APIs/invariants named in `docs/spec.md`**, keeping unrelated untouched helper utilities out of `docs/spec.md` (or explicitly marking them verified/unchanged).

#### 6. Protocol Alignment & Exploratory Sizing
- **Protocol drift (`observed`):** [EVAL_PROTOCOL.md](../../formations/ocma-evidence-escalation/EVAL_PROTOCOL.md#L26-L27) and [test_ocma3_escalation.py](../../cases/ocma3_escalation/test_ocma3_escalation.py#L25-L56) currently bind `E_cond` to `pre_repair_w8`/`post_repair_w8` and `F1..F8`. Keep `E_cond_v2` as a distinct versioned arm/harness path during exploratory `Probe v6` without mutating frozen `E_cond` v1 contracts or receipts; only amend `EVAL_PROTOCOL.md` (with explicit versioning) if `Probe v6` demonstrates non-saturation (`A2 <= 0.70`) and positive `E_cond_v2` rescue/cost viability.
- **Exploratory sample size (`derived`):** `Probe v6`'s `2 simple_control × 2 seeds = 4 trials/arm` (`95%` Clopper–Pearson CI at `4/4` is `[0.40, 1.00]`) is appropriate only as an exploratory viability/calibration check, not for claiming specificity gate compliance (which remains deferred to `Q24_qual`).
