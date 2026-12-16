# JNWB 0.3.0 Model-Conditioned Efficiency and Execution-Reliability Transfer (`2026-12-13`)

- **Producer (Sections 1–3):** `HNXJ/jnwb@dev` (`55286ff49279b8c585c43b99e0d6ec533d0cd369`), pinned to `jnwb==0.3.0` (`9a9e28338fd8f5762d6aa76c8d79eb6138848ff6`). `55286ff4` supports **only Sections 1–3** (`Exp. 1` and `Exp. 2` primary Oracle Conformity and efficiency results); it does **not** contain or support the later `p4.0` three-construct adjudication (Section 4).
- **Producer (Sections 4–5, historical `p4.0`):** `HNXJ/jnwb@origin/dev@30891da9` ancestor `8cff6a88` (`p4.0`, `blinded_adjudication_qualification_p4.json`, `sha256:96ab2d42`), subject to the adversarial Opus review findings in Section 5 (recorded in `ocma@dev@ac7ff40e`).
- **Producer (Section 6, `p4.1` remotely qualified):** `HNXJ/jnwb@origin/dev@30891da9` (`p5.2` closure, ancestor `bf282e6f` `p4.1` / `e53a0dcd`, with `manifest_sha256.json` `d8f047f6` and `adjudication_summary_p4_1.json` `0d6ac8c9` verified byte-identical on `origin/dev@30891da9`).
- **Owner Holds Preserved:** Stage 10 methodological lock, Stage 13 authorship (`HN` / `#001`), and Stage 15 submission remain owner-held. `origin/main == refs/tags/v0.3.0 == 9a9e2833`.
- **Frozen Protocol Digests (8/8 verified untouched):**
  - Exp. 1: `tasks.json` (`7519a667...`), `generate_benchmark_data.py` (`86aa67f1...`), `scorer.py` (`5bbc3580...`), `run_benchmark.py` (`68f6ef1b...`).
  - Exp. 2: `challenge_tasks.json` (`153d36e9...`), `generate_challenge_data.py` (`a0f9a970...`), `challenge_scorer.py` (`10b8a0f4...`), `run_challenge.py` (`55c833f9...`).

## 1. Experimental Scope & Primary Endpoints (Non-Pooled Studies)

| Study | Design & Inference Unit | Model(s) & Harness | Primary Accuracy (`C0` / `C1` / `C2`) | Primary Contrast (`C2 - C0`) |
|---|---|---|---|---|
| **Exp. 1 (Confirmatory)** | `18` tasks × `3` arms × `3` reps (`162` execs; unit `n = 18` tasks) | `claude-sonnet-5-5` (`claude` CLI, `12` turns, `240 s`, `$1/$200`) | `0.880 / 0.954 / 0.972` | `+0.093`, 95% CI `[0.000, +0.222]`, exact $2^{18}$ $p_{\mathrm{Holm}} = 1.000$ |
| **Exp. 2 (Challenge)** | `12` tasks × `3` arms × `3` models × `2` reps (`216` execs; unit `n = 12` tasks) | `claude-sonnet-5-5`, `claude-haiku-5-5` (`claude` CLI); `gemini-4-carbon-medium` (`agy` CLI; `16` turns, `300 s`, `$2/$150` Anthropic) | Pooled `0.823 / 0.832 / 0.822` | `-0.1 pp`, 95% CI `[-6.6, +7.4] pp`, exact $2^{12}$ $p_{\mathrm{Holm}} = 1.000$ |

- **Statistical interpretation:** Experiment 2 pooled accuracy established **neither superiority nor equivalence** (confidence interval admits meaningful benefits and detriments). Descriptive model differences motivate a **hypothesis of model-conditioned intervention utility**, without establishing a statistically significant model-by-intervention interaction.

## 2. Model-Conditioned Efficiency & Separated Gemini Estimands

