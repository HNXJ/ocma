# agents

ocma: the OCMA publication series (`OCMA-P1` [published, *Scientific Reports* 2026], `OCMA-P2` [public manuscript in preparation, `paper/main.md`], `OCMA-P3` [preregistered empirical replication study, `paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`]) and case studies (`README.md`). Maintainer: Hamed Nejat (`HNXJ`). Contributor workflow: `CONTRIBUTING.md`.

External dependencies (optional): the case 1 tools read the public `HNXJ/jaxfne` repository, and the case 2 validator the public `HNXJ/jnwb` repository, at `$OCMA_REPO`. All other checks run standalone via standard Python (`pytest`).

## OCMA scientific invariants

- `J24.2` (`cases/jaxfne/J24.2.md`; adopted by HN, 2026-12-22) is the glossary and prompt of the first case 1 council after round 4; it has no scores yet.
- Frozen (`2026-11-23`): `J24.1` identifiers, scores, and glossary (`cases/jaxfne/glossary.md`, `configs/ocma-jaxfne.json` `frozen: true`), council outputs, signed criteria, historical results, and `OCMA-P1`.
- Execution vs assessment: analysis and modeling are execution; assessment is evidence evaluation; execution stays separate from assessment.
- Evidence classes: `L1` executed check with receipt; `L2` re-execution with separate code; `L3` council assessment; `L0` documentation without receipt.
- Citation rule: every nonzero score needs a resolvable locator (`path:line`, dataset id, or receipt path; `method/ontology_core.md`). Case 1 `cases/jaxfne/tools/validate.py` requires an existing `path:line` resolved under `$OCMA_REPO`, except the paper-citable factors 17-21, which may cite the paper but must cite something (HN, 2026-12-22; the two archived files that predate this are exempt by hash).
- Council agreement: Krippendorff's alpha per hypothesis group against a shuffled null (1000 draws, unit labels permuted), before and after feedback; post-feedback alpha is not an independent estimate (`method/ontology_core.md`).

## Layout

- `method/`: core ontology rules (`ontology_core.md`), standalone contributor workflow (`public_harness.md`), Epistemic Mindset Space (`epistemic_mindset_space.md`), review rubric (`review_rubric.md`), human–agent audit certification template (`audit_certification.md`), and external-runner workflow scripts (`council.js`; `review.js`, one attack-and-defence review).
- `formations/`: standard formations and adaptive block contract (`README.md`, `ocma-aux-pree/README.md`, `ocma-aux-gdss/README.md`, `ocma-xpree-xgdss/README.md`, `ocma-aux-adaptive-horizon/README.md`, `ocma-aux-work-scroll/README.md`, `ocma-aux-workflows/README.md`, `ocma-autofleet/README.md`, `ocma-tournament-preegdss/README.md`, `ocma-research/README.md` with tracks `ocma-research-science/README.md`, `ocma-research-mathcode/README.md`, `ocma-research-literature/README.md`, `EXAMPLES.md`).
- `paper/`: manuscript plan (`paper/main.md`), publication records (`paper/ocma-p1/`, `paper/ocma-p2/`, `paper/ocma_p3/`), and bibliography (`paper/references.bib`).
- `configs/ocma-<subject>.json`: one config per subject; validated by `python3 -B tools/check_config.py configs/*.json`.
- `cases/<id>/README.md`: what the case scores, where its glossary, prompt, council outputs, and scripts live, and the commit they were read at.

## Commands and gates

- Configs & full suite: `python3 -B -m pytest -p no:cacheprovider -q -rsx` runs the full test suite (needs `numpy`/`scipy`, and `node` or `deno` on `PATH` for `method/*.js`, whose tests are otherwise skipped; `pyproject.toml` sets `pythonpath = ["."]`); `python3 -B tools/check_config.py configs/*.json` and `python3 -B -m pytest -q -p no:cacheprovider tools/` run lightweight checks.
- Review records: `python3 -B tools/review_record.py <record.json> [--root DIR]` (exit 0 sound, 1 problems, 2 unreadable input).
- Case 1 validation: `python3 cases/jaxfne/tools/validate.py <council json> [...]` (exit 0 clean, 1 problems, 2 unreadable input or no `$OCMA_REPO`). Citations resolve against `$OCMA_REPO` checked out at the rated commit (`cases/jaxfne/README.md`); `summarize.py`, `agreement.py`, and `family_arm.py` refuse to run without it too. Tests: `cases/jaxfne/tools/test_validate.py`.
- Council statistics (post hoc, case 1): `python3 -B cases/jaxfne/council/stats/h6_audit_bd37.py` (reads `$OCMA_REPO` at `bd37c52a` and `880bf114`, read-only; seeds 0, 1000 shuffle draws, 2000 bootstrap resamples). `python3 -B cases/jaxfne/council/stats/what_if.py` recomputes what two rules for later councils would have changed in the archive (`$OCMA_REPO` checked out at `bd37c52a`).
- Tests the full suite skips on most machines: `cases/jnwb/tools/test_validate_openscope_jnwb.py` needs `h5py`, `scipy` and `jnwb`; the two in `cases/jaxfne/council/stats/test_h6_summary.py` need `$OCMA_REPO` with jaxfne commits `bd37c52a` and `880bf114`. To run them all in one pass, from the repository root: `PATH="$PATH:<folder holding deno or node>" OCMA_REPO=<jaxfne checkout with both commits> <python of an environment with numpy, scipy, h5py, jnwb and pytest> -B -m pytest -p no:cacheprovider -q -rsx`; a complete run reports no skips. A closing command whose tests all skip still exits 0: without `node` or `deno` on `PATH`, nothing in `method/*.js` is tested, so read the skip lines (`-rs`) too.

## Laws and stop conditions

- Every quantitative claim comes from an executable output file, cited by path; nothing from memory.
- Agreement is reported against a shuffled baseline; negative and null results are preserved verbatim.
- Glossary and prompt are frozen before the council run they score; post-hoc changes create a new version (`J24` -> `J24.1`) preserving earlier runs.
- Remote pushes to `main`, releases, publication, and submission require maintainer authorization.
- Public boundary: this repository holds only standalone methodological definitions, public tools, and independently publishable benchmarks — never internal funding applications, personal roadmaps/timelines, or private project backends.

## Working state

Working state lives in this folder: `goal_stack.md`, `todo_stack.md`, `open_stack.md`, `fact_stack.md`, `state.md`, `memory.md`.

- Start: read `open_stack.md`, then the top goal and `todo_stack.md`. Trust git over the `state.md` stamp.
- Claim: an item is claimed by pushing a branch `_temp_<topic>` whose first commit names it; look at `git ls-remote` before taking one. On the branch, delete the item once its closing command passes; it is closed when an independent review has passed and `dev` has the commit.
- Problems: add a row in `open_stack.md` with evidence, and its fix in `todo_stack.md`.
- Facts and goals: maintainer-owned.
- End: commit verified work, update `state.md` with the commit stamp, and run the local test suite.
