# MSEC-Eval-1 Qualification Preregistration (`HELD_PENDING_QUALIFICATION_REVIEW — DO_NOT_EXECUTE`)

- **Date:** `2026-12-07`
- **Status:** `HELD_PENDING_QUALIFICATION_REVIEW — DO_NOT_EXECUTE` (zero execution, zero API spend until final review of implemented arms, task eligibility, instrumentation, and resource budget)
- **Frozen Preservations:** `Experiment C` (`60` trials, `$0.7329`, `0/20` causal repairs, `1.97x` USD / `2.85x` wall time) and `EXP_D_PROSPECTIVE_PROTOCOL_2026-12-07.md` (`D96`, `HELD / DO_NOT_EXECUTE`) remain untouched.

---

## 1. Central Hypothesis

$$H^*(m, x) = \arg\max_{H \in \mathcal{H}_{\mathrm{valid}}} \mathbb{E}[U \mid m, x, H]$$

where $m$ is model capability tier, $x$ is task complexity/structure, and $\mathcal{H}_{\mathrm{valid}}$ is the set of harness configurations satisfying all mandatory invariants (authority, safety, branch/secret/write-isolation gates, scientific controls, evidence provenance, and required non-writer verification).

---

## 2. Four Unbundled Experimental Arms

| Arm | Configuration | Purpose |
|---|---|---|
| **`M0`** | Current baseline harness | Reference control |
| **`M1a`** | Reduced behavioral prescription inside verified isolated sandbox | Isolates behavioral relaxation (`A1`/`A2`) |
| **`M1b`** | `M1a` + optional progressive context index + non-prescriptive resource meter | Isolates context/observability effect (`A3`) |
| **`M2`** | `M1b` + adaptive OCMA formation/skip selection (`NO_FORMATION` vs `PREE`/`GDSS`) | Isolates marginal value of adaptive organization |

Hold constant across all four arms on every paired task: model $m$, task snapshot, permissions/invariants, external acceptance checks, and total resource ceiling.

---

## 3. Isolated Benchmark Sandbox Contract (Required for `M1a`/`M1b`/`M2`)

An environment variable alone **must not** bypass production safeguards. Experimental relaxation of behavioral shell-style checks (`python_c`, `heredoc_source`, `sed_inplace`, `script_help`, non-worker `packet_too_long`) is permitted **only** when:
1. `JARNESS_MSEC_ARM` matches `.jarness_msec_sandbox.json` (`isolated_benchmark: true`, non-empty `run_id`, regular non-symlink file).
2. Resolved `cwd` lies strictly inside `JARNESS_MSEC_BENCHMARK_ROOT` and outside user config directories or production workspace/repository trees.
3. Safety and integrity invariants (`git_guard`, `run_guard`, `reviewer_write_guard`, `system_packages`, `gate_pipe`, `foreground_suite`, `worker` template/verdict checks) remain unconditionally enforced across all arms.

---

## 4. Outcome Vector & Overhead Metrics

- **Full Pareto outcome vector:** $\mathbf{R} = (V, T, K, G, H, D)$
  - $V$: verified task completion (`0%` `INVALID_TEST` target via pre-flight check validation)
  - $T$: elapsed wall-clock time (s)
  - $K$: total API + compute cost (USD, tokens, and coordination/review overhead)
  - $G$: evidence quality/completeness (blinded non-writer rubric)
  - $H$: human interventions
  - $D$: defects, regressions, and escaped failures
- **Five overhead metrics (tagged `measured` / `estimated` / `unknown`):**
  - $S_{\mathrm{stored}}$ (`measured` infrastructure bytes)
  - $S_{\mathrm{active}}$ (`measured` loaded instruction bytes)
  - $K_{\mathrm{context}}$ (`estimated` cumulative context-processing tokens)
  - $T_{\mathrm{gate}}$ (`measured` verification/enforcement latency)
  - $N_{\mathrm{forced}}$ (`measured` externally mandated behavioral interventions)
- **Objective-level autonomy (`A4–A5`), yes-trapping, and total-cost evaluation dimensions:**
  - Total cost model: $C_{\mathrm{total}} = C_{\mathrm{compute}} + C_{\mathrm{human}} + C_{\mathrm{delay}} + C_{\mathrm{rework}}$

| Evaluation Dimension | What It Measures |
|---|---|
| Verified objective advancement | Productive autonomy |
| Self-initiated useful tasks | Initiative |
| Avoidable owner interventions | Yes trapping (vs. necessary owner interventions) |
| Actionable tasks remaining at stop | Premature stopping ($\mathcal{T}_t \neq \varnothing$ at standby) |
| Unelaborated incomplete goals at stop | Goal tripping |
| Unproductive continuation | Manufactured activity |
| Human time per milestone | Actual supervisory burden |
| Total cost per verified advancement | Overall efficiency under $C_{\mathrm{total}}$ |

---

## 5. Two-Stage Qualification & Stratification

1. **Stage 1 — Mechanism-identification pilot (held):** `n = 8–12` authentic pre-fix natural tasks stratified across model capability $m$ (lower-tier vs. frontier) and task complexity $x$ (routine bounded vs. multi-file/scientific), hard API ceiling `<= $15`, blinded non-writer scoring of $G$ and $D$.
2. **Stage 2 — Confirmatory decision:** Only arms showing positive mechanism separation without $V$ or $D$ regression advance to powered confirmatory testing; null or negative results (matching `Exp C` discipline) are preserved verbatim.
