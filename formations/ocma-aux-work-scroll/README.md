# Interoperable Work Scroll Contract (`ocma-aux-work-scroll`)

**Status:** Canonical minimal work-scroll specification (`ocma/formations/ocma-aux-work-scroll/README.md`, `tools/work_scroll.py`).
**Scope:** Reuses existing block receipts and execution traces as append-only JSONL records; **not** a parallel task tracker and **never** replaces authoritative repository state (`artifacts/state.md`, git history, or primary evidence).

## 1. Design Principles

1. **Reuse over duplication:** Adapt existing block receipts, execution traces, and `state.md` stamps into scroll records referencing primary evidence rather than copying payloads.
2. **Unknown stays unknown:** Omit or set optional fields (`costs`, `failures`, `owner_interventions`, `feedback`) to `null` when unmeasured; never invent metrics or force feedback.
3. **Append-only & idempotent:** Every record has a deterministic `event_id`; re-appending an existing `event_id` is a safe no-op (`False`) and never overwrites prior records.
4. **Privacy boundary:** Public exports (`visibility="public"`) must exclude `visibility="private"` records and must contain zero local host paths (`/home/`, `/Users/`, `/mnt/`, `C:\`, `D:\`) or private-repository references (`hnxj/jynx`, `hnxj/jarness`).
5. **Observational vs. comparative:** Natural scroll summaries are strictly `observational_non_comparative`; they nominate workflow improvements without substituting for controlled comparative validation.

## 2. Minimal JSONL Schema

### Required fields
- `event_id` (`str`): Stable deterministic identifier (e.g. `canonical_event_id(project, result_rev, objective)`).
- `project` (`str`): Public or internal project identifier (e.g. `"jaxfne"`, `"ocma"`).
- `objective` (`str`): Concise statement of the work block or campaign objective.
- `baseline_rev` (`str`): Starting commit SHA, tag, or `"unknown"`.
- `result_rev` (`str`): Resulting commit SHA, tag, or release revision.
- `outcome` (`str`): One of `accepted`, `completed`, `partial`, `blocked`, `failed`, `unknown`.
- `evidence_refs` (`list[str]`): Non-empty list of resolvable primary evidence locators.
- `visibility` (`str`): `"public"` or `"private"`.

### Optional fields (`null`/omitted when unknown)
- `formation` (`str | null`): Formation or workflow used (e.g. `"PREE+GDSS"`).
- `timestamp_utc` (`str | null`): ISO-8601 UTC timestamp if recorded.
- `costs` (`dict | null`): Measured cost ledger (`usd`, `tokens`, `wall_s`, etc.); `null` when unmeasured.
- `failures` (`list[str] | null`): Observed dispatch, gate, or execution failures.
- `owner_interventions` (`int | null`): Count of owner decisions required during the horizon.
- `feedback` (`str | null`): Optional transferable observation or workflow nomination.
- `source_record` (`str | null`): Locator of the adapted source trace or receipt.
- `phase` (`str | null`): Optional transition phase (`plan`, `attack`, `defend`, `vote`, `execute`, `verify`, `simplify`, `seal`, `inspect`, `freeze`). Note: `"vote"` is an optional adapter phase strictly for interoperability with external scored-decision runners, not mandatory OCMA voting infrastructure.
- `prev_hash` (`str | null`): Optional parent hash (`"GENESIS"` for the first chained block, else 64-char lowercase SHA-256 hex of the preceding record's `block_hash`).
- `block_hash` (`str | null`): Optional canonical SHA-256 digest of the record (excluding `block_hash`, including `prev_hash`).

## 3. Hash-Chained PREE–GDSS Work Chain (Optional Audit Mode)

For tamper-evident PREE–GDSS transition logs without introducing external dependencies or a parallel tracker, `tools/work_scroll.py` provides:
- `append_chained_scroll(path, scroll)`: validates schema and privacy rules, refuses to chain onto legacy unchained tails, enforces idempotent `event_id` deduplication, links `prev_hash -> block_hash` under file lock with `fsync`, and returns the chained record.
- `verify_scroll_chain(path)` (CLI: `python3 tools/work_scroll.py verify <path>`): checks JSONL validity, duplicate `event_id`, `GENESIS` root, `prev_hash` linkage, and exact SHA-256 recomputation (`ok: true`, exit `0`; tampered/reordered/missing links exit `1`).

Legacy unchained JSONL files written via `append_scroll` remain fully supported and omit `phase`, `prev_hash`, and `block_hash` when `null`. Natural summaries remain strictly `observational_non_comparative`.
