# open stack

Everything open, most urgent first. Target: empty. Reconciled 2026-11-22 against git and the manuscript tree;
nothing closed without evidence. Former rows R4-Q (ruled R4-1 by project owner 2026-11-10, `732f81d`; now paused) and
the glossary item moved to the todo stack as work (T-25, T-26). Closed: P-3 (2026-11-23), P-6 (`bdd0502`), P-7 (`fe03e0b`).

| ID | Severity | Symptom | Evidence | Fix item |
|---|---|---|---|---|
| P-1 | major | Unified `OCMA-P2` manuscript (`paper/ocma_p2/main.tex` / `paper/main.md`) requires owner declarations/affiliations before submission (earlier split drafts retired from the public repository and preserved privately; personal `Jarness`/`Jynx` infrastructure excluded) | `paper/main.md`, `paper/ocma_p2/main.tex`, `paper/references.bib`, `cases/jaxfne/`, `cases/jnwb/` | task-ocma-paper |
| P-5 | major | Two code/spec mismatches need a project owner ruling (Lane C audit 2026-11-23): (a) council rounds dispatch up to 15 agents per wave against the 3-lane cap; `agents_min` is unused; (b) the J24.1 glossary names paper-citable factors 17-20, `validate.py` PAPER_OK exempts 17-21 | (a) `configs/ocma-jaxfne.json` round block, `method/council.js`; (b) `cases/jaxfne/glossary.md`, `cases/jaxfne/tools/validate.py` PAPER_OK | T-39 |
| P-4 | major | OCMA-J24.1 is internally inconsistent on -1: the scale row allows -1 for a scored result that failed the paper's claim; factor 14 reserves -1 for refused or withdrawn lanes. Reported, not resolved after scoring | `cases/jaxfne/glossary.md` | T-25 |
