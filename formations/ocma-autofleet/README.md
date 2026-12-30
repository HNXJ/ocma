# OCMA Autofleet v1: A Fleet Sized by Its Resources

- **Formation:** `ocma-autofleet`, version 1
- **Owner:** OCMA
- **Status:** Canonical fleet formation, v1 (2026-12-27). It decides how many agents run, on what, and when they stop. One round of the fleet is one [PREE](../ocma-aux-pree/README.md) or [GDSS](../ocma-aux-gdss/README.md) block under the shared contract of [formations/README.md](../README.md); a lane is one writer and starts no agents of its own. It adds no permanent roles, no voting infrastructure and no parallel tracker.
- **Epistemic status:** **unvalidated until empirically measured.** No advantage over one agent with an independent reviewer has been shown; see [Precedent](#precedent-not-controlled-proof).

## Use it when

The project is software or creative work with goals the owner has fixed, it has several tasks that share no files, and each task has a check that can fail. Science projects keep to [ocma-research](../ocma-research/README.md): the owner decides estimands, interpretation and holds.

With one ready task, use one agent and one reviewer. A fleet is a way to use idle resources, not a goal.

A **round** is that one block. It ends when every lane it started has been reviewed and then joined or sent back. Counting `n` again does not end it.

## How many agents

`n` is the number of writers that should be at work, those already running included. The orchestrator computes it at the start, whenever a lane ends, and whenever a resource changes, and then starts `max(0, n - running)` writers:

`n = max(0, min(n_work, n_host, n_quota, n_review, n_owner))`

| Limit | How to find it |
|---|---|
| `n_work` | `running` plus the ready tasks that share no file to write with each other or with a running lane, and wait for no other task. |
| `n_host` | `running` plus the lanes that still fit. For each resource of the machine (memory, processor cores, graphics memory, disk): what is free now, less the reserve the host requires and what running lanes have declared but not yet used, divided by the declared peak of one lane. Take the smallest and round down. Heavy jobs still go through the host's queue. |
| `n_quota` | `running` plus, for each model account, the lanes it can still pay for: what is left, less a reserve of 20 % of the whole allowance and what running lanes are still expected to spend, divided by the measured cost of one lane, rounded down. While the allowance or the cost is unknown, an account carries one lane at a time. |
| `n_review` | `2 * reviewers - waiting`. `reviewers` are those the fleet can run at once, at least one, and named before the first writer starts. `waiting` counts the lanes that need a review or are ready to join. |
| `n_owner` | The owner's cap on writers for this project. Without one, at most 2 reviewers run and `n_owner = 3 - reviewers`, because the shared cap of 3 lanes includes reviewers. |

**Repairs come first.** A lane that was sent back or left behind takes the next writer's place before any new lane. `n_work` and `n_review` never hold it back, also when `n` is 0; the host, the accounts and the owner's cap still do.

Example: nothing runs yet; 7 ready tasks; 60 GB free above the reserve at 8 GB a lane gives 7; the quota pays for 5; 2 reviewers with 1 lane waiting give 3; the owner's cap is 8. So `n = 3`. Later 3 writers run and 2 more lanes wait: `2 * 2 - 3 = 1`, so no writer starts, and the next useful step is to review.

- **Grow:** at the start, and to refill, start `n - running`. Beyond the largest number that has run so far, add one lane at a time, each after a join.
- **Shrink** by not refilling. A running lane is stopped only when it is stuck, out of scope, or its account has reached the reserve.
- **`n = 0`** means no new lanes: repair, review, join, or seal.

## Sizes

| Writers | Shape |
|---|---|
| 1 | One agent does the work and keeps the state; another reviews it. The writer computes `n`. |
| 2 or 3 | One orchestrator, who is also the conductor. One or two reviewers. |
| 4 to 8 | Orchestrator, one conductor, performers and workers, two to four reviewers. |
| Over 8 | Only for many small tasks of one kind, with one written guide, one template and one automatic check that every result must pass. Start with a trial of two, let the owner see it, then five or six; keep the best, and drop the rest. |

## Who does what

| Role | Duty in the fleet | Capability |
|---|---|---|
| `orchestrator` | Turns goals into packets, computes `n`, picks models, decides at block boundaries. Writes no code. | strongest reasoning |
| `conductor` (alias `keeper`) | Joins into the integration branch, alone. If the conductor stops, the orchestrator names the next one before anything is joined; if one agent holds both roles and stops, the reviewer takes them over. Keeps the stacks and the lane table. | strong |
| `reviewer` | Checks one exact commit it did not write; runs the checks itself, and plants a fault of its own to see that a check can fail. `ACCEPT` or `REVISE`, with evidence. | strong, from another model family than the writer where possible |
| `performer` | One hard lane. | strong |
| `worker` | One bounded lane with an exact check. | fast and cheap |
| `helper` | Uses the product as a newcomer: plays, reads, installs. Reports what it met, not what it thinks of the code. | cheap; a mix of models |

Give each task to the cheapest model that passes its check. After two failures move it one step up, with the failure report.

## The life of a lane

1. **Packet.** Goal, start commit (full SHA), files it may write, the check with its expected result, declared peak of memory, cores and graphics memory, and limits: time, and tokens where they can be measured.
2. **Claim.** The packet names the branch after the task (in the form the project allows, such as `_temp_<task>`). The writer first pushes one empty commit to that branch, without force; the message holds a name no other agent has, such as its session id. A push that is rejected means that the lane belongs to someone else: stop.
3. **Work.** One writer, one clone, one branch. Push after every step that is worth keeping; this is what survives a limit.
4. **Finish.** The full check on a fresh clone of the pushed commit, then a report: what was observed, what is inferred, what was not checked.
5. **Review.** Another agent checks that commit. `REVISE` goes back to the writer. After a repair, the repaired commit is reviewed again; an old `ACCEPT` does not carry over.
6. **Join.** The conductor puts the lane on the newest integration branch as one commit, runs the full check on exactly that commit, and pushes only when it passes and the branch has not moved. One join at a time. When a conflict had to be settled by hand, a reviewer reads that part before the push.
7. **Close.** Delete the task, the merged branch and the clone.

## Limits and handover

A model account can stop at any minute, and every agent on that account stops with it.

- Spread writer and reviewer over different accounts where there are two.
- When an account reaches its 20 % reserve, start nothing new on it. Use the rest to push, to write the state and to hand over.
- A lane is free to be taken over when its branch has had no push for two hours, its agent is not live, and none of its jobs is in the host's queue. The next agent claims it in the same way, with an empty commit on top of the last pushed one; if that push is rejected, another was faster. It never rewrites what is there. A writer who comes back and finds such a commit stops.
- The handover lives in the repository, in the page that the state file names as the handover, on the integration branch: one lane table with branch, commit, state (`building`, `needs review`, `needs repair`, `ready to join`, `blocked by`), last check with its result, and next step. A chat message only points to it.

## Stop

| Stop | When | In the block receipt |
|---|---|---|
| `COMPLETE` | The goals' checks pass. | `COMPLETE` |
| `ALL_REMAINING_OWNER_BLOCKED` | Everything left waits for the owner. | `DEFERRED_TO_OWNER` |
| `RESOURCES_EXHAUSTED` | Every account has reached its reserve, or the host can carry no lane, none is running, and none can wait in its queue. | `BLOCKED` |

Two rounds without a joined lane call for a `GDSS` block on the fleet itself. If the round after that joins nothing either, stop as `BLOCKED` and write down what fails. Each stop leaves everything pushed and the lane table true.

The owner keeps the `owner-reserved boundaries`: goals and acceptance, default-branch pushes, releases, tags, publication, spending, and anything that cannot be undone. A fleet asks once, with ranked options, and goes on with other lanes meanwhile.

## Failure modes

| Failure | Guard |
|---|---|
| Lanes are built faster than they are joined, and grow stale | `n_review` |
| One limit stops everybody | reserve, two accounts, pushed steps |
| Two agents change the same file | `n_work`; shared files belong to the conductor |
| A reviewer trusts the report | the reviewer runs the checks and plants a fault of its own |
| Agents of one model share a blind spot | reviewer from another model family; `helper` with mixed models |
| Checks pass and the product is dull | `helper` runs, then people; the owner judges taste |
| A swarm makes many equal things | trial of two, then five or six, keep the best |

## Receipt

One standard block receipt ([formations/README.md](../README.md)) per round, with the five limits, `n`, lanes joined, lanes sent back, and tokens or cost where measured.

## Precedent, not controlled proof

Reported from one software project on 2026-12-27, run by one orchestrator without these limits; the receipts are not in this repository. 6 of 7 lanes were sent back by their first outside check. Lanes were finished faster than they could be joined. One account limit stopped five running agents at once; one of them had unpushed work, which was recovered from its clone. There was no single-agent comparison, so this supports the guards above and says nothing about speed or quality against one agent.

## Collaborative Council Extensions (prospective / unvalidated)

Drawn from multi-round collaborative writing and code-audit experience; **unvalidated until empirically measured** under matched baselines (keeps `no voting infrastructure`, `no permanent roles`, and `an old ACCEPT does not carry over`):

- **Mechanical-gate-first contract:** Update deterministic validators and planted-defect red-then-green tests *before* dispatching parallel disjoint writers so mechanical violations fail at zero review-token cost.
- **Four orthogonal checks for high-stakes writing, proofs, and multi-module synthesis:**
  1. Disjoint parallel writers bounded by `n`.
  2. Baseline-vs-`HEAD` diff and regression audit targeting repair-injected regressions (as observed in `OCMA-P3` and `mathcode` review).
  3. Cross-family fresh-context strategic critique where a second model family is available.
  4. Rendered-artifact inspection (visual PDF/figure QA) rather than trusting process exit code `0` alone.
- **Localized-defect freeze (anti-over-refinement):** Once core deterministic validators pass and `<= 2` full revision rounds have completed, halt broad rewrites and accept only evidenced P0/P1 localized fixes accompanied by non-regression checks.
- **Creative-engineering dual-plane evaluation:** Pair objective noncompensatory floors (tests, parity, resource budgets, firewalls, rendered QA) with unanchored blind critics (artifact + rubric only, never prior/target scores), blind pairwise preference with latency/cost, newcomer `helper` agents observing rendered outputs only, and owner taste authority; admit bounded temporary complexity during `PREE` only with an explicit `GDSS` consolidation pass ([formations/README.md](../README.md#creative-engineering--dual-plane-quality-evaluation)).
- **Falsifier:** Retire any check above that produces zero additional verified catches over a leaner single-pass baseline across 3 consecutive comparable blocks while raising total cost.
