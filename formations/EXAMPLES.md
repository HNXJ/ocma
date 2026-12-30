# Adaptive Formation Acceptance Examples

Concrete acceptance examples illustrating the contract in [README.md](README.md) across `PREE` and `GDSS`. These examples test protocol semantics and boundary behavior; they are not empirical performance claims.

## 1. GDSS Nomination and Endorsement (Deduplicated, No Voting Infra)

- **Scenario:** During a `PREE · Medium` block implementing a pipeline module, a read-only `reviewer` observes repeated suite failures caused by duplicate policy definitions across two rule files. Separately, an execution worker hits stale relative paths in two sibling configs blocking the same check.
- **Required behavior:**
  1. Because the `reviewer` is non-writing, it reports an evidenced `GDSS` nomination (`drift` + `friction`, citing exact paths, commit SHA, and failing output) to the `keeper` / dispatcher rather than editing stacks itself.
  2. The `keeper` records one canonical item on `artifacts/open_stack.md` (say `P-12`) with its matching repair todo `task-dedup-policy` on `artifacts/todo_stack.md` and tags it as a `GDSS` candidate.
  3. The worker's independent observation attaches to `P-12` as a deduplicated endorsement citing the sibling config evidence. No numeric tally, ballot box, or separate tracker is created; the endorsement raises inspection priority at the block boundary rather than establishing truth.

## 2. Adaptive Block Transition Chain and Role Separation

Illustrative sequence showing non-fixed alternation, effort escalation/de-escalation, worker/block effort distinction, and boundary role split:

- **Chain:** `B1 PREE · medium` (bounded scaffolding) -> `B2 PREE · extra high` (consequential numerical kernel refactor with subtle invariants) -> `B3 PREE · medium` (targeted unit tests on stable API; de-escalated) -> `B4 GDSS · medium` (triggered by evidenced `P-12` duplication/friction) -> `B5 PREE · high` (execute strengthened roadmap).
- **Sample boundary receipt (`B4` -> `B5`):**
  - `block ID`: `B4`
  - `formation`: `GDSS`
  - `effort`: `medium` (block-level reasoning effort; execution workers remained bounded Haiku-tier tasks)
  - `focus`: Consolidate duplicated policy home and remove brittle config indirection (`P-12`, `task-dedup-policy`)
  - `baseline / result SHA`: `a1b2c3d` -> `d4e5f6a`
  - `verified delta`: Eliminated 2 duplicate rule blocks (-640 B); `pytest` 49 passed, 0 failed; red-first policy-home guard added and verified
  - `cost if measured`: `unknown` (token telemetry not enabled in local runner)
  - `evidence`: `reviewer` (non-writer) ran `pytest` and policy-home guard on `d4e5f6a` and returned `VERDICT: ACCEPT` (0 findings)
  - `failures / blockers`: `none`
  - `stack changes`: `keeper` closed `P-12` and deleted `task-dedup-policy` from `todo_stack.md`; preserved receipt in `state.md`
  - `next`: `orchestrator` selects `B5 PREE · high` focused on cross-module integration invariant checks — rationale: friction removed; remaining integration edge cases carry high correctness risk, justifying `high` effort

## 3. Terminal States (`COMPLETE`, `BLOCKED`, `DEFERRED_TO_OWNER`)

At a block boundary, `orchestrator` terminates the chain instead of spinning when one of three states holds:

- **`COMPLETE`:** All target goal checks and mandatory gates pass at result SHA (`VERDICT: ACCEPT`), `open_stack.md` has no unresolved in-scope items, and no ready `todo_stack.md` work remains. Receipt records `next: COMPLETE` with final SHA and verified check summary.
- **`BLOCKED`:** Ready progress is stopped by an external dependency or unresolved gate failure outside agent authority (e.g., upstream dataset inaccessible or external CLI binary failing `--version`). `keeper` records the blocker with exact command/error evidence on `artifacts/open_stack.md`; `orchestrator` declares `next: BLOCKED` and stops rather than retrying blindly.
- **`DEFERRED_TO_OWNER`:** Only owner-reserved actions remain (`owner-reserved boundaries`: editing `goal_stack.md`/`fact_stack.md`, relaxing scientific acceptance criteria, pushing `main`, publishing/tagging, or unrecoverable deletes). `keeper` logs the ranked options with evidence on `open_stack.md`; `orchestrator` emits `next: DEFERRED_TO_OWNER` naming the exact owner decision required.

