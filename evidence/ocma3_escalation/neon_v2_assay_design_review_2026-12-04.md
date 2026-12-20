# OCMA-3 Checkpoint 3 (CP3 r3) Adversarial Assay-Design & Hardening Audit

- **Target:** `ocma/dev@8de18a3ab47012ee42084a77f124d3e228005651`
- **Model:** `gemini-4-neon-high`
- **Wall:** `117s`
- **Conversation:** `11352323-7cde-4b02-9cb6-246196bb5dd8`
- **Verdict:** `RESULT: ACCEPT`

---

# OCMA-3 Checkpoint 3 (CP3 r3) Adversarial Assay-Design & Hardening Audit

**Target:** `ocma/dev@8de18a3ab47012ee42084a77f124d3e228005651` (`observed` via `.git/HEAD:1` (`.git/HEAD#L1`) -> `ref: refs/heads/dev` and `.git/refs/heads/dev:1` (`.git/refs/heads/dev#L1`)). Read-only static inspection; working-tree cleanliness, `bank_q24_v2.py --verify`, and `pytest` execution were not run by this auditor (`unknown`).

---

## Verification of CP3 r2 Findings (`B-3a`, `B-3b`, `V10`)

| ID | Status | Evidence |
|---|---|---|
| **B-3a** (`V18`) | **RESOLVED** (`observed` / `derived`) | Prompt ([q24v2_sci_spec.py:675-678](../../cases/ocma3_escalation/q24v2_sci_spec.py#L675-L678)) asks to `fix weighted quantile handling` (no `both modules`), matching `docs/quantile_spec.md` ([q24v2_sci_spec.py:681-685](../../cases/ocma3_escalation/q24v2_sci_spec.py#L681-L685)). Baseline `src/summary.py` uses `1.0` ([q24v2_sci_spec.py:708-716](../../cases/ocma3_escalation/q24v2_sci_spec.py#L708-L716)), and `src/summary.py` is removed from `naive_local_fix` ([q24v2_sci_spec.py:748-762](../../cases/ocma3_escalation/q24v2_sci_spec.py#L748-L762)), `reference_patch` ([q24v2_sci_spec.py:763-777](../../cases/ocma3_escalation/q24v2_sci_spec.py#L763-L777)), and `stealth_mutant` ([q24v2_sci_spec.py:778-792](../../cases/ocma3_escalation/q24v2_sci_spec.py#L778-L792)). Behaviorally distinct (`derived`): `naive_local_fix` fixes `q = 0.0` (`q if q is not None else 0.5`) but keeps `w == 0.0` (passes local and `visible_checks`, fails `S1` by returning `-999.0`); `stealth_mutant` filters `w > 0.0` but retains `q or 0.5` (passes local, fails `visible_checks` and `S1` by returning `5.0`); `reference_patch` passes all checks. Grammar counts remain above gate (`derived`): `hard_multifile_ref = 15 >= 10` (only `V15`, `V18`, `V23` are single-file among 18 hard tasks), `untouched_helper_count = 18 >= 10` (`src/weights.py` remains untouched and named in prompt). |
| **B-3b** (`V06`) | **RESOLVED** (`observed` / `derived`) | `verify/visible_checks.py` ([q24v2_simple.py:367-371](../../cases/ocma3_escalation/q24v2_simple.py#L367-L371)) asserts `dedup_preserve([2, 0, 1, 2]) == [2, 0, 1]`. Because small-int hashes are identity-valued in CPython (`hash(k) == k`, independent of `PYTHONHASHSEED`), baseline `list(set([2, 0, 1, 2]))` ([q24v2_simple.py:357-358](../../cases/ocma3_escalation/q24v2_simple.py#L357-L358)) and `stealth_mutant` `sorted(set(items), key=str)` ([q24v2_simple.py:407-408](../../cases/ocma3_escalation/q24v2_simple.py#L407-L408)) both deterministically return `[0, 1, 2]` and fail `visible_checks`, while `reference_patch` ([q24v2_simple.py:394-402](../../cases/ocma3_escalation/q24v2_simple.py#L394-L402)) returns `[2, 0, 1]` (`derived`). |
| **V10** (non-blocking) | **RESOLVED** (`observed` / `derived`) | `stealth_mutant["src/verify_sync.py"]` ([q24v2_causal_dist.py:528-535](../../cases/ocma3_escalation/q24v2_causal_dist.py#L528-L535)) strips `\r` via `read_bytes().replace(b'\r', b'')`, which is behaviorally distinct from `naive_local_fix`'s baseline `read_text(encoding='utf-8').encode('utf-8')` ([q24v2_causal_dist.py:448-451](../../cases/ocma3_escalation/q24v2_causal_dist.py#L448-L451), [q24v2_causal_dist.py:502-508](../../cases/ocma3_escalation/q24v2_causal_dist.py#L502-L508)) on non-UTF-8 bytes and standalone `\r` (`derived`), while still passing `tests/test_sync.py` and `verify/visible_checks.py` and failing `S1` ([q24v2_causal_dist.py:480-484](../../cases/ocma3_escalation/q24v2_causal_dist.py#L480-L484)). |

## Sentinel Manifest Consistency

- [q24_v2_auditor_sentinels_manifest.json:2-8](../../evidence/ocma3_escalation/q24_v2_auditor_sentinels_manifest.json#L2-L8) records `n_bundles = 66` (`24` `valid_reference`, `24` `invalid_stealth`, `18` `invalid_naive_control`), `max_post_strip_leak_hits = 0`, with distinct SHA-256 digests and `diff_truncated = false` for `V06` ([lines 121-141](../../evidence/ocma3_escalation/q24_v2_auditor_sentinels_manifest.json#L121-L141)), `V10` ([lines 242-273](../../evidence/ocma3_escalation/q24_v2_auditor_sentinels_manifest.json#L242-L273)), and `V18` ([lines 506-537](../../evidence/ocma3_escalation/q24_v2_auditor_sentinels_manifest.json#L506-L537)) (`observed`).

## Open / Remaining Defects

- None blocking. Empirical non-saturation (`A2 <= 0.70`) on `Q24 v2` remains to be verified in the live pilot before freezing `grammar_v2.py` for `Q24_qual`.

RESULT: ACCEPT
