# state

Stamp: ocma@dev@b1af5b5 · 2026-12-21 (formation category regroup on `dev`, `v0.1.0` release candidate; `main` still at `af58b4f`). Previous stamp ocma@main@af58b4f · 2026-12-21 (`main` fast-forwarded `e3aa933..af58b4f` on HN's word "push ocma dev to main", 2026-12-21; full suite at `af58b4f` in a clean clone `198 passed, 2 skipped`, `check_config.py` clean). GitHub Release / tag `v0.1.0` not cut: still awaiting owner authorization. Previous stamp ocma@dev@31f6332 · 2026-12-20 (`v0.1.0` Zenodo RC remediation complete; restored SHA-256-sealed `formations/ocma-adaptive-routing/EVAL_PROTOCOL.md` verbatim for `B5_SEAL_MANIFEST.json`, cleaned 2 dangling filenames in `evidence/`; `OCMA-P3` `Phase 0` running independently)

Frozen (`2026-11-23`): `J24.1` IDs/scores/glossary, council outputs, signed criteria, historical results, `OCMA-P1`. Posture (`2026-12-20`): public `HNXJ/ocma` `v0.1.0` release candidate preparation; `OCMA-P3` `Phase 0` running independently.

CI: none; push gate = local suite + independent review.

## Works (with evidence)

- **Formation categories (`2026-12-21`, owner ruling HN):** `formations/` grouped into `ocma-research-*` (peer-review-sensitive work; structured loop), `ocma-tournament-*` (goal-directed expansion, review sweeps, debugging) and `ocma-aux-*` (all others). Renamed `ocma-pree`, `ocma-gdss`, `ADAPTIVE_HORIZON.md`, `WORK_SCROLL.md` to `ocma-aux-pree`, `ocma-aux-gdss`, `ocma-aux-adaptive-horizon/`, `ocma-aux-work-scroll/`; `ocma-xpree-xgdss`, `ocma-adaptive-routing`, `ocma-evidence-escalation` keep their paths (`B5_SEAL_MANIFEST.json` hashes, archived evidence links) and are indexed under `ocma-aux-*`. `fact_stack.md` horizon pointer updated (path only). Release fixes: README formations row; `CITATION.cff` `date-released: 2026-12-21`. Gates: `test_formation_categories` red first (`6 failed`), full suite at `72fe67f` `199 passed, 2 skipped`, `check_config.py` clean, broken relative links `0` before and after, B5 seal hashes unchanged; independent non-writer review `VERDICT: ACCEPT` (minors applied: section-scoped category test, 4 planted-defect probes fail as intended; xpree README note).
- **`ocma-research` v3 track split (`ocma@dev@463f5db`, `2026-12-21`, owner ruling HN):** `formations/ocma-research/README.md` is now the shared 10-step loop (Steps 5–10, block-end record, evidence table, track selection); `formations/ocma-research-science/README.md` keeps v2 Steps 1–4 in substance (`OCMA-P3` evaluates v2 at `df006a1`); new `ocma-research-mathcode` (mathematics, scientific code, package expansion and optimization) and `ocma-research-literature` (reviews, meta-analyses, meta-studies; no experiment of its own) tracks, both prospective. Gates: full suite `198 passed, 2 skipped` (pre-fix tree), `tools/` `102 passed` and `check_config.py` clean after review fixes; independent non-writer review `VERDICT: ACCEPT` (7 minors applied, re-confirmed).
- **Prospective Multidimensional Evaluation Amendment (`ocma@dev@df006a1`, `2026-12-20`):** Established `method/review_rubric.md` as the single canonical home for orthogonal $\mathcal{Q}=(V,E,C)$ + Communication (uncalibrated, no new numerical thresholds; preserves `20-20-20-20-20` rubric, historical scores, and frozen `OCMA-P3` endpoints), updated `formations/ocma-research/README.md` (Steps 6, 8, 10: claim-narrowing inflation tracking & corrective/evidential/scientific advancement), and passed `check_config.py`, `tools/` pytest (`100 passed in 28.31s`), and independent non-writer audit (`VERDICT: ACCEPT`).

- **`OCMA-P3` `Gate 4 v2.2b` Single-Shot `PASS` (`ocma@dev@043c350`, `2026-12-20`):** Executed frozen single-shot protocol (`seed=20261220`, `ADJUDICATION_PROMPT_V2_2` `e954e4ad...`, `smoke=6aeeb026...`, `locked=837aebd1...`, `timeout_s=420`, `retries=0`, `R1=agy/gemini-helium-high`, `R2=agy/gemini-4-neon-high`). Stage A `8/8` valid; Stage B `24/24` valid with `TPR=1.0000` (`12/12`, 95% CI `[0.7354, 1.0000]`, `2/2` all 6 defect classes), `FPR=0.0000` (`0/12`, 95% CI `[0.0000, 0.2646]`), `kappa=1.0000`, `both_right=24`, `both_wrong=0`, `0` invalid/transport errors, `56/56` `agy` requests settled, `$0.00` overage (`paper/ocma_p3/PHASE0_INTERIM_CHECKPOINT.md` §8). `Phase 0` unblocked.

- **`OCMA-P3` P0 Expenditure Guard & P1 Amendment `v2.0` (`2026-12-17`):** Implemented fail-closed 3-channel `tools/expenditure_guard.py` (`11` adversarial tests in `tools/test_expenditure_guard.py`), built full-file `Gate 4 v2.0` benchmark (`paper/ocma_p3/gate4_v2_benchmark.py`, `tools/test_gate4_v2_benchmark.py`), and added the canonical 9-anchor **Epistemic Mindset Space (EMS)** spec (`method/epistemic_mindset_space.md`).

- **`ocma-tournament-preegdss` v1 (`9f810d6`, `2026-12-14`):** Added `formations/ocma-tournament-preegdss/README.md` + `test_formations.py` (`8 passed`).

- **`JNWB 0.3.0` Model-Conditioned Efficiency & Reliability Transfer (`2026-12-13`):** Integrated `evidence/ocma1_cross_project/JNWB_030_MODEL_CONDITIONED_EFFICIENCY_AND_RELIABILITY_2026-12-13.md` covering Exp. 1 (`18` tasks, `162` executions) and Exp. 2 (`12` tasks, `216` executions).

## Broken or in flight

- `OCMA-P3` `Phase 0` (`M0–M3`, `<= $55.00` Claude USD) in flight following `Gate 4 v2.2b` `PASS` (`24/24`); `Phase 1` (`<= $240.00`, `n=6`) remains gated on `Phase 0` Go/No-Go + independent `ACCEPT`. Legacy `v1` `6` failed attempts and retired `v2.0`/`v2.2` (`seed=20261217`) preserved verbatim.
- Case `jnwb` (`OCMA-N24`): scaffolding at `cases/jnwb/council/r1/` (`ee22c93`), council not started. Round 4 (`R4-1`) paused (`task-r4-resume`).
- Open: `P-1` (`task-ocma-paper`), `P-5` (`task-j24-rules`), `P-4` (`task-j24-2`).

## Next action

- Complete second adversarial full-tree audit for `HNXJ/ocma` `v0.1.0` Zenodo release candidate (now the `dev` tip carrying the formation regroup), then await maintainer exact-SHA authorization for `main` promotion and GitHub Release `v0.1.0`; `CITATION.cff` `date-released` must equal the release date.
- Complete `OCMA-P3` `Phase 0` (`M0–M3`, `<= $55.00`) and independent `Gate 6` audit before proceeding to `Phase 1` (`n=6`, `<= $240.00`).