## 4. No-op GDSS (Stop Rule Verification)

- **Scenario:** A nomination cites `overflow` because the repository gate suite takes 18 seconds per run and includes cross-file schema assertions.
- **Required behavior:**
  1. `GDSS · low` (or `medium`) executes **Ground** and **Diagnose**: inspects runtime breakdown, existing tests, and whether any test duplicates another or can be safely narrowed without dropping invariant coverage.
  2. Investigation shows every check enforces a distinct required invariant and removing any assertion would pass a known planted defect (negative control).
  3. **Stop rule triggers:** No material defensible correction remains. The block makes zero edits to code, tests, or rules (never weakens gates for speed), `reviewer` confirms unchanged baseline SHA and clean gate run, `keeper` closes the false-positive nomination on `open_stack.md` with the negative-control evidence and records a no-op receipt (`verified delta: none — no-op GDSS; gates unchanged`), and `orchestrator` transitions back to `PREE` on the top ready item (or a terminal state if none remain).

## 5. `ocma-xpree-xgdss` Uniform Hydrogen Swarm Block and Receipt

- **Scenario:** Under `OCMA-1` Arm 4 (`ocma-xpree-xgdss`), a repo has two independent bounded defects (a portability path bug and a stale doc reference). Every agent in the block runs on the same uniform hydrogen-class (small-footprint) substrate (`extended` context tier).
- **Required behavior:**
  1. **`xPREE` dispatch:** *Strategist* (`orchestrator`) issues exact bounded packets with `extended`-tier scaffolding; non-writing *Falsifier* (`critic`) checks negative controls before execution; two *Builder* (`worker`) lanes land red-first tests and minimal diffs inside isolated worktrees.
  2. **Blind peer evaluation & arbitration:** Two independent non-writing *Auditor* (`reviewer`) instances score each worker diff/report blindly against `W8` (`method/work_ontology.md`), citing `path:line` locators. Executable L1/L2 checks (`pytest`, workspace hygiene gate) pass on both diffs (`W = 0.88`, zero `-1`); Krippendorff's alpha against the 1000-draw shuffled null is reported (`pre-feedback`).
  3. **Boundary & adaptive `xGDSS` trigger:** *Synthesizer* (`keeper`) merges passing lanes and records the 11-field receipt (`substrate: small-footprint-model`, `context_tier: extended`, `active_mindsets: [Strategist, Builder, Falsifier, Auditor, Synthesizer]`, `W8_summary: mean 0.88, min factor 0.6`, `alpha_vs_null: recorded`). Because *Auditor* also logged duplicated helper code (`Overflow`), `orchestrator` schedules a bounded `xGDSS` block where *Reductivist* (`helper`) consolidates the helper with matched L1/L2 regression parity.

## 6. Natural GDSS case: a file migration replayed against part of its move ledger (2026-12-08)

