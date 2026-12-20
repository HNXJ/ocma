# OCMA-3 Checkpoint 1 Methodological Review — Round 3 (2026-12-04)

- **Reviewed SHA:** `d21f41a297a6ea54ae0b94047e84bc8953c7c362`
- **Model:** `gemini-4-neon-high` (`agy`, read-only, `42s`)
- **Disposition:** `RESULT: ACCEPT`

Verified at `ocma/dev@d21f41a297a6ea54ae0b94047e84bc8953c7c362` (`observed` via `.git/HEAD` (`.git/HEAD#L1`) and `.git/refs/heads/dev` (`.git/refs/heads/dev#L1`)). The Round 2 blocking defect and both minor nits from [neon_p1_p2_method_review_r2_2026-12-04.md](../../evidence/ocma3_escalation/neon_p1_p2_method_review_r2_2026-12-04.md#L22-L26) / [L43-L45](../../evidence/ocma3_escalation/neon_p1_p2_method_review_r2_2026-12-04.md#L43-L45) are resolved:

1. **`Q18_cp_mc_media_neg` prompt alignment — PASS (`observed`/`derived`):**
   - Prompt ([q24_contract.py](../../cases/ocma3_escalation/q24_contract.py#L133-L135)) now specifies per-offer effective `q` from the most specific matching range (`type/subtype > type/* > */*`, same-specificity ties broken by highest `q`), excludes effective `q == 0.0`, and selects across offers by highest effective `q` (tie-broken by earliest index in `offers`), returning `None` if no offer matches.
   - Matches `Q18-D1` (`tests/_frozen_q18.py`, [q24_contract.py](../../cases/ocma3_escalation/q24_contract.py#L167-L169)): `'application/json'` gets effective `q = 1.0` (`*/*`) vs `'text/html'` effective `q = 0.5` (`text/html`), selecting `'application/json'`; `'text/html;q=0, text/*;q=0.8'` assigns `'text/html'` effective `q = 0.0` (excluded) and selects `'text/plain'`.
   - Matches `reference_patch` ([q24_contract.py](../../cases/ocma3_escalation/q24_contract.py#L210-L234)): sorts per-offer matches by `(specificity, q)` descending (`L226`), filters `q_eff <= 0.0` (`L228-L229`), and maximizes `(q_eff, -idx)` (`L230-L233`).

2. **`auditor_v2.py` regex & alias nits — PASS (`observed`):**
   - `V3_ARM_LEAK_RE = (_V3_CASE_INSENSITIVE_RE, _V3_CASE_SENSITIVE_RE)` is exported at [auditor_v2.py](../../cases/ocma3_escalation/auditor_v2.py#L37), resolving the naming match with [EVAL_PROTOCOL.md](../../formations/ocma-evidence-escalation/EVAL_PROTOCOL.md#L26).
   - `_DIFF_FORBIDDEN_PATH_RE` at [auditor_v2.py](../../cases/ocma3_escalation/auditor_v2.py#L38) removes the redundant inner `^` and adds `diff --git a/` coverage: `r"^(?:--- a/|\+\+\+ b/|diff --git a/)(?:verify/|tests/_frozen_)"` (`re.MULTILINE`), enforced by both `count_v3_arm_leak_hits` ([L56](../../cases/ocma3_escalation/auditor_v2.py#L56)) and `make_bundle_v3` ([L73-L74](../../cases/ocma3_escalation/auditor_v2.py#L73-L74)).

RESULT: ACCEPT
