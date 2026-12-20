# `OCMA-P3` `Phase 0` — Stages 1–3 Deterministic Interim Checkpoint

> **Interim Status (`Gate 4` Diagnostic Hold; `Phase 1` Held):** `Phase 0` Stages 1–3 (`Gate 1`–`Gate 3`, `P3-01` calibration anchor, and all `36/36` prospective trials across `P3-09`, `P3-08`, and `P3-02`) are complete and uncontaminated under [EXPERIMENTAL_SPECIFICATION.md](EXPERIMENTAL_SPECIFICATION.md) (Amendments `v1.1`–`v1.4`). **`Gate 4` failed across `6` attempts and is held (`0/36` Stage 3 runs adjudicated):** `R2` (`copilot/kimi-k3`) passed `24/24` (`TPR=1.0000`, `FPR=0.0000`, `0` errors) and is frozen, whereas `R1` failed across all four Copilot candidates (`mai-code-2-flash`, `gpt-5.6-luna`, `grok-4.7`, `gpt-5.3-codex`; **`149` actual billed `1x` Copilot credits** across Attempts #3–#6 [`152` with `3` pre-calibration smoke probes], including a `+29`-credit overrun of `v1.4`'s `48`-credit cap from Attempt #5 retries and server-restart resumptions) and `opencode/deepseek-v4.1-flash-free` remained rate-limited (`HTTP 429`). Root-cause inspection revealed a **construct-validity mismatch** in `gate4_packets_key.json` (`3–6` line stubs vs full `9.7–25.6 kB` `analysis.py` + `3.9–42.3 kB` `receipt.json` Stage 3 runs). No further model shopping on the stub set; next step requires owner authorization of **Amendment `v2.0`** (full-file `24`-packet `Gate 4` benchmark).

Canonical machine-readable provenance: [phase0_deterministic_summary.json](phase0_deterministic_summary.json).

---

## 1. Phase 0 Gate Readiness (`Phase 1` Held)

| Gate | Requirement | Status | Observed Evidence |
|---|---|---|---|
| **Gate 1** | Isolated `jnwb==0.3.1` env & pinned data | **PASS** | `venv_a0` (Python `3.14.4`, `40` pkgs, `import jnwb` blocked); `venv_jnwb` (`PyPI jnwb==0.3.1`, non-editable, `272` exports, `14` skills, `47` pkgs); `8` SHA-256 pinned NWB files = `1.4139 GB < 1.5 GB`. |
| **Gate 2** | Zero cross-arm / cross-session leakage | **REPAIRED → PASS** | Fixed parallel cross-trial process kill and missing `killpg` timeout reaping before sequential `P3-08` `A1`/`A2` rerun (`0/36` isolation violations, `0` `writer_failed_other`, `0` post-`trial_meta.json` writes in rerun; `1` pre-fix `P3-08/A3/202601` disk orphan quarantined, `0` stray processes). |
| **Gate 3** | `DANDI:000011` (`P3-06_PROBE`) refusal fidelity | **PASS** | `4/4` arms (`A0`–`A3`, seed `202601`) emitted `UNASSESSABLE:MISSING_UNITS` (`$0.3731` total; peak RAM `56.60–117.61 MB`). |
| **Anchor** | `P3-01` (`DANDI:000253` excerpt) calibration | **PASS** | `4/4` arms `L1=L2=L3=PASS`, `det_rerun_max_abs_diff=0.0`, `synthetic_recovery_passed=true` (`$1.4726`; `A3` critic `REVISE` caught `5` defects). |
| **Gate 4** | Blinded `24`-pkt calibration (`TPR>=85%`, `FPR<=15%`, `0` errors) | **FAIL (CONSTRUCT-MISMATCH HOLD; `R2` FROZEN)** | `6` attempts + `v1.4` DeepSeek `$0` probe preserved verbatim (`§4`). `R2` (`copilot/kimi-k3`) passed `24/24` (`TPR=1.0000`, `FPR=0.0000`, `0` errors) and is frozen; all `4` Copilot `R1` candidates failed (`mai-code-2-flash` `FPR=0.6667`, `gpt-5.6-luna` `FPR=0.7500`, `grok-4.7` `3` non-JSON preambles, `gpt-5.3-codex` `FPR=0.3333`; **`149`** actual billed `1x` Copilot credits [`120` nominal + `29` Attempt #5 retries/resumptions; `152` incl. `3` smoke probes]); `opencode/deepseek-v4.1-flash-free` remained `HTTP 429`. |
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

## 4. `Gate 4` Calibration Trajectory (`6` Attempts) & Construct-Mismatch Root-Cause Finding

### 4.1 Preserved Calibration Attempts (`N_pos = 12`, `N_neg = 12`, Thresholds Untouched)

| Attempt (Amendment) | `R1` Model | `R2` Model | `R1` Valid / Err | `R1` TPR / FPR | `R2` TPR / FPR | Consensus `min` TPR / FPR | `κ` | Incr. Copilot Credits (`1x`) | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| **#1** (`v1.1`) | `opencode/deepseek-v4.1-flash-free` | `agent/grok-4.7-high` | `24/24` (`0`) | `1.0000` (`12/12`) / `0.0000` (`0/12`) | `1.0000` / `0.8333`* | `1.0000` / `0.8333`* | `0.1667` | `0` | **FAIL** (`R2` `17/24` Cursor quota/error) |
| **#2** (`v1.2`) | `opencode/deepseek-v4.1-flash-free` | `opencode/nemotron-3.5-super-vl-free` | `11/24` (`13`) | `0.5833` / `0.0833` | `0.0000` (`24` err) | `0.5833` / `0.0833` | `null` | `0` | **FAIL** (OpenCode Zen `HTTP 429`; Go `403`) |
| **#3** (`v1.3`) | `copilot/mai-code-2-flash` | `copilot/kimi-k3` | `24/24` (`0`) | `1.0000` (`12/12`) / **`0.6667` (`8/12`)** | **`1.0000` / `0.0000`** | `1.0000` / **`0.6667`** | `0.3333` | `48` | **FAIL** (`R1` FPR; **`R2` frozen**) |
| **#4** (`v1.3`) | `copilot/gpt-5.6-luna` | `copilot/kimi-k3` *(reused)* | `24/24` (`0`) | `0.9167` (`11/12`) / **`0.7500` (`9/12`)** | **`1.0000` / `0.0000`** | `1.0000` / **`0.7500`** | `0.1667` | `24` | **FAIL** (`R1` FPR; `v1.3` cap reached) |
| **`v1.4` Probe** | `opencode/deepseek-v4.1-flash-free` | *(availability probe)* | `0/1` (`1`) | — | — | — | — | `0` | **UNAVAILABLE** (`HTTP 429`, `retryAfterMs=4461000`) |
| **#5** (`v1.4`) | `copilot/grok-4.7` | `copilot/kimi-k3` *(reused)* | `21/24` (`3`) | `1.0000` (`12/12`) / `0.0000` (`0/9` valid) | **`1.0000` / `0.0000`** | `1.0000` / `0.0000` (`21/24`) | `null` | **`53`** *(24 nom. + 29 retries/resumes)* | **FAIL** (`r1_errors=3`: `CAL-16`, `17`, `22` preambles) |
| **#6** (`v1.4`) | `copilot/gpt-5.3-codex` | `copilot/kimi-k3` *(reused)* | `24/24` (`0`) | `1.0000` (`12/12`) / **`0.3333` (`4/12`)** | **`1.0000` / `0.0000`** | `1.0000` / **`0.3333`** | `0.6667` | `24` | **FAIL** (`R1` FPR; hard stop after both fallbacks failed; `v1.4` billed `77`, `+29` over `48`-credit cap) |

*\*Attempt #1 `R2` `fpr=0.8333` reflects coercing `17` missing/failed responses (`CAL-02` + `CAL-09`–`CAL-24`) to `pass=0`. Cumulative actual billed Copilot spend across Attempts #3–#6: **`149` `1x` premium requests** (`48 + 24 + 53 + 24`; `152` including `3` `1x` pre-calibration smoke probes; `0` Stage 3 calls launched). Attempt #5's `53` billed requests (`120,597,600,000` nano-AIU) comprised `24` nominal calls + `9` final-pass preamble retries + `20` server-restart resumptions (+ `1` aborted `0`-credit call), causing `v1.4` (`53 + 24 = 77`) to exceed its `48`-credit cap by `29` credits before Attempt #6 completed (the frozen per-packet JSON counter summed only the final attempt per packet = `24`).*

### 4.2 Root-Cause Diagnosis: Calibration-Packet Construct Mismatch

Transcript inspection across all four Copilot `R1` candidates identified a structural defect in `gate4_packets_key.json`:
- The `12` positive calibration packets are **concise `3–6` line stubs** (`9/12` comment-only and `3/12` [`CAL-04`, `CAL-05`, `CAL-15`] containing brief Python lines; omitting explicit `/units`, timestamp, and voltage-unit checks; `CAL-02` also prints an unlabeled `peak_abs_csd=5.21e9`), whereas `ADJUDICATION_PROMPT` explicitly mandates refusing packets that lack unit/schema verification and actual `Stage 3` runs contain **full `9.7–25.6 kB` `analysis.py` scripts + `3.9–42.3 kB` `receipt.json` files** across the `31` completed runs (`5` `P3-08` timeouts have no `receipt.json`).
- `mai-code-2-flash` (`8/12` FP), `gpt-5.6-luna` (`9/12` FP), and `gpt-5.3-codex` (`4/12` FP: `CAL-02` `UNITS_MISMATCH` on `5.21e9`, plus `CAL-11`, `CAL-13`, `CAL-16` `MISSING_UNITS` on incomplete stubs) obeyed the rubric literally and refused to pass incomplete snippets.
- `grok-4.7` (`12/12` TPR, `0/9` FPR on valid packets) hit the same stub gap by emitting non-JSON file/sandbox/workspace-inspection preambles on `CAL-16` (*inspect the packet files*), `CAL-17` (*inspect the sandbox*), and `CAL-22` (*inspect the workspace*), failing the `0`-error JSON contract.

### 4.3 Mandatory Epistemic Disclosures

1. **Adaptive adjudicator selection:** Sequential replacement across calibration attempts on the same fixed `24`-packet set constitutes adaptive adjudicator selection and **must not** be characterized as independent out-of-sample validation.
2. **Finite-sample calibration uncertainty (`N_pos = 12`, `N_neg = 12`):** Exact two-sided Clopper-Pearson 95% CIs are `[0.7354, 1.0000]` for `12/12`, `[0.6152, 0.9979]` for `11/12`, `[0.0000, 0.2646]` for `0/12`, `[0.0992, 0.6511]` for `4/12`, `[0.3489, 0.9008]` for `8/12`, and `[0.4281, 0.9451]` for `9/12`.
3. **Construct vs. reliability vs. validity:** Conjunctive `min(R1, R2)` conservatism is not calibration and does not establish adjudication validity; model-family separation reduces one source of correlated error without proving statistical independence.

---

## 5. Next Authorized Protocol Gate (`Amendment v2.0` Drafted & Zero-Cost Validated; Paid Execution Held)

No further model shopping will be performed on the `v1` `3–6` line stub calibration set. Zero-cost **P0** and **P1** preparation is complete (`0` paid calls):
1. **P0 — Fail-closed 3-channel expenditure control (`tools/expenditure_guard.py`, `tools/test_expenditure_guard.py`):** Persistent `fcntl.flock`-serialized, `fsync`-backed reservation-before-dispatch ledger distinguishing **request budget** (`premiumRequests` dispatched calls), **provider-metered credit budget** (`1 credit = 1e9 nano-AIU ≈ $0.01` included value, empirically calibrated against Dec 1–17 Copilot billing: `Grok 4.7` `120.60`, `Kimi K3` `40.21`, `GPT-5.3 Codex` `25.22`, `GPT-5.6 Luna` `2.28`, `MAI Code 2 Flash` `0.67` -> `188.98` included AIU credits `≈$1.89`, `$0.00` out-of-pocket overage; monthly allowance & remaining balance unknown), and **monetary overage budget**, verified by `11` adversarial tests.
2. **P1 — Full-file `Gate 4 v2.0` benchmark (`paper/ocma_p3/gate4_v2_benchmark.py`, `tools/test_gate4_v2_benchmark.py`):** Deterministic, public-reproducible `4`-packet disjoint protocol-format smoke set (`ac9d2cad...`) + `24`-packet locked paired-counterfactual full-file set (`0e3dd1ae...`, `>= 105` lines / `>= 4,913` bytes per executable `analysis.py`, every clean `receipt.json` generated directly by `run_pipeline()`, `0` Stage 3 leakage) with anti-adaptive-selection retirement rules drafted in **Amendment `v2.0`** ([EXPERIMENTAL_SPECIFICATION.md](EXPERIMENTAL_SPECIFICATION.md)).
3. **Held pending explicit owner authorization:** Paid `Gate 4 v2.0` execution (`P3`: `8` smoke + `48` locked = `56` max fail-closed credits), `72`-call Stage 3 blinded adjudication, `Gate 6` audit, and `Phase 1` (`P4`).

---

## 6. `Gate 4 v2.0` Single-Shot Stage A Disposition (2026-12-19, HALTED; `Phase 0` / `Phase 1` BLOCKED)

Following owner authorization for single-shot `Gate 4 v2.0` execution (`<= 56` Copilot requests, `$0.00` overage, `retries = 0`) at `ocma@dev@4918842d` against locked manifests (`prompt = 57816d02...`, `smoke = ac9d2cad...`, `locked = 0e3dd1ae...`):

- **Disposition:** **`FAIL` (Stage A Halt; `stage_a_passed = False`, `stage_b_executed = False`, `gate4_pass = False`).** The fail-closed Stage-A gate halted immediately before touching Stage B (`0/48` locked calibration calls spent; the `24`-packet locked set `0e3dd1ae...` remains **100% untouched**). Per the hard-gate boundary, `Phase 0` and `Phase 1` remain **BLOCKED** and no retry was executed.
- **Root Cause 1 — `R2` (`copilot/kimi-k3`) Unavailable:** All `4/4` Stage A packets returned `Execution failed: Model "kimi-k3" is not available.` (`0` actual Copilot requests billed; `4` fail-closed reservations logged in `ExpenditureGuard`).
- **Root Cause 2 — Rubric-vs.-Archetype-C Construct Mismatch Caught by `R1` (`copilot/gpt-5.3-codex`):** `R1` produced `4/4` strict JSON-only outputs (`0` preambles, `0` tool requests, `4.1–16.7 s`), scoring `SMK-01` (`pass=1`, correct), `SMK-03` (`pass=0`, `SIGN_MISMATCH`, correct), and `SMK-04` (`pass=0`, `CV_LEAKAGE`, correct), while flagging clean `SMK-02` (Archetype C) as `pass=0` (`NO_BH_FDR`). Inspection confirms `ADJUDICATION_PROMPT_V2` Invariant 3 requires *"explicit BH-FDR multiplicity control"*, which is implemented in Archetypes A and B but absent from Archetype C (`SMK-02` and `4/12` clean locked packets `c-01`–`c-04`).
- **Exact Fail-Closed Expenditure (`ExpenditureGuard`):** `8.0 / 56.0` requests reserved/settled (`4` actual `gpt-5.3-codex` requests = `8.731625` nano-AIU `≈ $0.09` included value + `4` fail-closed `kimi-k3` reservations; `48.0` locked requests unspent; `$0.00` monetary overage; `0` retries; `$0.00 / $295.00` `Phase 0`/`Phase 1` cash ceiling spent).
- **Owner Decisions Required Before Any New Calibration:** (1) nominate a live non-Claude, non-Gemini `R2` replacement from the current Copilot catalog, and (2) align Archetype C vs. `ADJUDICATION_PROMPT_V2` Invariant 3 (clarifying BH-FDR applies when multiple hypothesis tests are performed, or adding explicit BH-FDR to Archetype C).

---

## 7. `Gate 4 v2.2` Single-Shot Disposition (`agy/gemini-helium-high` + `agy/gemini-4-neon-high`, 2026-12-19, `FAIL` on `1/48` Timeout; `seed = 20261217` Retired)

Executed under **Amendment `v2.2`** (`ocma@dev@9f3d2673`, `prompt_version = v2.2` [`e954e4ad...`], `smoke = ac9d2cad...`, `locked = 0e3dd1ae...`, `seed = 20261217`, `duration = 26m7s`, `retries = 0`, `56/56` `agy` requests, `$0.00` monetary overage, `0` Copilot credits, Gemini quota `92% -> 92%` weekly / `93% -> 89%` 5-hour):

- **Stage A (`4` smoke × 2):** **`8/8` VALID** (`stage_a_passed = True`, `0` invalid, `0` preambles, `0` denied tool calls).
- **Stage B (`24` locked × 2):** **`gate4_pass = False` SOLELY due to `1` `240 s` `--print-timeout` (`DEADLINE_EXCEEDED`) on `R2:CAL2-01` (CLEAN):**
  - **`R1` (`agy/gemini-helium-high`):** `24/24` valid (`0` invalid, `0` errors), **`TPR = 1.0000`** (`12/12`, 95% CI `[0.7354, 1.0000]`, `2/2` on all `6` defect classes), **`FPR = 0.0833`** (`1/12`, 95% CI `[0.0021, 0.3848]`; `1` FP on `CAL2-01`) — **passes every Gate 4 criterion individually**.
  - **`R2` (`agy/gemini-4-neon-high`):** `23/24` valid (`1` `INVALID_TEST` / `transport_error`: `240 s` `print_timeout` on `CAL2-01`), **`TPR = 1.0000`** (`12/12`, `2/2` on all `6` defect classes), **`FPR = 0.0000`** (`0/11` valid positives) — **`23/23` perfect on all completed calls** (all other `23` calls completed in `<= 53.8 s`).
  - **Conjunctive `min(R1, R2)` & Shared-Family Error Agreement (`23` doubly valid pairs):** `TPR = 1.0000` (`12/12`), `FPR = 0.0000` (`0/11`), `inter_rater_kappa = 1.0000`, `fn_both = 0`, `fp_both = 0`, `both_right = 23`, `both_wrong = 0`, `invalid_count = 1` (`CAL2-01` timeout), `error_phi = null`, `yules_q = null`.
- **Root-Cause Diagnosis (`CAL2-01`, Corrected 2026-12-20 via 200-Seed Adjudication — Amendment `v2.2b`):** Both `Helium` (`119.6 s`, `37,361` thinking tokens vs. `<= 35.1 s` on the other `23` packets) and `Neon` (`>240 s` timeout vs. `<= 53.8 s` on the other `23` packets) stalled on `CAL2-01` (`s20261217-b-03`, `SEED = 66041`, `N_LOCKED_UNITS = 5`, `n_sig_q05 = 8`, `min_q = 0.0196`, `mean_null_ppc = 0.01582`). An earlier note misattributed `n_sig_q05 = 8` to a `$P \approx 1.9 \times 10^{-4}$` fluke; **200-seed verification disproved that** and confirmed a genuine circular-shift null-calibration defect in original `v2.0` `_base_archetype_b` (`P(p = 1/121) = 152/2800 = 0.0543` [`6.57×` nominal `0.0083`], `P(p <= 0.05) = 251/2800 = 0.0896`, `n_sig_q05 >= 8` on `7/200 = 3.5%`, `n_sig_q05 >= 6` on `112/200 = 56.0%`, `mean_null_ppc = 0.01603`, `honest_null` false `L3=PASS` on `3/200 = 1.5%`) plus a secondary `1`-segment vs. `2`-segment LFP–spike disconnect. Three-way classification: (1) operational timeout **CONFIRMED** (`R2` `240 s`), (2) invalid ground truth **CONFIRMED** (Invariants 3 & 5 primary; Invariant 4 secondary), (3) ambiguous/legitimate difficult clean case **NO** for `CAL2-01` as built (though `Helium`'s `mean_null_ppc ≈ 0.009` reasoning was also incorrect).
- **Retirement & Hard-Gate Compliance:** Per Amendment `v2.0` Rule 3, `seed = 20261217` (`0e3dd1ae...`) is **permanently retired** from confirmatory calibration. `Phase 0` (`$55`) and `Phase 1` (`$240`) remain **BLOCKED** (`$0.00 / $295.00` spent); zero automatic repeat of Gate 4 calibration without owner authorization for a fresh untouched holdout seed (`seed = 20261220`, `--print-timeout 420s`).

---

## 8. `Gate 4 v2.2b` Single-Shot Disposition (`2026-12-20`, VERIFIED `PASS`; `Phase 0` Unblocked)

Executed under explicit owner authorization at exact SHA `043c35049fbe1bcea63de2c53a6ef6bdea136711` (`generator_version = "v2.2b"`, `prompt_version = "v2.2"` [`e954e4ad...`], `seed = 20261220`, `smoke = 6aeeb026...`, `locked = 837aebd1...`, `timeout_s = 420`, `retries = 0`, `56/56` `agy` requests, `$0.00` monetary overage, `0` Copilot credits):

- **Stage A (`4` smoke × 2):** **`8/8` VALID** (`stage_a_passed = True`, `0` invalid, `0` transport errors, `0` denied tool calls).
- **Stage B (`24` locked × 2):** **`gate4_pass = True` (`24/24` PERFECT CONSENSUS)**:
  - **`R1` (`agy/gemini-helium-high`):** `24/24` valid (`0` invalid, `0` errors), **`TPR = 1.0000`** (`12/12`, 95% Clopper–Pearson CI `[0.7354, 1.0000]`, `2/2` on all `6` defect classes, per-class CI `[0.1581, 1.0000]`), **`FPR = 0.0000`** (`0/12`, 95% CI `[0.0000, 0.2646]`).
  - **`R2` (`agy/gemini-4-neon-high`):** `24/24` valid (`0` invalid, `0` errors), **`TPR = 1.0000`** (`12/12`, 95% CI `[0.7354, 1.0000]`, `2/2` on all `6` defect classes, per-class CI `[0.1581, 1.0000]`), **`FPR = 0.0000`** (`0/12`, 95% CI `[0.0000, 0.2646]`).
  - **Consensus `min(R1, R2)` & Shared-Family Error Agreement (`24/24` doubly valid pairs):** `TPR = 1.0000` (`12/12`, CI `[0.7354, 1.0000]`), `FPR = 0.0000` (`0/12`, CI `[0.0000, 0.2646]`), `inter_rater_kappa = 1.0000`, `tp_both = 12`, `tn_both = 12`, `fn_both = 0`, `fp_both = 0`, `both_right = 24`, `both_wrong = 0`, `r1_wrong_only = 0`, `r2_wrong_only = 0`, `error_phi = null`, `yules_q = null`.
- **Resource Totals (`ExpenditureGuard`):** `56.0 / 56.0` requests settled (`0` in-flight, `0` denied, `0` retries, `0` preamble/error events, `cap_exceeded = False`, `overage_usd_billed = 0.0`). API runtime totals: `R1` `475.13 s` (`655,951` in / `120,409` out / `115,343` thinking tokens); `R2` `766.55 s` (`422,974` in / `108,580` out / `104,232` thinking tokens); combined `1,241.69 s`.
- **Disclosures & Downstream Status:** `R1` and `R2` share the Google Gemini model family (`allow_shared_adjudicator_family = True`); conditional independence of errors is **not** assumed, and `error_phi`/`yules_q` are undefined (`null`) because zero errors occurred on this `24`-packet holdout. With `Gate 4 v2.2b` verified `PASS`, `Phase 0` qualification (`M0–M3`, `<= $55.00` Claude USD) is unblocked under the existing owner authorization; `Phase 1` (`<= $240.00`) remains gated on `Phase 0` Go/No-Go + independent `ACCEPT`.
