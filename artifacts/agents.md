# agents

ocma: the OCMA publication series (`OCMA-P1` [formerly `OCMA-0`, published], `OCMA-P2` [unified public manuscript in preparation, `paper/main.md`]) and case studies (`README.md`). Maintainer:
Hamed Nejat (HNXJ). Contributor workflow: `CONTRIBUTING.md`.

External dependencies (optional): an external agent harness or workspace-hygiene checker is optional; contributors run all in-repo gates directly via standard Python (`pytest`). Case 1
reads the jaxfne repository at `$OCMA_REPO` (a clone of the public `HNXJ/jaxfne` repository).

Harness conventions: bind lightweight/small-footprint workers to extended context when needed, run risk-proportional reviewer checks (affected callers + unit tests on bounded changes; full suite on integration/release), maintain compact always-loaded instructions, and isolate concurrent writers in temporary clones or worktrees.

## OCMA scientific invariants

- Frozen (owner 2026-11-23): J24.1 identifiers, scores and glossary (`cases/jaxfne/glossary.md`, `configs/ocma-jaxfne.json` `frozen: true`), council outputs, signed criteria, historical results and OCMA-0. Glossary versioning: Laws, below.
- Execution vs assessment: analysis and modeling are execution; assessment is evidence evaluation; council assessment is scoped to modeling (owner term ruling 2026-11-22, `artifacts/state.md`); execution stays separate from assessment.
- Evidence classes: L1 executed check with receipt; L2 re-execution with separate code; L3 council assessment; L0 documentation without receipt.
- Citation rule: every nonzero score needs a locator a script can check (path:line, dataset id or receipt path; `method/ontology_core.md` Evidence rule); case 1 `cases/jaxfne/tools/validate.py` requires an existing path:line resolved under `$OCMA_REPO`, except the paper-citable factors 17-21.
- Council agreement: Krippendorff alpha per hypothesis group against a shuffled null (1000 draws, unit labels permuted), before and after feedback; post-feedback alpha is not an independent estimate (`method/ontology_core.md` Council and agreement).

## Skill map

- `flow-scientific-writing`: unified manuscript drafting in `paper/main.md` (`paper/references.bib`).
- `flow-scientific-review`: claims against case outputs in `cases/*/council/` and `evidence/`.
- `match-writing-style`: prose in `paper/main.md`, `README.md`, `CONTRIBUTING.md`, `artifacts/*.md`.
- `match-code-style`: Python and JS in `cases/*/tools/`, `tools/`, `method/council.js`.
- `match-visual-style`: figures and visual artifacts for the unified manuscript.
- `match-workspace-hygiene`: the stacks in `artifacts/` and `scripts/artifacts_check.py` of that skill.
- `match-cleanup`: stale paths, `_temp_` branches and worktrees; never the frozen files.
- `delegate-cli`: CLI-worker dispatch for council rounds (todo T-26); `method/council.js` holds the workflow.

## Layout

- `formations/`: standard formations and adaptive block contract (`README.md`, `ocma-pree/README.md`, `ocma-gdss/README.md`, `ocma-xpree-xgdss/README.md` — uniform hydrogen swarm basis, `ocma-tournament-preegdss/README.md` — circular `root -> leaves` sweep macro-formation, `ocma-research/README.md` — 10-step empirical research workflow (v2), `EXAMPLES.md`).
- `paper/`: unified `OCMA-P2` manuscript plan (`paper/main.md`, grounded in `JaxFNE`, `JNWB`, and `OCMA`) and canonical bibliography (`paper/references.bib`). Earlier split drafts (`paper/ocma1/`, `paper/ocma1_integrated/`) are retired and archived privately.
- `configs/ocma-<subject>.json`: one config per subject (team), read by its maintainer; `python tools/check_config.py
  configs/*.json` checks it. A round is 8 to 16 lightweight agents (owner 2026-11-08), in `rate` mode (a council
  scores units) or `work` mode (one todo item per agent, each result scored by peers, the council proposes stack
  updates to the maintainer). Each subject's maintainer owns its config.
- `cases/<id>/README.md`: what the case scores, where its glossary, prompt, council outputs and scripts live,
  and the commit they were read at.

## Commands and gates

