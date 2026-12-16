# JNWB 0.2.20 Maturity Campaign, GDSS & Independent Gemini Neon Peer-Review Transfer (`2026-12-08/09`)

- **Producer:** `HNXJ/jnwb@dev` (`96beafda` -> `8a802dd49cbc6a6c5e051f694c888ce4b56217de`, **FROZEN RC**)
- **Qualified Runtime Baseline:** `f405f80b55f1d6f7e75f0172ce49c9290930f147` (`11,846 passed, 33 skipped, 31 xfailed, 36 subtests passed, 0 failed` in `334.26 s`; `8a802dd4` adds the 1-commit `RECEIPT_ONLY` closure delta)
- **Owner Holds & Deferrals:** `origin/main` untouched at `40612106`; `v0.2.20` untagged; TestPyPI/PyPI/GitHub Release held (`20-15`, `AUTONOMY: none`). `JNWB-033` and further backend improvements are deferred to `0.2.21`.

## 1. Documentation & Skill Condensation (`20-25`, `20-26`)

| Artifact / Metric | Before (`96beafda`) | After (`8a802dd4`) | Delta & Evidence |
|---|---:|---:|---|
| Skills (`14` shipped + `3` repo-only) | 60 files | 59 files | `jnwb-qc` 5 fragment files consolidated into 2 `references/` docs; `jnwb-mne`, `jnwb-paradigm`, `jnwb-nwb-data` verbose rows moved to `references/` |
| Always-loaded `SKILL.md` footprint | `67,410 B` (`7,805` words, `1,068` lines) | `58,194 B` (`6,625` words, `1,015` lines) | `-9,216 B` (`-13.7%`), `-1,180` words (`-15.1%`); `test_skills_validation.py` `96/96` preserved |
| On-demand `references/*.md` | `73,091 B` (`8,794` words) | `80,912 B` (`9,557` words) | `+7,821 B` (`+10.7%`); total `-1,395 B` (`-1.0%`) |
| Public docs surface (`docs/`) | Pre-campaign | Upgraded (`docs_form_gate.py` `12/12`, `docs_build.py` `1.12 s`) | Upgraded `install.md`, `execution.md` (CPU/CuPy/JAX contracts + `OMP_NUM_THREADS=1` table), `laminar.md` (`evoked_csd_sink` `C1+C2+C3` vs legacy, physical vs standardized strength, preserved `SNR=0` & `D_cm` negatives), `mne.md`, `reading_nwb.md`, `writing_nwb.md` (`jnwb.jaxfne`), `common_mistakes.md` |

## 2. GDSS 9-Dimension Technical Challenge (`20-27`, `63f38fc1`)

Executed independent technical probes across 9 dimensions (`artifacts/evidence/0.2.20/gdss_challenge_receipt.md`):
- **Math & precision:** Constant/linear CSD annihilation (`atol=1e-10`), Gaussian sink recovery (`ch=8.0`), `aggregate_to_db` `geomean`/negative refusals, unidirectional AR `granger` (`x->y=1.280 >> y->x=0.0007`), `evoked_csd_sink` scale invariance (`1e-9..1e3`), `complex_tfr` CPU `complex64` vs `complex128` (`rel_err=3.56e-08`), CuPy CUDA (`rel_err=2.78e-07`), JAX JIT GPU (`rel_err=3.73e-07`).
- **Null controls (`SNR=0`, 40 white-noise probes, 16 ch x 200 ms):** `edge=0/40` (`edge_policy="interior"`), `global=40/40` (confirming unadjusted `min_sink_z=3.0` global false acceptance caveat).
- **Contract defect caught & fixed:** `TestTheDeviceDocumentationMatchesTheCode.test_the_install_page` caught removed GPU sentences in `docs/install.md`; restored and verified (`112 passed, 6 skipped`).

## 3. Natural Ontology-Constrained Actor–Critic Trajectory & Cost Telemetry (`20-28`, Gemini Neon R1–R3)

Three independent read-only referee rounds executed via `agy` (`gemini-4-neon-high`), preserving each report verbatim (`artifacts/evidence/0.2.20/neon_audit_r1.md`..`r3.md`) alongside actor responses (`neon_audit_response.md`, `neon_audit_r2_response.md`) and red-first commits:

