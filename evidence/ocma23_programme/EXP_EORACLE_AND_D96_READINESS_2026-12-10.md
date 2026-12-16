# Held Experimental Protocols & Natural-Queue Readiness (`ONT-SEP-1`, `Exp E-Oracle`, `D96`)

**STATUS: `HELD / DO_NOT_EXECUTE_PENDING_OWNER_GO`**  
**Date:** `2026-12-10`  
**Boundaries:** Zero ontology schema expansion (`tools/ontology_graph.py` untouched), zero new Jarness requirements, zero manufactured tasks or consumer-session redirections, and strict `Omission` empirical firewall preserved.

---

## 1. `ONT-SEP-1`: Separating Representational, Integration, and Economic Insufficiency

Refines `MSEC-Eval-1` into the smallest prospective experiment isolating why `JaxFNE@0b5a5556` (`PROSPECTIVE_ONTOLOGY_UTILITY_EMPIRICAL_AUDIT_2026-12-09.md`) caught `0` Cycle 3 defects with `48/86` (`55.8%`) `core_checks` FPs at `5.28 s` vs. `0.07 s` for `--strict`.

### 1.1 Nested Four-Level Comparison (`Zero Schema Expansion`)

| Level | Configuration | What Changes |
|---|---|---|
| **`O0` (Strong Baseline)** | Existing `scripts/check_manuscript_claims.py --strict` (`0.07 s`) + standard `pytest` gate | Baseline syntactic ID/orphan check + unit tests (zero ontology authoring). |
| **`O1` (Unrepaired Projection)** | `O0` + current `tools/ontology_graph.py` via unpatched `--check-ontology-graph` (`0` `DependsOn`, `5.28 s`) | Adds current executable projection as observed at `JaxFNE@0b5a5556`. |
| **`O2` (Repaired Integration)** | `O0` + *identical* `tools/ontology_graph.py` schema with dev-calibrated integration fixes (manifest `watched_paths`, `CL-*`/`AT-*` `HEAD` check, manifest `DependsOn`, single cached `git diff`) | Fixes **integration insufficiency only**; schema `G=(V,E)` stays frozen. |
| **`O3` (Representational Oracle)** | Blinded post-hoc classification of every true held-out escaped defect as expressible in existing `tools/ontology_graph.py` (`Rep=1`) vs. unexpressible (`Rep=0`) | Measures **representational ceiling** without schema drift. |

### 1.2 Independent Held-Out Evaluation & Estimands

- **Temporal & cross-repo holdout:** Calibrate `O2` wiring strictly on release cycle $t$ (e.g., `JaxFNE` up to `50874ddf`), freeze the projector SHA, and evaluate prospectively on unseen commits/PRs in release cycle $t+1$ (plus optional unseen `JNWB` `0.2.21` / `Jomission` commits). Zero manufactured commits.
- **Exact insufficiency decomposition:**
  1. **Representational insufficiency:** $I_{\mathrm{rep}} = P(\mathrm{Rep}=0 \mid \text{true defect})$.
  2. **Integration insufficiency:** $I_{\mathrm{int}} = \mathrm{TPR}(O2 \mid \mathrm{Rep}=1) - \mathrm{TPR}(O1 \mid \mathrm{Rep}=1)$ and FP reduction $\mathrm{FPR}(O1) - \mathrm{FPR}(O2)$.
  3. **Economic insufficiency:** $I_{\mathrm{econ}} = \mathbb{I}[\Delta U_{\mathrm{ont}}(O2 \text{ vs } O0) \le 0]$, where $\Delta U_{\mathrm{ont}} = \mathbb{E}[V(a(O2)) - V(a(O0))] - \lambda(C_{\mathrm{author}} + C_{\mathrm{run}} + C_{\mathrm{triage}})$ counts authoring LOC/time, runtime, and false-positive triage.

---

## 2. `Exp E-Oracle`: Oracle-Grounded Escalation & Direct $r_{\mathrm{blind}}$ Measurement

