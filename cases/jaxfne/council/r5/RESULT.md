# Round 5 result: work-mode round toward the jaxfne `dev` merge chain

Run 2026-11-14, workflow wf_28fa220b-4fa (shared with jnwb round 1): 2 Haiku 5.5 workers, 2 W8 scorers each, 0
errors. Round 4 (rate mode) stays paused. Full reports and scores: `results.json`. W = mean of non-null W8 factors;
merge rule W >= 0.6 and no factor at -1 (`method/work_ontology.md`).

| Task | Kind | Baseline | Scorer 1 W | Scorer 2 W | Keeper |
|---|---|---|---|---|---|
| jaxfne-adex-verify | read | 9e6d5cdb (dev 24a95963 + merge of `_temp_adex-event-delivery`) | 0.83 | 0.83 | re-ran Accept: 227 passed; the three gate lines and the CAMINOS run not re-run; pushed as `_temp_ocma_jx1` 9e6d5cdb |
| jaxfne-129-ref-move | write | c69cf56a (dev + merge of PR #129) | 0.89 | 0.89 | diff read (5 files, 5 insertions, 4 deletions); re-ran `check_record_integrity.py --check`: `violations=0`, rc 0; committed and pushed as `_temp_ocma_jx2` 0378d177 |

- adex-verify (worker's numbers): Accept 227 passed; errors index current (2539 raise sites, 120 modules); record
  gate `violations=0`; tree size `total=96723694 budget=96400000`, over budget as on dev. CAMINOS file: 1 failed,
  74 passed in the full run (WinError 5 on `os.replace` of `manifest.json`), 1 passed alone; cause unknown.
- 129-ref-move: the note moved to `artifacts/audit/reviews/`, three pointers updated, pinned with `--add`
  (dated 25 to 26). Tree size unchanged: `total=96709672 budget=96400000`, 1 violation, the open owner decision.
- Neither branch is on jaxfne `dev`. Integration waits on the merge chain and on the size-budget ruling.
