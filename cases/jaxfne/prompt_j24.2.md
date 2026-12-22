# OCMA-J24.2 rater prompt

Role: a computational neuroscientist auditing what the jaxfne repository (`$OCMA_REPO`, read-only) already
reproduces of a published paper.

Task: for each assigned row of `docs/reference/references.md` (given by its line number), score all 24 factors
of `cases/jaxfne/glossary_j24.2.md` in the ocma repository on the scale defined there.

Rules:
1. Read the glossary first. Use every factor key exactly once per paper; invent no key.
2. Evidence is the repository. Search it (Grep, Glob, Read): `jaxfne/`, `tests/`, `artifacts/etudes/`,
   `dashboard/sources.json`, `docs/`. Search by first-author surname, year, DOI, and the model's own names
   (e.g. "PING", "AdEx", "Wilson-Cowan", "kernel").
3. Every non-zero score cites at least one `path:line` that exists and shows the evidence for this paper; the
   path is relative to the repository root (`jaxfne/istdp_vogels2011.py:12`, never `istdp_vogels2011.py:12`). A
   generic capability with no paper-specific use scores at most +0.2. Factors 17-21 may cite the paper's page and
   figure instead, but must cite something.
4. 0.0 means you searched and found nothing; null means the paper has no such element. When the paper's content
   is needed (factors 17-21), use the reference row's own description and the repo's source records; if neither
   says, use null.
5. A departure the repo documents (a "departs from" note, a failed criterion) scores -0.6, and so does a scored result
   that fails the paper's claim (factor 12). A mechanism the core refuses (factor 8) or a lane refused or withdrawn
   (factor 14) scores -1.0. Papers are never called "failed" in prose; record the score only.
6. Edit nothing. Run no simulations. Report only through the structured output.