| Model | `C2 vs C1` USD Cost | `C2 vs C1` Latency | Completion / Timeouts (`300 s`) | Scope / Telemetry Notes |
|---|---|---|---|---|
| `claude-sonnet-5-5` (Exp. 1) | `-40.4%` (`$0.067` vs `$0.112`, $p_{\mathrm{Holm}}=0.00014$) | `-10.4%` (`12.61` vs `14.08 s`) | `100%` JSON on `C2` (`0` path fail) | `$11.50` total Exp. 1 spend |
| `claude-sonnet-5-5` (Exp. 2) | `-21.4%` (`$2.42` vs `$3.08`, $p_{\mathrm{Holm}}=0.0107$) | `-12.4%` (`20.1` vs `23.0 s`) | `100%`, `0/24` timeouts | Comparable Anthropic USD |
| `claude-haiku-5-5` (Exp. 2) | `+42.4%` (`$0.188` vs `$0.132`, $p_{\mathrm{Holm}}=0.0039$) | `+46.4%` (`27.5` vs `18.8 s`) | `100%`, `0/24` timeouts | Turns `7.42` vs `5.67`; tokens `+40.6%` |
| `gemini-4-carbon-medium` (Exp. 2) | `null` (unmeasured) | `+3.7%` (`251.8` vs `242.8 s`) | JSON `70.8 / 66.7 / 62.5%`; timeouts `7 / 10 / 9` of `24` | Tokens `6.51M / 17.40M / 15.90M`; `2` `C1` trials wrote JSON before timeout |

- **Gemini 3-estimand separation:** (1) unconditional primary (`0.670 / 0.667 / 0.625`), (2) completion (`70.8% / 66.7% / 62.5%`) and timeouts (`29.2% / 41.7% / 37.5%`), (3) exploratory descriptive conditional accuracy (`0.946` [`10/12` tasks] on `C0`, `1.000` [`8/12` tasks; `14/24` non-timeout] on `C1`, `1.000` [`8/12` tasks] on `C2`), explicitly flagged as selection-biased.
- **Preserved confounds & negatives:** Cross-family comparisons potentially confound model capability with execution harness (`claude` vs. `agy` CLI), inference config, and `300 s` timeout sensitivity. `T04` `NaN`-onset oracle (`-0.0278`/arm, `0.000` contrast bias) and `T09` `C0` cluster failures (`3`) are preserved alongside `18/18` (`100%`) `CH12` reproducibility.

## 3. Methodological Implications for OCMA

1. **Separate three execution endpoints whenever timeouts occur:** unconditional primary performance, completion probability, and selection-biased conditional accuracy.
2. **Distinguish null contrast from equivalence:** report wide confidence intervals explicitly as establishing neither superiority nor equivalence.
3. **Separate model capability from harness/timeout confounds and keep cost units comparable:** never mix metered USD telemetry (`claude` CLI) with unmetered token-only runs (`agy` CLI).

## 4. `2026-12-13 p4.0` Addendum — Three-Construct Separation & Blinded Semantic Adjudication (Historical Lineage; Superseded by `p4.1` in Section 6)

- **Provenance & status:** Sourced from `HNXJ/jnwb@origin/dev@30891da9` ancestor `8cff6a88` (`p4.0`, `blinded_adjudication_qualification_p4.json`, `sha256:96ab2d42`; recorded in `ocma@dev@ac7ff40e`), **not** `HNXJ/jnwb@dev@55286ff4`. Historical `p4.0` values are preserved below as a distinct measurement lineage superseded by the closed `p4.1` dual-rater reconciliation in Section 6.
- **Three distinct dependent evaluation constructs over the same `378` underlying executions (`jnwb` `p4.0`, `blinded_adjudication_qualification_p4.json`):**
  1. **Oracle / Methodological Conformity (preregistered primary):** `Exp. 1`: `0.880 / 0.954 / 0.972` ($p_{\mathrm{Holm}} = 1.000$); `Exp. 2 pooled`: `0.823 / 0.832 / 0.822` ($p_{\mathrm{Holm}} = 1.000$).
  2. **Blinded Scientific Correctness (61-item blinded adjudication: 49 non-1.0 non-timeout + 12 shuffled `1.0` controls; 0 leaked arm/model/path tokens; `12/12` controls `1.0`):** `Exp. 1`: `0.963 / 0.981 / 1.000` ($p_{\mathrm{Holm}} = 1.000$); `Exp. 2 pooled`: `0.872 / 0.861 / 0.851` ($C_2 - C_0 = -2.1\text{ pp}$, 95% CI $[-10.4, +6.3]\text{ pp}$, $p_{\mathrm{Holm}} = 1.000$).
  3. **Execution Reliability (non-timeout JSON completion):** `Exp. 1`: `0.963 / 0.981 / 1.000`; `Exp. 2 pooled`: `0.903 / 0.861 / 0.875` (`Gemini`: `0.708 / 0.583 / 0.625`).
