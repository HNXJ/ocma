# OCMA on its own code: specification for one `ocma-research-mathcode` round

Written before any reviewer read the code and before any repair. Track: [`ocma-research-mathcode`](../../formations/ocma-research-mathcode/README.md). Base commit $K$ = `a58b0200`.

## Objective

OCMA's tools decide whether a record, a graph, a config, a council score, or a statistic is sound. They must do what the method and their own docstrings say: the same answer for the same content whatever its order, a refusal where the input cannot be decided, every committed number reproduced, and no more time, memory, or code than the result needs.

## Scope

| Group | Files | This round |
|---|---|---|
| Graph and records | `tools/ontology_graph.py`, `tools/review_record.py`, `tools/check_config.py`, `tools/adaptive_horizon.py`, `tools/work_scroll.py` | attack, repair |
| Statistics | `tools/compute_clustered_cis.py`, `cases/jaxfne/tools/agreement.py`, `validate.py`, `summarize.py`, `split_council.py` | attack, repair if no committed result moves |
| Review scripts | `method/council.js`, `method/review.js` | attack, repair |
| Sealed or in use | `cases/ocma2_routing/{w8_canonical,complexity,router,stats_audit}.py`, `tools/expenditure_guard.py`, `paper/ocma_p3/gate4_v2_benchmark.py` | attack, report only |

Frozen data (council outputs, receipts, seals, signed criteria) is evidence, not a target.

## Rules the code is held to

`method/ontology_core.md`, `method/review_rubric.md` (Track C), `artifacts/agents.md` ("OCMA scientific invariants"), each file's own docstring, and the README of the formation that uses it.

## Acceptance criteria, declared in advance

- **L1.** Full suite: 0 failed, no fewer passes than the base. All configs clean. Public names, flags, exit codes, and output keys unchanged unless the change is listed in the round's record.
- **L2.** Every upheld defect that can be tested has a test that fails at the base and passes after the repair. A repaired decision rule agrees with a separately written reference on at least 10,000 random inputs, and with itself when the input order is shuffled.
- **L3, held out.** The full-scale outputs below are identical before and after. None is used to choose a repair.
- **Tolerances.** Graph statuses, counts, verdicts, and seeded resampling: exact. Other floating-point values: relative `1e-12`.
- **Speed.** A speed claim gives the median of at least five runs at three input sizes, on named hardware, with identical output.
- **Attacks.** No upheld attack on a file in the first three groups left without a repair re-checked by someone other than the writer. Attacks on sealed or in-use files are passed on, not repaired.

## Partition of the tests

- $T_\mathrm{dev}$: the test suite, and any random generator written during the round.
- $T_\mathrm{held}$: (1) `compute_clustered_cis.py` from the raw receipts, against the archived `ocma_clustered_cis_2026-12-09.json`; (2) `agreement.py` on the full council (88 papers, 24 factors, 3 raters, 2 rounds, 1000 draws, seed 0) at jaxfne `bd37c52a`, against the `agreement.json` and `consensus.json` committed there; (3) `ontology_graph.py` on the four committed graphs, with their trajectories; (4) `review_record.py` on the committed review; (5) `validate.py` on the six full-council files at `bd37c52a` (17, 13, 16 and 8, 6, 2 problems).

## Panel and budget

Three reviewers, none the writer, each blind to the others; one judge who is neither writer nor reviewer; one re-check by a non-writer. All are Claude models, so shared blind spots are possible and the panel is not a cross-family one. At most six agents and three full suite runs.
