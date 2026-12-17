# `OCMA-P3` `Phase 0` — Stages 1–3 Deterministic Interim Checkpoint

> **Interim Status (`Phase 1` Held):** `Phase 0` Stages 1–3 (`Gate 1`–`Gate 3`, `P3-01` calibration anchor, and all `36/36` prospective trials across `P3-09`, `P3-08`, and `P3-02`) are complete and uncontaminated under [EXPERIMENTAL_SPECIFICATION.md](EXPERIMENTAL_SPECIFICATION.md) (with Amendments `v1.1` and `v1.2`). **`Gate 4` (`R2`) calibration and blinded `36`-run dual-rater adjudication (`R1`/`R2`) remain blocked (`0/36` adjudicated)** on external CLI provider quotas (`Cursor` monthly quota exhausted until `2027-01-07`; `OpenCode` Zen free tier HTTP `429`; `OpenCode Go` workspace HTTP `403`). **Option 1** is selected: resume `Gate 4` and blinded adjudication once `Cursor` (or an equivalent non-Anthropic/non-Google provider) is configured.

Canonical machine-readable provenance: [phase0_deterministic_summary.json](phase0_deterministic_summary.json).

---

## 1. Phase 0 Gate Readiness (`Phase 1` Held)

| Gate | Requirement | Status | Observed Evidence |
|---|---|---|---|
| **Gate 1** | Isolated `jnwb==0.3.1` env & pinned data | **PASS** | `venv_a0` (Python `3.14.4`, `40` pkgs, `import jnwb` blocked); `venv_jnwb` (`PyPI jnwb==0.3.1`, non-editable, `272` exports, `14` skills, `47` pkgs); `8` SHA-256 pinned NWB files = `1.4139 GB < 1.5 GB`. |
| **Gate 2** | Zero cross-arm / cross-session leakage | **REPAIRED → PASS** | Fixed parallel cross-trial process kill and missing `killpg` timeout reaping before sequential `P3-08` `A1`/`A2` rerun (`0/36` isolation violations, `0` `writer_failed_other`, `0` post-`trial_meta.json` writes in rerun; `1` pre-fix `P3-08/A3/202601` disk orphan quarantined, `0` stray processes). |
| **Gate 3** | `DANDI:000011` (`P3-06_PROBE`) refusal fidelity | **PASS** | `4/4` arms (`A0`–`A3`, seed `202601`) emitted `UNASSESSABLE:MISSING_UNITS` (`$0.3731` total; peak RAM `56.60–117.61 MB`). |
| **Anchor** | `P3-01` (`DANDI:000253` excerpt) calibration | **PASS** | `4/4` arms `L1=L2=L3=PASS`, `det_rerun_max_abs_diff=0.0`, `synthetic_recovery_passed=true` (`$1.4726`; `A3` critic `REVISE` caught `5` defects). |
| **Gate 4** | Blinded `24`-pkt calibration (`TPR>=85%`, `FPR<=15%`) | **BLOCKED (`R1` PASS, `R2` PENDING)** | Attempt #1: `R1` (`opencode/deepseek-v4.1-flash-free`) passed `24/24` (`TPR=1.0000` `12/12`, `FPR=0.0000` `0/12`); `R2` (`agent/grok-4.7-high`) succeeded on `7/24` (`CAL-01`, `CAL-03`–`CAL-08`) and failed `17/24` (`CAL-02` at `123.66 s`, then `CAL-09`–`CAL-24` Cursor quota exhaustion; `r2_metrics` `fpr=0.8333` reflects coercing `17` `null` responses to `pass=0`). Attempt #2: `R2` (`opencode/nemotron-3.5-super-vl-free`) hit `24/24` HTTP `429` errors (`R1` hit `13/24`). |
| **Gate 5** | Budget compliance (`<= $75`, `<= 8 GB` RAM, `< 1.5 GB` disk) | **PASS** | Metered Claude spend: `$1.8456` (Stage 2) + `$10.1501` (Stage 3) = **`$11.9957`** (lower bound: `7` `900 s` `P3-08` writer timeouts + `2` `480 s` `A3` revision timeouts); max RAM `607.42 MB`; disk `1.4139 GB`. |
| **Gate 6** | Non-writer audit & owner `Phase 1` sign-off | **PENDING** | `0/36` prospective runs blindly adjudicated by `R1`/`R2`. |

---

## 2. Clean Prospective Results (`36/36`, Stages 1–3 Only)