- **Diagnostic breakdown (`49` non-1.0):** `9` `T04` oracle defects (`NaN` onset), `14` `CH01` unit-ID indexing conventions (`370` vs. `148`), `13` valid alternative implementations (`3` `T09`, `10` `CH04`), and `13` genuine methodological errors (`11` `CH07` naive dB/filtering, `1` `CH04` `onset=12.0 ms`, `1` `CH10` missed `unit_contradiction`).
- **Generalizable OCMA lesson:** Automated rubric conformity conflates oracle/indexing artifacts with genuine scientific errors; blinded semantic adjudication with explicit calibration controls and zero-token-leak checks separates the two without altering preregistered primary endpoints. Residual indirect de-blinding risk (arm-correlated implementation signatures) must be explicitly declared.

## 5. `2026-12-13` Adversarial Opus Review of `JNWB p4.0` (`8cff6a88`) & Methodological Lesson

- **Observed review telemetry (`delegate-claude-opus-p4/{meta.json,result.md}`):** `claude-opus-5-5` (`effort: high`, read-only `plan` mode), `wall_s = 312.24 s`, `cost_usd = $2.2457` (`34,475` output tokens incl. `22,556` thinking tokens; `2,527,479` cache-read; `131,317` cache-creation; `50` uncached input). Returned **`VERDICT: REVISE`** (`2` blockers, `9` major, `12` minor, `6` strengths including verified numerical arithmetic) after a prior `p4.0` manuscript referee returned `ACCEPT` (`p4_0_manuscript_referee.md`).
- **Substantiated findings affecting `C11` (historical `p4.0` lineage; superseded by `p4.1` in Section 6):**
  1. **`B2` (Non-reproducible adjudication & undisclosed rater):** Packet, key, and verdicts (`jnwb_p3_blinded_*`) sat only in unarchived temp cache (`<local-temp-cache>/`); rater identity/prompt were undisclosed (2-minute write window implies automated LLM grading), and justifications quoted oracle values (`oracle access`).
  2. **`M1` (One-sided upward bias & vacuous calibration controls):** Only non-`1.0` executions were adjudicated (`1.0` assumed correct, so oracle false positives were unexamined), and all `12/12` calibration controls were valid items (error-catching sensitivity unmeasured).
  3. **`M2` (`Exp. 1` ceiling floor):** Oracle contrast had `n_nonzero_tasks = 2` and blinded contrast had `n_nonzero_tasks = 1`, giving minimum two-sided exact $p$-values of `0.5` and `1.0` respectively — non-identifiable at ceiling rather than a confirmed null.
  4. **Broader `p4.0` scientific blockers/majors (`B1`, `M3`–`M9`):** DANDI schedule-only control used the wrong trial index (`finite_idx % 4` over 125 trials instead of grating-trial ordinal where `(45, 45, 45, 135) x 25` is periodic), plus `vFLIP-GI` population-shift, estimand, bootstrap-undercoverage (`82.5%`), band-definition, and MNE-parity defects.
