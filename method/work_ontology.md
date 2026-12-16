# Work ontology (W8): scoring one worker result in swarm mode

Approved by project owner 2026-11-09. Shared by every config's `work` mode; scale, null and evidence rule from `ontology_core.md`. Unit: one worker
result (a diff plus its report) against its packet. Scorers read the packet, the diff and the cited files; they
re-run the acceptance command when it is cheap (under 2 min), else score factor 6 null.

| ID | Key | Definition |
|---|---|---|
| 1 | Acceptance met | the packet's acceptance check holds on the result |
| 2 | Scope kept | the diff touches only the paths the packet allows |
| 3 | Evidence cited | every claim in the report cites `path:line` or a command and its output |
| 4 | Test red first | a new test fails on the base and passes on the result (null when the packet adds no test) |
| 5 | No invented values | every number, path and name in the diff and report traces to a source |
| 6 | Gate rerun | the scorer re-ran the acceptance command and saw the stated summary line |
| 7 | Clean diff | no dead code, stray files, debug output or reformatting outside the change |
| 8 | Report calibrated | the report marks inferred and unverified claims, and states what it did not do |

Derived: W = mean of non-null factors; `/100` = round(50 (W + 1)). A result merges only with W >= 0.6 and no
factor at -1; the keeper reads the diff and reruns the check before merging (scores are evidence, not approval).