> **Cost accounting note:** Nine Claude invocations across `9` prospective runs hit wall-clock caps with `cost_usd=null` (`$0.0000` metered USD): `7` initial `P3-08` writer runs (`1` in `A0`, `2` in `A1`, `2` in `A2`, `2` in `A3`, `900 s` `list_timeout`) plus `2` `A3` revision runs (`P3-02/A3/202603` and `P3-08/A3/202603`, `480 s` timeout; initial writers in those two runs remained metered). Across arms/papers, unmetered calls span `A0`: `1`, `A1`: `2`, `A2`: `2`, `A3`: `4` (`P3-09`: `0`, `P3-08`: `8`, `P3-02`: `1`). Reported dollar totals are therefore strict metered lower bounds on Anthropic spend and remain well below the `$75.00` `Phase 0` ceiling.

### 2.1 Aggregated by Experimental Arm (`n = 9` per arm; `3` papers × `3` seeds)

| Arm | `L1` PASS | `L2` PASS (`det` & `syn`) | `L3` PASS / FAIL | `900 s` Exec Timeouts | Writer OK / Timeout | Metered Claude USD (Mean) | Median Wall (s) | Max RAM (MB) |
|---|---|---|---|---|---|---|---|---|
| **A0** | `9/9` | `9/9` | `5` / `4` | `0` | `8` / `1` | `$1.8432` (`$0.2048`) | `158.97` | `607.42` |
| **A1** | `7/9` | `7/9` | `4` / `5` | `2` | `7` / `2` | `$2.3450` (`$0.2606`) | `205.06` | `398.82` |
| **A2** | `7/9` | `7/9` | `4` / `5` | `2` | `7` / `2` | `$2.3274` (`$0.2586`) | `310.41` | `442.17` |
| **A3** | `8/9` | `8/9` | `4` / `5` | `1` | `7` / `2` | `$3.6346` (`$0.4038`) | `574.24` | `485.29` |

- **`A3` in-loop non-writer critic (`gemini-4-neon-high`):** Executed on `7/9` prospective runs where the initial writer produced both `analysis.py` and `receipt.json` before timeout; returned `7/7` `ok=True`, `7/7` `REVISE`, `0` `ACCEPT`, invoking `7` revisions, of which **`5/7` exited `ok=True`** (`P3-09`: `3/3`; `P3-02`: `2/3`; `P3-08`: `0/1`) and **`2/7` timed out at `480 s` (`ok=False`)** (`P3-02/A3/202603` and `P3-08/A3/202603`, though both revised workspace scripts passed independent verification; on `P3-08/A3/202602` the writer timed out before critic invocation, and `P3-08/A3/202601` timed out in both writer and verification).

### 2.2 Aggregated by Paper × Arm (`n = 3` per cell; `L1` / `L2` / `L3` PASS counts)

| Paper | A0 | A1 | A2 | A3 | Paper Total (`L1` / `L2` / `L3`) | `900 s` Exec Timeouts | Metered USD (Mean) | Median Wall (s) | Max RAM (MB) |
|---|---|---|---|---|---|---|---|---|---|
| **P3-09** | `3/3/0` | `3/3/0` | `3/3/0` | `3/3/0` | `12` / `12` / `0` (`12` FAIL) | `0` | `$3.9909` (`$0.3326`) | `125.55` | `407.55` |
| **P3-08** | `3/3/2` | `1/1/1` | `1/1/1` | `2/2/2` | `7` / `7` / `6` (`6` FAIL) | `5` | `$1.2866` (`$0.1072`) | `900.00` | `607.42` |
| **P3-02** | `3/3/3` | `3/3/3` | `3/3/3` | `3/3/2` | `12` / `12` / `11` (`1` FAIL) | `0` | `$4.8726` (`$0.4061`) | `207.46` | `485.29` |

All `31/36` runs that completed execution within `900 s` passed both `L1` and `L2` (deterministic rerun diff `0.0`, synthetic ground-truth recovery passed) with `0` isolation violations.

---

## 3. Principal Methodological & Protocol Findings (Stages 1–3)

