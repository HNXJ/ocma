# OCMA Autofleet v1: Resource-Sized Fleet

- **Formation:** `ocma-autofleet` v1 (2026-12-27) · **Shared contract:** [formations/README.md](../README.md) · **Epistemic status:** **unvalidated until empirically measured**.
- **Scope:** Software or creative work with fixed owner goals, disjoint writable files, and failing-capable checks (science keeps to [ocma-research](../ocma-research/README.md)). One round = one `PREE`/`GDSS` block; ends only when every started lane is reviewed and joined/sent back. Counting `n` again does not end it. Adds no permanent roles, no voting infrastructure, no parallel tracker.

## Sizing Formula & Limits
Orchestrator recomputes `n` at start, lane end, and resource change, and starts `max(0, n - running)` writers:

`n = max(0, min(n_work, n_host, n_quota, n_review, n_owner))`

| Limit | Rule |
|---|---|
| `n_work` | `running` + ready tasks sharing no writable files or unmet dependencies. |
| `n_host` | `running` + min floor across RAM/CPU/VRAM/disk of `(free - reserve - declared_unused) / peak_per_lane`. Heavy jobs still use host queue. |
| `n_quota` | `running` + lanes payable above 20 % reserve per model account (`1` at a time while allowance/cost is unknown). |
| `n_review` | `2 * reviewers - waiting`. `reviewers` (>=1) named before first writer starts; `waiting` counts lanes awaiting review or join. |
| `n_owner` | Owner's writer cap; without one, at most 2 reviewers run and `n_owner = 3 - reviewers` (shared 3-lane cap). |

**Repairs come first:** returned lanes take the next writer slot before new work; `n_work` and `n_review` never hold it back (even at `n = 0`); the host, the accounts, and the owner's cap still do. Grow beyond peak only one lane at a time after a join; shrink by not refilling; at `n = 0`, repair/review/join/seal only.

| Writers | Shape |
|---|---|
| 1 | 1 agent (computes `n`, keeps state) + 1 reviewer |
| 2–3 | 1 orchestrator/conductor + 1–2 reviewers |
| 4–8 | orchestrator + conductor + performers/workers + 2–4 reviewers |
| >8 | Homogeneous checked tasks only: trial of 2 -> owner view -> 5–6; keep best |

## Roles, Lane Lifecycle & Handover
- **Roles:** `orchestrator` (packets, `n`, models, no code), `conductor`/`keeper` (sole joiner, stacks, lane table; reviewer takes over if sole orchestrator/conductor stops), `reviewer` (non-writer, runs checks + plants fault, `ACCEPT`/`REVISE`), `performer` (hard lane), `worker` (bounded cheap lane; escalate after 2 fails), `helper` (newcomer UX check).
- **Lane lifecycle:** (1) **Packet** (goal, SHA, write scope, check, resource peak, limits) -> (2) **Claim** (empty commit on `_temp_<task>` with unique id; A push that is rejected means that the lane belongs to someone else: stop.) -> (3) **Work** (1 writer, 1 clone, 1 branch; push checkpoints) -> (4) **Finish** (fresh-clone check + observed/inferred/unchecked report) -> (5) **Review** (independent check; after repair, an old `ACCEPT` does not carry over) -> (6) **Join** (one at a time onto integration branch; runs the full check on exactly that commit, and pushes only when it passes and the branch has not moved; conflict resolution re-read by reviewer) -> (7) **Close** (delete task, merged branch, clone).
- **Limits & handover:** Spread writer/reviewer across accounts; stop starting new work at 20 % reserve and push/hand over. Take over stale lanes only after 2 h idle, dead agent, and empty queue via empty commit (never rewrites what is there; returning writer stops). Keep one lane table (`branch`, `commit`, `state`: `building`/`needs review`/`needs repair`/`ready to join`/`blocked by`, `last check`, `next step`) in the repo handover page.
- **Stop:** `COMPLETE` (`COMPLETE`) · `ALL_REMAINING_OWNER_BLOCKED` (`DEFERRED_TO_OWNER`) · `RESOURCES_EXHAUSTED` (`BLOCKED`). Two rounds without a joined lane trigger `GDSS` on the fleet; a third failed round stops `BLOCKED`. Keeps `owner-reserved boundaries`.
- **Receipt & precedent:** Emit 11-field receipt + 5 limits, `n`, joined/returned counts, measured cost. Observational precedent (2026-12-27, unreceipted): 6/7 lanes sent back on first review; 5 agents stopped by one account limit; unpushed work required manual recovery. No single-agent comparison.

## Collaborative Council Extensions (prospective / unvalidated)
- **Mechanical-gate-first contract:** Add validators and red/green planted-defect tests before dispatching parallel writers.
- **Four orthogonal checks** for high-stakes work: disjoint writers (`n`), baseline-vs-`HEAD` regression audit, cross-family fresh-context critique, and **Rendered-artifact inspection** (not exit code `0` alone).
- **Localized-defect freeze:** After validators pass and `<= 2` full rounds finish, allow only evidenced P0/P1 localized fixes with non-regression checks.
- **Dual-plane evaluation & `Falsifier:`** Pair objective floors with unanchored blind critics/newcomer `helper`s/owner taste ([formations/README.md](../README.md#creative-engineering--dual-plane-quality-evaluation)). Retire any check adding zero verified catches over a leaner baseline across 3 consecutive comparable blocks while raising total cost.