- **Methodological lesson (observational, no controlled reviewer-model claim):** **Reviewer acceptance and numerical receipt correspondence do not establish scientific validity.** A prior `p4.0` referee accepted the manuscript and arithmetic reproduced against JSON receipts, yet an adversarial read still uncovered `2` blockers and `9` majors in controls, adjudication design, and statistical identifiability. This is preserved as an observational case study (`$2.2457`, `312.24 s`, adversarial mandate, single instance) **without claiming controlled superiority of one reviewer model**. Historical note: Section 6 below records the closed `p4.1` reconciliation (`HNXJ/jnwb@origin/dev@30891da9`, `p4.1@bf282e6f`).

## 6. `2026-12-13 p4.1` Dual-Rater Reconciliation — Remotely Qualified `HNXJ/jnwb@origin/dev@30891da9` (`p4.1@bf282e6f`)

- **Provenance & remote qualification:** `HNXJ/jnwb@origin/dev` advanced to `30891da96173052306f4fccee59800dce7bb389c` (`p5.2` final referee closure, preserving `bf282e6f` `p4.1` and `8cff6a88` `p4.0` as ancestors, and `55286ff4` / `jnwb==0.3.0@9a9e2833` for `Exp. 1/2` primary endpoints). Both `manifest_sha256.json` (`d8f047f6...`) and `adjudication_summary_p4_1.json` (`0d6ac8c9...`) are verified byte-identical on remote `HNXJ/jnwb@origin/dev@30891da9`. Both `p4.0` (`8cff6a88`) and `p4.1` (`bf282e6f`) are preserved as distinct measurement lineages.
- **Archived adjudication provenance (`artifacts/manuscript/results/adjudication_p4_1/manifest_sha256.json`, SHA-256 `d8f047f67e08148e0efb050ebe4ec956651b6eff5a8f3e80ae7a0d23990a21d1`):** `n_total = 85` (`non_1_0: 49`, `orig_1_0_audit: 24`, `planted_wrong_control: 12`), `zero_forbidden_token_leaks: true`. SHA-256 digests (`9/9` manifest entries):
  - `adjudication_summary_p4_1.json`: `0d6ac8c9d22f41f0d821f57c0294b390613606a290e66310d0bbd247829d9216`
  - `packet.json`: `39aac6fc15df4bdedc29a7795b186a964095126e57bc4d59983bab03affbab66`
  - `key.json`: `bc9d5bfbaad9cc88a9162deface552a78ac17994acfa6a53a14408cf674af107`
  - `oracles_exp1.json`: `47c65c5743ff43ccce79616077b13e23ef721f1ef97c30577d6b9d33557bb1f1`
  - `oracles_exp2.json`: `541709b0e1abeabd6676a0a790d43960b8fee5a179c23bc8a6e3b257c50e8ac0`
  - `rater_configs.json`: `70099e59e9a423cfc6db4b0ebb71fc817393f84086716b4a411d6bfa87bcef16`
  - `rubric_and_prompt.md`: `982900acb818ed60c4400c230bf2de545864c1eb0a262bd98171902287d03211`
  - `verdicts_rater1_gemini.json`: `a645bb4cae523e61a168beb556b7bf4d204c3b3c4d6ee439d1c55659a1171289`
  - `verdicts_rater2_sonnet.json`: `e3c2495bb62df80d63e18427d85a85016bf7c3ca8eb53f9ee3e2249553a13256`
- **Dual-rater configuration & blinding (`rater_configs.json`):**
  - `rater1`: Google Gemini (`gemini-4-pro-preview (inherited host research session model)`), `default` effort in read-only research sandbox (zero file-write tools), `85` verdicts, unmetered (no CLI wall/cost receipt).
  - `rater2`: Anthropic Claude (`claude-sonnet-5-5`), `medium` effort, isolated CLI (`--permission-mode plan`, `--disallowedTools Edit,Write,NotebookEdit`, cwd containing only `rubric_and_prompt.md` and `packet.json`), `85` verdicts, `54.92 s`, `$0.3605573` (`$0.3606`).
  - Blinding stripped `experiment`, `arm`, `model`, `rep`, `frozen_score`, and `planted_corruption`, showing `adj_id`, `task_id`, `task_title`, `task_prompt`, `oracle_reference`, and `agent_output` (oracle values shown to verify numerical equivalence).
