# open stack

Everything open, most urgent first. Target: empty. Reconciled 2026-12-21 against git and `artifacts/todo_stack.md`;
all three remaining rows (`P-1`, `P-5`, `P-4`) are waiting on project owner rulings/declarations (`## Waiting on project owner` in `artifacts/todo_stack.md`).
Closed: `P-3` (2026-11-23), `P-6` (`bdd0502`), `P-7` (`fe03e0b`).

| ID | Severity | Symptom | Evidence | Fix item |
|---|---|---|---|---|
| P-1 | major | Unified `OCMA-P2` manuscript (`paper/ocma-p2/README.md`) requires owner declarations/affiliations before submission | `paper/main.md`, `paper/ocma-p2/README.md`, `paper/references.bib`, `cases/jaxfne/`, `cases/jnwb/` | task-ocma-paper |
| P-5 | major | Two code/spec mismatches need a project owner ruling (Lane C audit 2026-11-23): (a) `method/council.js` runs up to `round.agents_max` (`16`) agents at once, against the formations' 3-lane cap, and `agents_min` is validated but no script uses it; (b) the J24.1 glossary names paper-citable factors 17-20, `validate.py` PAPER_OK exempts 17-21 | (a) `configs/ocma-jaxfne.json` round block, `method/council.js`; (b) `cases/jaxfne/glossary.md`, `cases/jaxfne/tools/validate.py` PAPER_OK | task-j24-rules |
| P-4 | major | OCMA-J24.1 is internally inconsistent on -1: the scale row allows -1 for a scored result that failed the paper's claim; factor 14 reserves -1 for refused or withdrawn lanes. Reported, not resolved after scoring | `cases/jaxfne/glossary.md` | task-j24-2 |
