# JNWB `p5.2` PREE+GDSS Scan-and-Improve Tournament — Observational Trajectory (2026-12-14)

- **Source Project:** `HNXJ/jnwb` (`jnwb==0.3.0` released at `9a9e28338fd8f5762d6aa76c8d79eb6138848ff6`; `jnwb/` unchanged)
- **Tournament Closure SHA (`origin/dev`):** `c2267e4be5c334ba3c323bc41cd6c07cbacc2030` (`11,965 passed, 105 skipped, 0 failed`, `22/22` harness gates, `12/12` `docs_form_gate`, `docs_build` PASS)
- **Owner Rulings & Stage 10 Lock SHA (`origin/dev`):** `e9cd16cb06911de5e4815f0869e9da56858a88cf` (`artifacts/rulings/2026-12-14.md`)
- **Stage 10 Locked Package Digests:**
  - `artifacts/manuscript/main.pdf` (`14` pp): `4c48064e0fec7a4fa1dba7bb39bd688d4fe16abeea55a9af0318671e91d56d7c`
  - `artifacts/manuscript/supplement.pdf` (`9` pp): `9a670284e4eb1140eb36ef13d0f8cca61020babfb266a2be4f15ca8a224754ae`
  - `jnwb_p5.2_submission_bundle.zip` (clean-room verified): `ef0525dbdca9417fbcaa0e7075f996807438f7d71f094fae35b55d50dbd821a3`

## 1. Observational Sequence

**Broad diagnosis -> targeted correction -> independent criticism -> residual repair -> qualified closure:**

1. **Block 1 (GDSS Diagnose, 3 parallel `claude-opus-5-5 --effort high` read-only audits):**
   - `domain1_control`: 24 findings (`D1-01..D1-24`), `255s`, `$2.35`
   - `domain2_docs_skills`: 21 findings (`D2-01..D2-19`, 2 `CLEAN`), `480s`, `$3.85`
   - `domain3_manuscript_kit`: 25 findings (`F1–F25`), `217s`, `$1.94`
2. **Block 2 (PREE Plan & Fix):**
   - Manuscript/supplement `Table S1..S12` cross-reference alignment (`0` LaTeX warnings/overfull boxes), collaboration kit + clean-room zip rebuild, `~25` deprecated tutorial/doc kwargs replaced (`-W error::DeprecationWarning` PASS), `docs/laminar.md`, `docs/10_operation_specifications.md`, `docs/references.md`, `docs/documentation_form.md`, numbered H2s in `rf.md`/`execution.md`/`writing_nwb.md`, `v0_3_0_candidates.md` (`260` exports), `CHANGELOG.md` `0.3.0` errata, `openai.yaml`.
3. **Block 3 (GDSS Evaluate, 3 iterative `claude-opus-5-5 --effort high` read-only passes):**
   - `eval` (`373s`, `$4.02`): **`REVISE`** — identified 10 residual defects after Block 2 (`openai.yaml` mismatch, `7` vs `9` of 12 geometries in `laminar.md:148`, `AperiodicFitResult.freq_range` vs `freq_range_hz`, unruled rewrite in `publication_plan.md`, `D1-04`/Neon drift in `cooperation.md`, `CHANGELOG.md` errata wording, `v0_3_0_candidates.md` summary counts, `documentation_form.md` counts, `F8` cross-ref check, `F11` `README_p5.2.md`).
   - `eval2` (`160s`, `$1.27`): **`REVISE`** — 8/10 resolved; caught 2 one-line residual defects (`index.md` word count `449` -> `451`, `pdftotext` `^` anchor skipping form-fed captions `Table S3/S6/S12`).
   - `eval3` (`55s`, `$0.39`): **`ACCEPT`**.
4. **Full-Suite & Enacted Rulings Closure:**
   - Full `jnwb_suite.sh` caught 2 contract-test pins (`SKILL.md:10` `test_claim_wording.py` and `references.md` BH/BY table rows `test_references_resolve.py`) -> repaired and passed at `c2267e4b` (`11,965 passed, 105 skipped, 0 failed`).
   - Owner enacted `D1-01..06`, `D1-17`, `D1-19`, `D1-22`, `D1-23`, `D2-17`, `D2-18`, and Stage 10 lock (`e9cd16cb`).

## 2. Methodological Qualifications (for OCMA)

- **Cost accounting (incomplete):** `$13.82` and `1,540s` cover **only** the six `claude-opus-5-5 --effort high` CLI audits (`$2.35 + $3.85 + $1.94 + $4.02 + $1.27 + $0.39`). Execution, repair, integration, and verification costs (Antigravity host turns + local CPU/LaTeX/pytest runs) are unmeasured.
- **Reviewer independence:** Read-only CLI audits (`GIT: unchanged WORKSPACE: unchanged`) establish operational separation, not cross-model epistemic independence; repeated Opus passes may share blind spots. This trajectory is observational evidence of iterative criticism catching 10+2 real defects, not comparative superiority over alternative formations.
- **Authority boundary (`D1-17`):** Resolved without retrospective fabrication: `61a1f4ca` and `f1b2ee04` recorded as legitimate polish under the project owner's 2026-12-13 in-chat directives; `3b3a8c6f` (`run_p5_2_sensitivity_checks.py` + `results/p5_2_sensitivity_checks.json`) separately adjudicated in `artifacts/rulings/2026-12-14.md`.
- **Calibration limitation (`D2-18`):** Under `vflip_gi(..., omega_cut="geometry")`, held-out `snr=0` null FPR (`n_eval=500`, disjoint Stream B, `root seed = 0`) reaches `0.076` (`38/500`, exact 95% Clopper–Pearson CI `[0.054, 0.103]`) at `64x50` and `64x100` micrometers, above nominal `0.05` (`artifacts/benchmarks/calibration/vflip_gi_calibration.md`, `docs/laminar.md`).