- Configs & full suite: `PYTHONPATH=. python3 -B -m pytest -p no:cacheprovider -q -rsx` runs the full test suite (needs `numpy`/`scipy`); `python3 -B tools/check_config.py configs/*.json` and `python3 -B -m pytest -q -p no:cacheprovider tools/` run lightweight checks.
- A round: Workflow `method/council.js` with args {config, ocma, repo, mode: rate|work, packets|tasks}.
- Case 1 validation: `python cases/jaxfne/tools/validate.py <council json> [...]` (exit 0 clean, 1 problems, 2
  unreadable input or no argument). Input: JSON with a non-empty `papers` list of `{line, scores, evidence}`.
  Inputs are `cases/jaxfne/council/full/r{A,B,C}[.rev].json`. Checks (docstring and `validate.py:17-70`): all 24
  keys, values in [-1, 1] or null, unknown keys, and a `path:line` citation for every non-zero score (factors 17-21,
  `PAPER_OK`, are exempt from the check). Writes nothing; prints one line per problem (file and `L<line>`) and a summary. Citations
  resolve against the files on disk under `$OCMA_REPO`, so that tree must be checked out at the rated commit
  (`cases/jaxfne/README.md`). Tests: `cases/jaxfne/tools/test_validate.py`.
- Setting `$OCMA_REPO` (used by `cases/jaxfne/tools/validate.py`, `inventory.py`, and `cases/jaxfne/council/stats/h6_cite_git.py`):
  `git -C <jaxfne> worktree add --detach <dir> bd37c52a`, then `$env:OCMA_REPO = "<dir>"` (PowerShell) or
  `export OCMA_REPO=<dir>` (bash).
- Council statistics (post hoc, case 1): `python -B cases/jaxfne/council/stats/h6_audit_bd37.py` (exit 0; needs
  numpy; run from the repository root). `h6_audit.py` resolves `COUNCIL` and `TOOLS` relative to itself
  (`cases/jaxfne/council/` and `cases/jaxfne/tools/`), while `h6_cite_git.py` reads git citation blobs from
  `$OCMA_REPO` (or the default existing `jaxfne` checkout) at `bd37c52a` and `880bf114` (read-only, no checkout). Beside the script:
  `receipt_agreement.json` (input) and the outputs `h6_results.json` and `h6_table.txt`, both tracked, so a run from
  any worktree or clone reads and writes within its own checkout. Exit 3 means a stop check failed and prints a
  `STOP:` line naming it: a positive-control or round-2 reproduction failure exits before any write; a shuffle-p95
  or round-2 delta (`family_arm.json`) mismatch writes both files, then exits 3. Seeds 0 (1000 shuffle
  draws, 2000 bootstrap resamples). After any run, `git diff` the two outputs; a diff is a finding.

## Laws and stop conditions

- Every number in the paper comes from a case's output file, cited by path; nothing from memory.
- Agreement is reported against a shuffled baseline; a null result is reported.
- Glossary and prompt are frozen before the council run they score; a change after seeing outputs is a new
  version (J24 -> J24.1) and the earlier run is kept (`method/ontology_core.md` Versioning).
- Remote pushes to `main`, publication, and submission require project owner authorization. Case data under a local-only rule stays out of public manuscripts.
- **HN Attribution & Draft Authorship Rule:** Refer to the project owner as **HN** in commits, messages, and repo notes. For publication authorship, always use initials **HN** with email unless explicitly instructed to add final author names; never place full author names on un-arXived or unpublished drafts.
- **Git & `jstack` discipline:** Control stacks under `artifacts/` form the `jstack`. Every commit follows `commit -> (pull/fetch if needed) -> push`; `seal` checkpoints a stable state (recoverable from remote + local data; repo media restricted to necessary docs/samples/tutorials, larger media in public read-only Drive or local), with an immediate handout if open items prevent a `perfect seal`.

## Working state

Working state lives in this folder: `goal_stack.md`, `todo_stack.md`, `open_stack.md`, `fact_stack.md`, `state.md`, `memory.md`.

- Start: read `open_stack.md` first, then the top goal and the top of `todo_stack.md`. Trust git over the `state.md` stamp.
- Problems: a row in `open_stack.md` with evidence, and its fix at the top of `todo_stack.md`.
- Facts and goals: propose them with evidence; the owner writes them.
- End: commit the work, overwrite `state.md` with the new commit's stamp, commit `artifacts/`.