- **Construct, reliability, and validity (`adjudication_summary_p4_1.json`):**
  - **Three-way separation:** **Construct** (what scientific correctness means), **Reliability** (whether independent measurements agree), and **Validity** (whether those measurements recover actual scientific correctness — retained explicitly as an unresolved methodological limitation).
  - **Conservatism is not calibration:** Under binary correctness and conditional independence, conjunctive $S_{\mathrm{consensus}} = \min(S_{\mathrm{R1}}, S_{\mathrm{R2}})$ yields $\mathrm{TPR}_\land = \mathrm{TPR}_1\mathrm{TPR}_2$ and $\mathrm{FPR}_\land = \mathrm{FPR}_1\mathrm{FPR}_2$ (suppressing false acceptance while increasing false rejection, and correlated rater errors weaken the benefit). Neither agreement nor conservative aggregation establishes validity.
  - **Inter-rater reliability (`n = 85`):** binary agreement `77.6%` (`0.7765`), Cohen's $\kappa = 0.5629$, continuous MAE `0.0945`.
  - **Per-stratum counts:**
    - `non_1_0` (`n = 49`): `r1_valid_1_0 = 26`, `r2_valid_1_0 = 12`, `r1_caught_error = 23`, `r2_caught_error = 37`, `both_caught_error = 23`, binary agreement `71.4%` (`0.7143`).
    - `orig_1_0_audit` (`n = 24` of `300`, leaving `276/300 = 92.0%` unaudited): `r1_valid_1_0 = 24`, `r2_valid_1_0 = 22`, `r1_caught_error = 0`, `r2_caught_error = 2`, `both_caught_error = 0`, binary agreement `91.7%` (`0.9167`).
    - `planted_wrong_control` (`n = 12`): `r1_valid_1_0 = 0`, `r2_valid_1_0 = 3`, `r1_caught_error = 12`, `r2_caught_error = 9` (`3` missed), `both_caught_error = 9`, binary agreement `75.0%` (`0.75`).
- **`p4.1` consensus (`min(R1, R2)`) exploratory semantic outcomes:**
  - `Exp. 1` (`n = 18` tasks): `C0 = 0.954` (`0.953704`), `C1 = 0.981` (`0.981481`), `C2 = 1.000` (`1.0`); `C2 - C0 = +0.046296`, 95% CI `[0.0, 0.129630]`, `p_exact = 0.5`, `n_nonzero_tasks = 2`, `min_achievable_two_sided_p = 0.5`, `p_holm = 1.0` (`rater1_gemini`: `0.963/0.981/1.000`, `n_nz = 1`, `min_p = 1.0`; `rater2_sonnet`: `0.954/0.981/1.000`, `n_nz = 2`, `min_p = 0.5`).
  - `Exp. 2` pooled (`n = 12` tasks): `C0 = 0.812` (`0.811667`), `C1 = 0.825` (`0.825417`), `C2 = 0.818` (`0.818472`); `C2 - C0 = +0.006806` (`+0.7 pp`), 95% CI `[-0.055833, +0.080972]` (`[-5.6, +8.1] pp`), `p_exact = 0.84375`, `n_nonzero_tasks = 6`, `min_achievable_two_sided_p = 0.03125`, `p_holm = 1.0` (`rater1_gemini`: `0.854/0.851/0.840`, `-1.4 pp`, `p_holm = 1.0`; `rater2_sonnet`: `0.812/0.825/0.818`, `+0.7 pp`, `p_holm = 1.0`).
  - **Scientific shift vs. `p4.0`:** Under conservative `min(R1, R2)` consensus, `Exp. 2` pooled Blinded Scientific Correctness (`0.812/0.825/0.818`) drops slightly *below* Oracle Conformity (`0.823/0.832/0.822`), reversing `p4.0`'s apparent excess (`0.872/0.861/0.851`) because `R2` Sonnet caught `37/49` `non_1_0` errors (vs. `R1` `23/49`) and flagged `2/24` `orig_1_0_audit` items (vs. `R1` `0/24`).