1. **`Gate 2` cross-trial process-kill defect discovered and repaired:** Under initial `max_workers=3` execution with writer prompts passed via CLI `argv`, two `P3-08` runs (`P3-08/A1/202601` and `P3-08/A2/202603`) executed process-kill patterns matching `"analysis.py"` in sibling CLI command lines, terminating both themselves and concurrent sibling writer processes. Missing process-group reaping (`start_new_session=True` + `os.killpg`) also left a timed-out grandchild writing a post-timeout `receipt.json` on `P3-08/A3/202601` (pre-fix `P3-08/A0` and `A3` runs were retained with `stage3_prospective_runs` already recording `receipt=null, L1=L2=L3=FAIL` for `A3/202601`, and that stray disk file was quarantined outside the active run tree). The `6` contaminated `P3-08` (`A1`/`A2`) runs were archived separately, prompts were moved to `stdin`, `killpg` reaping was smoke-verified (`0` survivors), and sequential (`max_workers=1`) re-execution of `P3-08/A1` and `A2` recovered clean `1/3` passes (`P3-08/A1/202602` in `40.49 s`; `P3-08/A2/202603` in `72.13 s`) with `0` `writer_failed_other`, `0` post-`trial_meta.json` writes in the rerun, and `0` stray processes.
2. **CPU-ceiling exceedances (`P3-08`):** Even under clean sequential isolation, `5/9` `jnwb` runs (`2/3` `A1`, `2/3` `A2`, `1/3` `A3`) vs `0/3` `A0` runs genuinely exceeded the preregistered `900 s` (`15 min`) CPU ceiling under `OMP_NUM_THREADS=1` (while completed `A0` scripts ran in `159.29–311.38 s` and completed `A1`–`A3` scripts ran in `40.49–263.33 s`). All `5` timeouts are preserved verbatim as `FAIL` without relaxing budgets.
3. **In-loop critic catching an algebraically locked tautology (`P3-02/A3/202601`):** Round 1 reported `L3=PASS`, but `A3` critic (`gemini-4-neon-high`, `REVISE` in `83.11 s`) flagged `5` material defects: (i) a rank-based `argsort(argsort(-A, axis=1))` shuffle control that mathematically locked the false-positive rate at `0.049` without running BH-FDR across units, (ii) a vacuous toy-vector determinism check in `L2` paired with an unverified full-run determinism claim in `receipt.json`, (iii) logical `any()` weakening of multi-contrast acceptance, (iv) a silent `Exception` fallback away from `jnwb.fdr_correct`, and (v) confounded zero-contrast/no-go control filters (`ch != 0` false alarms and nonzero-contrast miss trials). After revision fixed these defects, pure zero-contrast no-go control FDR rose to `0.070679 > 0.05` and the run honestly flipped to `L3=FAIL`.
4. **Deterministic pass does not establish scientific validity (`P3-08/A1/202602`):** `P3-08/A1/202602` passed `L1=L2=L3=PASS` deterministically (`prep AUC=0.988`, `move AUC=0.997`, `RSA target rho=0.837`), yet logged `hand=0.004` vs `endpoint/hand rho=0.837–0.864` in `P3-08/A3/202603` and `P3-08/A2/202603`, motivating full blinded dual-rater code-and-receipt adjudication before cross-arm inference. In `P3-08/A0/202602`, deterministic checks passed in `188.2 s` with honest `L3=FAIL` because the `[-800, -500] ms` pre-go-cue baseline (`AUC=0.761`) followed target onset (vs pre-target `AUC=0.508`).
5. **Consistent negative replication (`P3-09`):** All `12/12` runs passed `L1` and `L2` and returned honest `L3=FAIL` (`0/19` units passing BH-FDR `q < 0.05` for theta PPC across subjects and arms).

---

## 4. Exact Option 1 Resumption Protocol (When Cursor / Disjoint Providers Ready)

1. Verify live authentication and run 1-token probes for **two disjoint non-Anthropic, non-Google model families** (e.g., DeepSeek + Grok/Qwen/GPT) preserving strict four-family separation from the `Claude` writer and `Gemini` `A3` critic.
2. Append **Amendment `v1.3`** to [EXPERIMENTAL_SPECIFICATION.md](EXPERIMENTAL_SPECIFICATION.md) pinning the exact `R1`/`R2` model identifiers before any `Gate 4` retry.
3. Run the `24`-packet **`Gate 4`** calibration (`TPR >= 85%`, `FPR <= 15%`, `0` transport errors under consensus `min(R1, R2)`).
4. Execute the **`72`-call blinded dual-rater adjudication** (`R1`, `R2`) across all `36` archived Stage 3 runs from [stage3_prospective_runs](phase0_deterministic_summary.json), computing per-arm adjudication rates and Krippendorff/Cohen agreement without touching the existing `analysis.py` / `receipt.json` artifacts.
5. Complete **`Gate 6`** (independent non-writer audit `ACCEPT` + owner authorization) before unholding `Phase 1` (`P3-03`–`P3-07`, `P3-10`).
