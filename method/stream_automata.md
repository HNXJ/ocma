# Stream Automata (`ocma-stream-automata`)

`tools/automata.py` runs adaptive `PREE`/`GDSS` execution across extended autonomous horizons using standard-library Python `>=3.11` and existing `artifacts/` control stacks (`goal_stack.md`, `open_stack.md`, `todo_stack.md`, `state.md`). It creates no permanent roles, no parallel trackers, and no voting infrastructure.

## Canonical Terminal States

All horizon and automata components share one five-state terminal enum (plus non-terminal `CONTINUE`):

- `COMPLETE` — all active authorized goal checks and actionable items are satisfied.
- `ALL_REMAINING_OWNER_BLOCKED` — only owner-reserved decisions, owner holds (`posture: frozen`), or proposed/unauthorized goals remain.
- `WAITING` — only externally blocked items remain.
- `RESOURCES_EXHAUSTED` — remaining budget is exhausted (`<= 0` or `ExpenditureGuard` cap reached).
- `NO_POSITIVE_VALUE_ACTION` — safe peak-checkpoint standby when `goals_complete is False`, a non-owner-reserved vote ends with no actionable items left, or `status` finds unchecked checklist items / active goals under `posture: maintenance_only`.

Legacy aliases (`OWNER_BLOCKED`, `CONVERGED_PEAK`, `BUDGET_EXHAUSTED`) map deterministically to the canonical states above.

## Operating Loop

1. **Sync (`status`):** `python3 tools/automata.py status --repo <repo> [--ledger <jsonl>] [--owner-aliases a,b]`.
   - Replays the hash-chained JSONL ledger read-only for crash recovery, checks `sibling_temp_branches`, excludes proposed/unauthorized goals from elaboration, and returns an advisory mode:
     - `NO_FORMATION` (single reversible local item),
     - `PREE` (first-order goal advancement / creation),
     - `GDSS` (evidenced defect, failure streak, tampered chain, or recurring lesson promotion),
     - `STOP` (canonical terminal state).
2. **Conservative Exploration (advisory):**
   - `exploit` (`streak < 2`), `explore_low` (`streak == 2`), `explore_moderate` (`streak >= 3`).
   - `paused_non_stagnation` never treats owner holds, missing resources, completed objectives, or ordinary waiting as stagnation.
3. **Decide (`vote`):** Conditional 100-point scored voting with noncompensatory hard vetoes (`owner_reserved`, failed gates, missing authority), optional `--baseline`, `--min-margin`, `--require-verified`, `--min-families`, `--complexity-weight`, and `--min-voter-floor`.
4. **Execute, Verify, and Checkpoint (`record`, `verify-ledger`, `export-scroll`):**
   - Verify risk-matched gates (`S_code`: full gates + non-writer reviewer; `S_docs`/`S_state`: deterministic gates + non-writer diff read).
   - Hash-chained JSONL ledgers and `WorkScroll` exports share one single implementation in `tools/work_scroll.py` (fail-closed privacy firewall on `--visibility public`).
5. **Unlimited Stream Continuity:**
   - Check in on a bounded idle-resume cadence (e.g., every 10 minutes while authorized work exists).
   - Degrade cleanly to read-only health/drift checks (`$0.00` paid calls) once at a peak checkpoint.
   - Persist stream state (`stream_id`, `checkpoint_sha`, `creative_cycles_done`, `handoff_cursor`) inside the hash-chained ledger rather than session memory.
   - Size parallel lanes with `ocma-autofleet` (`n = max(0, min(n_work, n_host, n_quota, n_review, n_owner))`).

## Self-Improvement Triggers & Proposal Lifecycle (Prospective — Planned)

The planned next step (not yet implemented in `tools/automata.py`) adds `propose`, `verify-proposal`, and `retire-check` on top of the current `record --event lesson` and `lessons` commands:

- **Evidence-bound triggers:** `recurring_lesson` (`>= 2` prose-layer lessons without a `validator`/`test` gate), `stagnation` (`>= 2` non-advancing blocks), `repair_regression`, `evaluator_defect`, or `claim_card_threshold` (`>= 10` structured claim cards).
- **Lifecycle:** `PROPOSED -> VERIFIED_CANDIDATE -> REVIEWED -> APPLIED | AWAITING_OWNER | RETIRED`.
- **Fail-closed guards:** refuses any target touching sealed manifests (`B5_SEAL_MANIFEST.json`, `V2_SEAL_MANIFEST.json`); requires isolated red-first/green/regression verification and a closed non-writer `tools/review_record.py` receipt.
- **Authority split:** reversible local `validator`/`test` gates apply after verification and review; `formation`, `rule`, and public API changes pause at `AWAITING_OWNER`.
- **Auto-retirement:** `retire-check` flags `RETIRE_CANDIDATE` when verified catches stay below `min_catches` across `window_blocks` (default `3` comparable blocks).

## Owner Alias Configuration

`tools/automata.py` defaults to `("owner",)`. Projects using custom owner identifiers pass `--owner-aliases` or set `OCMA_OWNER_ALIASES=owner,lead` without hardcoding names into public code.
