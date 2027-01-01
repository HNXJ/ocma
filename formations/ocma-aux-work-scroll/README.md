# Interoperable Work Scroll Contract (`ocma-aux-work-scroll`)

**Status:** Canonical v1 contract (`tools/work_scroll.py`). Reuses block receipts as append-only JSONL; **not** a parallel task tracker and never replaces `artifacts/state.md`, git history, or primary evidence.

## Principles
1. **Reuse & unknown-stays-unknown:** Reference primary evidence; leave unmeasured optionals `null`.
2. **Append-only & idempotent:** Deterministic `event_id`; duplicate appends are no-ops (`False`).
3. **Privacy boundary:** `visibility="public"` excludes `private` records and rejects local paths (`/home/`, `/Users/`, `/mnt/`, `C:\`, `D:\`) and private repos (`hnxj/jynx`, `hnxj/jarness`).
4. **Observational only:** Summaries are `observational_non_comparative`, never controlled proof.

## Minimal JSONL Schema
- **Required:** `event_id`, `project`, `objective`, `baseline_rev`, `result_rev`, `outcome` (`accepted|completed|partial|blocked|failed|unknown`), `evidence_refs` (non-empty `list[str]`), `visibility` (`public|private`).
- **Optional (`null`/omitted):** `formation`, `timestamp_utc`, `costs` (`dict`), `failures` (`list[str]`), `owner_interventions` (`int`), `feedback` (`str`), `source_record` (`str`), `phase` (`plan|attack|defend|vote|execute|verify|simplify|seal|inspect|freeze`; `"vote"` is interoperability-only), `prev_hash` (`"GENESIS"` or 64-char lowercase hex SHA-256), `block_hash` (canonical SHA-256 excluding `block_hash`).

## Hash-Chained Audit Mode
- `append_chained_scroll(path, scroll)`: validates schema/privacy, refuses legacy unchained tails, deduplicates `event_id`, links `prev_hash -> block_hash` under flock + `fsync`.
- `verify_scroll_chain(path)` (`python3 tools/work_scroll.py verify <path>`): verifies JSONL, duplicate `event_id`, `GENESIS` root, `prev_hash` links, and SHA-256 digests (`exit 0` clean; `exit 1` tampered). Legacy unchained `append_scroll` files remain supported.