- **Complete adversarial review–correction cycle (natural collective-learning evidence, observational):**
  - Trajectory: `p4.0` prior referee (`ACCEPT`) -> adversarial Opus `p4.0` review (`claude-opus-5-5` high, `312.24 s`, `$2.2457`, `VERDICT: REVISE`: `2` blockers, `9` majors, `12` minors) -> `p4.1` dual-rater adjudication (`R2` Sonnet `$0.3606`, `54.92 s` + unmetered `R1` Gemini) and schedule/MNE/vFLIP fixes -> Opus `p4.1` re-review (`claude-opus-5-5` high, `144.66 s`, `$1.3506`, `VERDICT: ACCEPT`, `0` blockers, `3` non-blocking open items) + fresh `research` referee (`950252a9`, `VERDICT: ACCEPT`).
  - Total metered cycle cost: **`$3.9569`** (`511.82 s`), excluding unmetered `R1` Gemini and fresh `research` referees (`18daa587`, `950252a9`). This is resource accounting only, **not** a demonstration of cost-effectiveness without complete costs and a comparative baseline, and makes no claim of controlled reviewer-model superiority.
- **Remaining limitations & future design guidance:** `92.0%` (`276/300`) of original `1.0` trials remain unaudited; `R2` Sonnet missed `3/12` planted-wrong controls (`R1` `0/12`); bidirectional same-family overlap (`R1` Gemini on Gemini `Exp. 2` outputs; `R2` Sonnet on Claude outputs); missing CLI wall/cost receipt for `R1` Gemini; `Exp. 1` ceiling non-identifiability (`n_nz = 2/1`); and unresolved adjudication validity. Future controlled experiments should prospectively stratify audits across score levels, model families, and error classes with independently established reference labels.

## Addendum (2026-12-13): `p5.0 → p5.1 → p5.2` Presentation & Inferential Tightening (`jnwb@61a1f4ca`)

- **Observational, non-comparative PREE–GDSS trajectory:** Over frozen `jnwb==0.3.0` (`9a9e2833`) and frozen `p4.1` numerical evidence, three presentation-and-rigor cycles (`p5.0@39501e0f` → `p5.1@cce86f9b` → `p5.2@61a1f4ca`) raised direct scientific referee assessment from `79/100` (REVISE: `M1–M7`, `S1–S10`) to `92/100` (ACCEPT WITH MINOR CORRECTIONS: `R1–R6`) to `96/100` (ACCEPT), **without** modifying released software, running new benchmarks, or altering frozen numerical results.
- **Key methodological tightening:**
  1. Separated arithmetic ($D_{\mathrm{arith}}$) vs.\ geometric ($D_{\mathrm{geom}}$) trial-ratio estimands as *estimand sensitivity* rather than universal error (`M1`, `R1`).
  2. Formalized `vFLIP-GI` as the centered log-ratio (CLR) maximal-invariant projection $H = I - \frac{1}{K}\mathbf{1}\mathbf{1}^\top$ on $P, Q \in \mathbb{R}_{>0}^{N \times K}$, separating observation-model equivalence, CLR redistribution, and adaptive-estimator failure (`M4`, `R2`).
  3. Distinguished target discrepancy, finite-sample bias, variance, and Monte Carlo reference uncertainty ($\tilde{z}_{\mathrm{pop},M}$), and separated bootstrap interval coverage from abstention recovery (`M5`, `M6`, `R5`, `R6`).
  4. Qualified unequal-window swap exchangeability (`M2`), selection-conditioned illustrative units (`M3`), sign-flip exchangeability (`R3`), and partial `73/378` adjudication (`R4`).
- **Scope caveat:** Observational single-manuscript trajectory; does not establish comparative superiority of this formation over alternative review workflows.