Reuses `formations/ocma-evidence-escalation/EVAL_PROTOCOL.md` and `cases/ocma3_escalation/harness_v2.py` while replacing ungrounded falsifier generation (`Exp C`: `0/20` causal repairs) with **existing deterministic consumer domain oracles**:
- **`JaxFNE`:** `scripts/replications/run_foundational_suite.py`, `scripts/score_field_invariant_checks.py --check`, `scripts/check_record_integrity.py --check`.
- **`JNWB`:** `artifacts/process/frozen_validated.json` killing tests, `scripts/mutation_harness.py`, `scripts/release_gate.py`.
- **`Jomission`:** `scripts/verify_lansa_v2_1.py`, `scripts/verify_fixation_v1.py`, `scripts/verify_omission_math_spec.py`.

### 2.1 Four-Arm Design (Testing `CL-1` Without Assuming $r_{\mathrm{blind}} = r_{\mathrm{cond}}$)

1. **`A2`:** Single-pass hydrogen worker + local baseline `pytest`.
2. **`A2_verify`:** `A2` + deterministic post-Pass-1 oracle check + `<= 1` single-worker repair on failure.
3. **`A2_blind_repair`:** Blind 1-round repair without oracle diagnostic localization (directly measures $r_{\mathrm{blind}}$ and $h_{\mathrm{blind}}$ instead of assuming $r_{\mathrm{blind}} = r_{\mathrm{cond}}$).
4. **`E_oracle`:** `A2` + deterministic oracle diagnostic -> targeted `Critique -> repair -> verify` (`<= 1` round).

- **Natural-task intake & falsifiers:** Strictly natural historical/prospective defect commits with deterministic domain oracles from `JaxFNE`, `JNWB`, and `Jomission` (`Omission` excluded; zero synthetic bug manufacturing). Falsify `CL-1` rescue utility if $\mathrm{TPR}_{\mathrm{causal}} \le 0.10$, $r_{\mathrm{cond}} - r_{\mathrm{blind}} \le 0$, or $\mathrm{VOI}_{\text{vs.\ optimal blind}} \le 0$ on task-clustered bootstrap CIs.

---

## 3. `D96` Natural-Queue Readiness Snapshot (`2026-12-10`, Read-Only)

Reuses `evidence/ocma1_cross_project/EXP_D_PROSPECTIVE_PROTOCOL_2026-12-07.md` (`D96`: `96` paired tasks across `{A, B, C}`, `~$25–$100` API USD envelope, `DO_NOT_EXECUTE`):

| Repository (`origin/dev` SHA) | Current Natural Queue Status (`[obs]`, Read-Only) | Holds & Intake Boundaries |
|---|---|---|
| **`HNXJ/jaxfne` (`50874ddf`)** | Pre-0.5.14 campaign complete; post-campaign bounded non-owner-blocked items (`task-c1-claims`, `task-c2-refreeze`, `task-f8-alignment`, `task-s15-negatives`, `task-r49-visual`, `task-dashboard-sync`) + deterministic oracles. | `O-ARXIV`, `O-V0514`, `O-FIG05`, `P3` signatures remain owner/Mac-gated. |
| **`HNXJ/jnwb` (`f598185d`)** | **Demand-driven maintenance at `v0.2.20`** (`11,931 passed`, `0` open `0.2.20` todos). `0.2.21` (`21-01..21-07`) awaits owner cycle opening. | **Do NOT initiate `0.2.21` or manufacture tasks.** |
| **`HNXJ/jomission` (`2a039a27`)** | Non-owner-blocked items (`OPEN-68`, `OPEN-69`, `OPEN-72` item 20, `OPEN-61`) + `SCI-LANSA-GEOM-R2` when sealed. | `OPEN-81..86`, `seed 2026`, `Auth C`, `EPH-2` strictly held. |
| **`Omission` (`PRIVATE`)** | Strictly excluded from prospective intake. | Primary empirical firewall intact. |

**Remaining pre-execution qualifications (`EXP_D_PROSPECTIVE_PROTOCOL_2026-12-07.md` §5, §7):** small-$K$ (`3`-repo) cluster-inference qualification, dense null-space $z_{\mathrm{crit}}$ calibration, total-cost weights ($\alpha_{\mathrm{wall}}, \beta_{\mathrm{int}}, \gamma_{\mathrm{def}}$), and natural multi-cycle queue accumulation without task splitting.