| Stage / Round | Role / Conv ID | Target / Commit | Verdict / Outcome | Score (`/100`) | Observed Wall & Token Telemetry (`in / out / thinking`) |
|---|---|---|---|---:|---|
| **Referee R1** | `gemini-4-neon-high` (`b272a007`) | `63f38fc1` | `MAJOR REVISION` | **64** | `402 s`, `558,771 / 55,347 / 30,093` (USD `NOT_RECORDED`) |
| **Actor Fix R1** | Main execution | `62d7e7d5` | Fixed `F01–F13` (`0` `frozen_validated.json` edits); introduced `R2-01` `NameError` & 2 verification lapses | — | Actor tokens/USD `NOT_RECORDED` |
| **Referee R2** | `gemini-4-neon-high` (`b69b8703`) | `62d7e7d5` | `MINOR REVISION` | **83** (`+19`) | `278 s`, `273,980 / 37,788 / 25,918` (USD `NOT_RECORDED`) |
| **Actor Fix R2** | Main execution | `bc92c1ba`, `43b08705` | Fixed `R2-01..R2-06`; measured `wave9_before_0.2.19.json` (`40612106`) & re-ran `B01–B09` under `OMP_NUM_THREADS=1` | — | `42 s` (`B01–B09`+report) + `38 s` (`0.2.19` Wave 9); actor tokens/USD `NOT_RECORDED` |
| **Referee R3** | `gemini-4-neon-high` (`25d1e2d0`) | `43b08705` | **`ACCEPT`** | **97** (`+14`) | `182 s`, `167,092 / 24,452 / 15,487` (USD `NOT_RECORDED`) |
| **Actor Polish & Closure** | Main execution | `71022fc7` -> `d1a5b7cf` -> `f405f80b` -> `8a802dd4` | Fixed `R3-01..R3-03` minor polish; refreshed `vflip2` receipts; fixed contract/gitignore/echo; qualified full suite + `release_gate.py` | — | `jnwb_suite.sh` `334.26 s`; `release_gate.py` `671.49 s`; `calibrate_curation.py` `135.5 s`; `vflip2` receipts `~125 s`; actor tokens/USD `NOT_RECORDED` |
| **Neon Referee Totals** | 3 read-only rounds | `63f38fc1 -> 43b08705` | `64 -> 83 -> 97` (`ACCEPT`, `0` blockers/majors) | **+33** | **`862 s`**, **`999,843 in / 117,587 out / 71,498 thinking`** (`USD = NOT_RECORDED / UNKNOWN`) |

### Criteria Score Progression (`R1 -> R2 -> R3`)

| Criterion | Weight | R1 | R2 | R3 |
|---|---:|---:|---:|---:|
| Scientific & mathematical rigor | 25 | 17 | 22 | **24** |
| MNE, NWB & JaxFNE interop & metadata integrity | 20 | 10 | 15 | **19** |
| Numerical stability, CPU/GPU parity & performance evidence | 15 | 9 | 12 | **15** |
| Documentation quality & docs–implementation agreement | 15 | 9 | 13 | **14** |
| Skills & progressive context retrieval quality | 10 | 7 | 9 | **10** |
| Verification, null controls & release integrity | 15 | 12 | 12 | **15** |
| **Total** | **100** | **64** | **83** | **97** |

## 4. Preserved Failure Modes & Negative Scientific Controls

1. **Introduced `NameError` regression (`R2-01`) and false verification claim:** Commit `62d7e7d5` added `warnings.warn(...)` in `jnwb/mne/_analysis.py:243,253` without `import warnings`, while `neon_audit_response.md:12` claimed the multi-channel `connectivity` warning was verified in `tests/test_mne_analysis.py` (never exercised). Neon R2 caught the unexecuted path; `bc92c1ba` added `import warnings`, moved the 1-D continuous check ahead of `_collapse_region`, and added a `pytest.warns(UserWarning)` + `rel=1e-12` multi-channel test.
2. **Vacuous verification finding (`R2-05`):** Commit `62d7e7d5` shifted both `x` and `y` by equal `1e8` in `tests/test_statistics.py:test_unpaired_perm_t_two_pass_cancellation_guard`. Because `pooled_c = pooled - mu` removed the shared `1e8` offset before `_unpaired_perm_t`, `c1`/`c2` never triggered and the test passed even if the guard were deleted. Neon R2 caught the vacuity; `bc92c1ba` replaced it with separated group means (`0` vs `1e8`, SD `1.0`), an identity-permutation stub, an explicit non-vacuity check (`v1_naive * (n1 - 1) <= 1e-8 * ss1`), and `rtol=1e-11` agreement against `_calc_t_unpaired`.
3. **Preserved negative scientific controls:**
   - `vflip2` planted recovery remains `29/100` (target `>=90/100`, missed) and matched `SNR=0` null acceptance remains `24/100` (target `<=5/100`, missed) (`artifacts/evidence/0.2.13/vflip2_recovery.json`, `vflip2_nuisance.json`, `docs/laminar.md`).
   - `evoked_csd_sink` under `SNR=0` null at unadjusted `min_sink_z=3.0`: `edge_policy="interior"` eliminates outer-contact edge hits (`0/50` [`0.00`]), whereas global shaft-wide false acceptance remains `50/50` (`1.00`) on 32-ch white noise, `49/50` (`0.98`) on 40 Hz LP noise, and `40/40` (`1.00`) on 16-ch white noise (`docs/laminar.md:229`, `csd_corrections_receipt.md`).
   - `18-15` CSD-vs-MUAe divergence (`[withheld under unpublished empirical firewall]`) preserved as a negative result (`csd_muae_attribution_receipt.md`; empirical details governed by Omission firewall).

