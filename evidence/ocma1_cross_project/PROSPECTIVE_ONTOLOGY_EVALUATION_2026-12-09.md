# Prospective Evaluation of `tools/ontology_graph.py` (`2026-12-09`)

## 1. Objective & Scope

Transition the executable claim-graph validator (`tools/ontology_graph.py`) from retrospective case reconstruction (`XFER-10`, `LANSA`, `JNWB`) to prospective application during natural scientific work (`Jomission@01052a85 -> c8df6906` Fixation Stage 1 and LANSA v2 final), recording observed wall-clock costs, false positives, missed deficiencies, and the 4 empirically motivated extensions.

## 2. Pre-Extension Baseline & Observed Deficiencies (`e8a40f5`)

Measured on `e8a40f5` in `python3`:
- `xfer10_ontology_graph.json`: `9.201 ms` (`Q_expm1=VERIFIED`, `P_HH=VERIFIED`).
- `lansa_identifiability_ontology_graph.json`: `0.841 ms` (`Q_lfp_matched_rank=VERIFIED`, `Q_lfp_subgrid_unique=INVALIDATED_BY_CONTRADICTION`, `Q_csd_snr_correlated=VERIFIED`, `P_lansa_v2_identifiability_taxonomy=VERIFIED`).
- `jnwb_numerical_ontology_graph.json`: `2.467 ms` (`Q_adex2comp_nwb_lossless=VERIFIED`, `P_dev_nwb_interop=VERIFIED`, `P_pypi_0_2_20_release_compat=SCOPE_MISMATCH`).

Prospective application to `Jomission@01052a85 -> c8df6906` exposed 1 false positive and 4 missed deficiency classes:
1. **False positive (`STALE_VERSION` on `lansa_identifiability_ontology_graph.json` when evaluated at `c8df6906`):** Without `version_changes` recording that `c8df6906` left `results/anatomy/lansa_noise_and_identifiability.json` (`731f074ff28965c6a9ed467eabe358a19aea05f3`) untouched, bumping target evaluation to `c8df6906` flags unchanged LANSA claims as `STALE_VERSION`.
2. **Missed deficiency 1 — Evidence authenticity (`sha256`):** `validate_graph` checked only file existence and line range (`repo:<path>:<line>`), not byte-level digest integrity (`sha256`), so silent content edits on cited lines went undetected.
3. **Missed deficiency 2 — Dimensional/unit compatibility (`required_units` / `measured_units`):** `Qualifies` checked scalar tolerances (`measured_tolerance <= required_tolerance`) without verifying unit strings (`s` vs `ms`, `mV` vs `V`, `count`).
4. **Missed deficiency 3 — Indirect cross-repo dependencies (`indirect_dependencies`):** `Jomission` Fixation Stage 1 depends on `JaxFNE 0.5.13@8e601272` (`jaxfne/jit_lif.py`, `jaxfne/emitters_hh.py`), which `Jomission`-scoped `version_changes` alone could not track.
5. **Missed deficiency 4 — Negative-baseline preservation in `DependsOn` (`expected_status`):** `DependsOn` assumed every upstream proposition must be `VERIFIED`, preventing `P_stage1b_dev_qualification` from declaring structural dependence on preserved negative/null controls (`N_stage1a_undamped_diagnostic`, `N_S2_S6_S7_null_controls` remaining `INVALIDATED_BY_CONTRADICTION`).

## 3. Empirically Motivated Extensions & Post-Extension Qualification

Implemented 4 optional, 100%-backward-compatible schema extensions in `tools/ontology_graph.py` with red-first unit tests in `tools/test_ontology_graph.py` (`72 passed in 0.92s` across `tools/`) and applied prospectively in `evidence/ocma1_cross_project/fixation_stage1_prospective_ontology_graph.json`:

| Graph | Pre-Extension (ms) | Post-Extension (ms) | Status Outcome |
|---|---:|---:|---|
| `xfer10_ontology_graph.json` | 9.201 | 9.931 | `VERIFIED` (2/2) |
| `lansa_identifiability_ontology_graph.json` | 0.841 | 0.889 | 3 `VERIFIED`, 1 `INVALIDATED_BY_CONTRADICTION` |
| `jnwb_numerical_ontology_graph.json` | 2.467 | 2.518 | 2 `VERIFIED`, 1 `SCOPE_MISMATCH` |
| `fixation_stage1_prospective_ontology_graph.json` | — | 0.707 | `Q_jit_lif_equivalence=VERIFIED`, `P_stage1b_dev_qualification=VERIFIED`, `N_stage1a_undamped_diagnostic=INVALIDATED_BY_CONTRADICTION`, `N_S2_S6_S7_null_controls=INVALIDATED_BY_CONTRADICTION` |

## 4. Negative Results, Costs & Remaining Limitations

- **Structural vs. scientific truth:** Even with `sha256`, `required_units`, `indirect_dependencies`, and `DependsOn.expected_status`, `evaluate_report` still enforces `semantic_truth_certified = False`; physical validity of Stage 1b (`k_v=1.2, eta=4.50`, `S4 acq=0.50, sust=0.40, RMST=4.311 s`) rests on `Jomission` tests and independent `L2` audit (`CONSUMER_SCIENTIFIC_AUDIT_2026-12-07.md` §14), not graph execution alone.
- **No automated cross-repo hook:** `current_external_versions` and `external_version_changes` are still supplied in the graph JSON rather than queried automatically from consumer remotes.
- **Demand-driven scope:** Claim-graph construction remains optional (`method/ontology_core.md`); routine consumer work is not required to emit a graph.
