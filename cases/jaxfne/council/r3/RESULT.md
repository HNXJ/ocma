# Round 3 result: first work-mode round (swarm)

Run 2026-11-09, workflow wf_7d6e5aa5-adb: 4 Haiku 5.5 workers, 2 W8 scorers each (12 agents, 0 errors), from
jaxfne 880bf114. Packets: `tasks.json`; full reports and scores: `results.json`. W = mean of non-null W8
factors, `/100` = round(50 (W + 1)); merge rule W >= 0.6 and no factor at -1 (`method/work_ontology.md`).

| Task | Kind | Scorer 1 W (/100) | Scorer 2 W (/100) | Keeper |
|---|---|---|---|---|
| W1-audit-rows | write | 0.850 (93) | 0.950 (98) | reran red on 880bf114 (1 failed, TypeError at :925) and green (86 passed, whole file); merged as jaxfne 0f350a1e |
| R2-b1-constants | read | 0.800 (90) | 0.800 (90) | checked the OU-sigma scale, Jaxley E_L, `HHChannel()` and grid lines; recorded on jaxfne todo T-B1 (9020f50e) |
| R3-conformance | read | 0.829 (91) | 0.800 (90) | reran `check_replications.py --check`: findings=28 known=28 unlisted=0; recorded on T-30 |
| R4-repro-gaps | read | 0.714 (86) | 0.800 (90) | spot-checked rows 7, 8; recorded on T-46 |

- Scorers added findings the workers missed: Jaxley `insert(HHChannel())` takes no parameters, so its receipt's
  HH values are not the ones run (R2, scorer 1); the Cell Reports S2 rows are owner exceptions, not fixes (R3,
  scorer 1). The keeper confirmed the first in `b1_jaxley.py:130`.
- Scorers self-scored W8 inconsistently on their own notes (R4 scorer 1 writes W 0.771 in notes, 0.714 from its
  factor values): the keeper computes W from the factor values only.
- Read tasks score "Test red first" null by definition; their W rests on 6-7 factors.