Observed in a consumer repository, not constructed (consumer baseline withheld under the empirical firewall; the fold and check scripts are kept in that repository's scratch). Methodological content only; no scientific result is involved.

- **Setup:** A tree reorganisation moved tracked files by `git mv` and recorded every move as a row of an append-only ledger (`old_prefix, new_prefix, move_sha, kind`). Gitignored inputs in one long-lived checkout were never moved. Later commits renamed folders again: one folder was renamed to a new id while a new folder took the old name, and a set of folders moved to another draft. The ledger held all of these rows.
- **Failure (drift):** The 1,587 leftover ignored files were placed by replaying only the first two phases of the move tables, not the whole ledger. Folding the whole ledger later moved 1,308 of them. Observed after the partial replay: `git status --ignored` listed old receipts inside the folder whose name had been reused, beside the new folder's producer. Test collection in that checkout aborted at import (`INTERNALERROR`): a placement check found folders on disk that its map did not list.
- **Root cause:** The migration replayed only part of the ledger, so its target set was the layout of an intermediate commit, not of HEAD. The integrity checks (byte equality, no overwrite) passed because they test only whether a file arrived intact at a path that did not collide; neither had a placement counterpart.
- **Correction:** Each placed path was folded through every ledger row in order. The 1,308 paths whose fold differed from where they had been placed were moved with sha256 verification, after a one-file trial; the run would have stopped before any move if a target existed. Emptied folders were pruned.
- **Verification:**
  - Fixed point: a second fold moved 0 of the 1,308 final paths.
  - Placement: 0 files remain at a placed path; 1,307 final paths exist. The one absent path is a placeholder file the migration dropped on purpose.
  - The gate that failed now passes: test collection, which runs the placement check at import, aborted before the fix and returned rc 0 after it.
  - The targets are ignored, and `git status` is unchanged apart from untracked files that were already there.
- **Transferable rule:** A move ledger is a function to apply to a fixed point, not a list of phases. Before placing any path, compute `final(p) = fold(ledger, p)` and assert `final(final(p)) == final(p)`. Pair every integrity check (hash, no overwrite) with a placement check against HEAD's layout.
- **GDSS delta:**
  - Diagnosed: `drift` (target set = an intermediate commit) and `underflow` (no fixed-point assertion; integrity checks without a placement counterpart).
  - Bounded correction: re-placement through the folded ledger.
  - Cost before: not measured (qualitatively, one blocked test suite in one checkout). Cost after: not measured.

### Example 6: Circular Tournament Sweep (`ocma-tournament-preegdss/README.md`)

- **Trigger:** Project-wide quality, alignment, and simplification sweep across a multi-zone research repository (`ocma-tournament-preegdss`).
- **Execution:**
  1. *Ground & Map (`root -> leaves`):* Grounded against live remote SHAs; mapped canonical roots (`scripts/`, `src/`), intermediate modules (`knowledge/`, `artifacts/`), and frontend deliverables (`PDF`, `README.md`).
  2. *Diagnose & Simplify (`GDSS`):* Independent read-only diagnostics flagged a fail-open `git diff` error in a push gate/secret scanner, an unsourced count in the manuscript, stale index/handoff pointers, and a misplaced archived brief.
  3. *Execute & Verify (`PREE`):* Applied red-first tests + fail-closed fixes, rebuilt the 5-page PDF, archived the superseded brief, preserved `OWNER_HELD` `fact_stack.md`/`goal_stack.md`, and passed all local gates (`367 + 86` passed, `PASS`).
- **Quality-calibrated convergence:** An already-clean figure source file received `0` edits (`No-op stop rule`).

## 7. `ocma-research` Bounded Loops ([ocma-research/README.md](ocma-research/README.md))

**Science track** ([ocma-research-science/README.md](ocma-research-science/README.md)):
- **Setup:** Non-NWB dataset $D$ + metadata $M$ + literature $L$ -> `jnwb_convert(D, M)` -> $S_0 = (D_{\mathrm{explore}}, D_{\mathrm{confirm}}, M, L, C, H)$.
- **Round 0:** $R_0 = f(S_0)$ passes deterministic L1/L2 checks; package $P_0$ sent to $n = 3$ independent reviewers -> $E_0 = (\text{ACCEPT}, \text{REVISE}, \text{ACCEPT})$.
- **Attack:** reviewer 2 names a violation of kind `rule`: the protocol requires a shuffle control and `analysis.py` has none. Reviewer 3 names one of kind `definition`: the contrast cannot separate adaptation from expectation.
- **Defence & ruling:** the author concedes the first and adds the control. The author rebuts the second with the matched-position block that separates the two; a third agent opens the block, finds it, and dismisses the attack. It costs no points.
- **Update & gate:** $S_1 = U(S_0, R_0, P_0, E_0)$ carries the new control, re-checked by a non-writer, and a preserved null secondary hypothesis -> Round 1 yields unanimous `ACCEPT` (or hits $t = T_{\max}$ and escalates with dissent) -> Step 9 human review of compact frontend digest and decision letter.

**Mathcode track** ([ocma-research-mathcode/README.md](ocma-research-mathcode/README.md); numbers illustrative):
- **Setup:** Speed up an ODE integrator in package $K$ at a pinned commit; baseline suite green; precision policy float64; $T_{\mathrm{held}}$ = three full-scale network workloads never used for tuning.
- **Verification:** L1 suite green, public API unchanged; L2 convergence order and a manufactured solution match within tolerance; L3 on $T_{\mathrm{held}}$ reports `1.8×` (95% CI over 10 runs, compile time separate) with no accuracy change, and a downstream suite passes -> reviewers' NaN-input test exposes a guard gap -> fixed from a failing test -> unanimous `ACCEPT` -> release stays with the owner.
- **An optimality attack with no paper in sight:** a lag-correlation routine is correct but loops over every lag of $n$ signals of length $n$, $O(n^3)$. The attacker names the violation (`objective`: the same result at the lowest known cost) and shows the FFT route, $O(n^2 \log n)$. The author concedes; the repair must match the loop to the declared tolerance and show the new scaling at three sizes before it counts. A second attack, that the FFT wraps around, is rebutted by the zero-padding line and dismissed. This record is the worked fixture of `tools/test_review_record.py`.

**Literature track** ([ocma-research-literature/README.md](ocma-research-literature/README.md); numbers illustrative):
- **Setup:** Question $Q$ + protocol $\Pi$ frozen at a commit; seed papers and a 20% duplicate-extraction subset fixed before screening.
- **Verification:** L1 finds one reference that does not support its claim -> removed; L2 $\kappa = 0.81$ on the subset; L3 leave-one-out flips one conclusion -> its certainty is graded low and Main says so -> Step 9 human review.
- **Attack:** "Section 3 lists eleven studies one after another and never says what they share" (`objective`: the review promised a synthesis). Conceded; the section is rebuilt around the one pattern the studies agree on and the two that disagree with it.

## 8. Hash-Chained PREE–GDSS Work Chain & Collaborative Council with Localized-Defect Freeze

Illustrative protocol walkthrough combining `append_chained_scroll`, `verify_scroll_chain`, and the council extensions in [ocma-autofleet/README.md](ocma-autofleet/README.md). This example checks protocol semantics only; it makes no empirical performance claim.

- **Mechanical-gate-first contract:** Before any prose review starts, the coordinator runs the local test suite and portability guard against the pinned candidate revision. A failing mechanical gate returns the lane to `execute` without spending qualitative review effort.
- **Disjoint parallel lanes:** Three writers operate in separate isolated clones with non-overlapping file sets (e.g., `tools/work_scroll.py`, `tools/review_record.py`, and `formations/EXAMPLES.md`). Each lane records its own commit hash, file scope, and check output.
- **Baseline-vs-`HEAD` regression catch:** A non-writing reviewer compares candidate `HEAD` against the baseline revision and flags a new regression that passed in baseline. The regression is assigned a blocking attack record before integration proceeds.
- **Hash-chained work scroll:** Each phase transition (`plan` -> `execute` -> `verify` -> `freeze`) appends an immutable JSONL record via `append_chained_scroll`, linking `GENESIS` -> `block_hash` with SHA-256 over canonical sorted JSON. Running `python tools/work_scroll.py verify <chain.jsonl>` confirms linkage, unique `event_id` values, schema validity, and public privacy boundaries (exit 0).
- **Localized-defect freeze:** When one lane fails a mechanical check or exposes a bounded defect while sibling lanes remain green, the coordinator freezes only the failing lane (`phase: "freeze"`), preserves unaffected lanes intact, and stops further edits to the frozen scope until a targeted red-first repair passes verification.