## 5. `OMP_NUM_THREADS=1` Performance Summary (`0.2.19@40612106/dedc1c6d` -> `bc92c1ba`)

- Macro `B01–B09` (`OMP_NUM_THREADS=1`): `import jnwb` `629.83 -> 8.27 ms` (`76.15x`), `fit_exponential_onset` `34.84x`, `jrsa_rsa` `28.99x`, `events` `23.93x`, `vflip2` `15.72x`, `aperiodic_fit` `13.47x`, `jrsa_dcor` `13.30x`, `granger` `13.04x`, `cross_area_coherence` `11.18x`, `acquisition_channel` `9.00x`, `complex_tfr_32x8000x40_cpu` `197.63 -> 174.88 ms` (`1.13x`), `compute_multitaper_psd_64x8192` `48.41 -> 30.67 ms` (`1.58x`), `xflip` `1077.49 -> 650.63 ms` (`1.66x`).
- Wave 9 (`OMP_NUM_THREADS=1` vs `0.2.19@40612106`): `vflip2 (random PSD)` `2642.77 -> 173.02 ms` (`15.27x`), `jrsa (hsic)` `5.52x`, `jrsa (rv)` `3.42x`, `jrsa (cka)` `3.40x`, `nested_cv_linear_svm` `11885.62 -> 5268.20 ms` (`2.26x`), `phase_slope_index` `22.17 -> 10.02 ms` (`2.21x`), `complex_tfr` CuPy CUDA `3.12 ms` (`rel_err=3.42e-07`), JAX JIT GPU `4.91 ms` (`rel_err=3.73e-07`).

## 6. Final Local & Remote Qualification (`8a802dd4`)

- **Full local suite (`jnwb_suite.sh` at `f405f80b`):** `11,846 passed, 33 skipped, 31 xfailed, 36 subtests passed, 0 failed` (`334.26 s`).
- **Clean-clone `release_gate.py` (`8a802dd4`, `JNWB_SKIP_CI_CHECK=1`):** exit `0`, `11,905 passed, 103 skipped, 31 xfailed, 36 subtests passed` (`671.49 s`), peak RSS `111.8–221.4 MiB <= 505.875 MiB`, all 6 tutorials passed against installed wheel, all 38 declared dependency floors installable on `cp312`, `harness_gate.py` `22/22`, `docs_form_gate.py` `12/12`, `docs_build.py` `1.12 s`, `ruff C901` clean.
- **Remote `dev` CI (`workflow.yml`, run `48320820332` at `8a802dd4`):** `conclusion: success` across `Python 3.12`, `Python 3.15`, `dependency floors (Python 3.12.0)`, `pandas 3 (Python 3.13)`, `Build & Validate Distribution`, and `Find a passed main run` (publish/release jobs skipped on `dev`).

## 7. Independent OCMA Investigation Request (`OCMA-TIMING-REQ`)

During `jnwb -> ocma` transfer verification on the primary workstation, `tools/check_config.py` and `tools/check_ocma1_submission.py` passed (`frozen.ok=true`, `integrated.ok=true`), and `176/177` OCMA `pytest` cases passed. The sole failure occurred in `cases/ocma3_escalation/test_ocma3_v2_harness.py::test_probe_v6_verify_all_8_tasks` at `cases/ocma3_escalation/probe_v6_falsify.py:1747`:

- **Observed failure (2 independent runs):** `AssertionError: K01_reactive_dag_glitch: reference oracle took 2.3763s (>=2s)` (full-suite run under concurrent load) and `2.4654s (>=2s)` (targeted re-run), while `ref_vis_ok=True` and `ref_failed=[]`.
- **Action requested:** Please investigate this host-sensitive timing assertion independently **without weakening the intended performance contract** (e.g., separating Python/pytest subprocess startup overhead from algorithmic oracle runtime).
