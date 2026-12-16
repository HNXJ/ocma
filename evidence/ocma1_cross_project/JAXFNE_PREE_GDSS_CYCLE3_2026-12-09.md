# JaxFNE PREE+GDSS Cycle 3 Transfer Receipt (2026-12-09)

- **Source:** `HNXJ/jaxfne@dev` (`561d4ef5` implementation; `fb20adc2` stamped)
- **Preserved holds:** `G-0` manuscript & `artifacts/publication/*`, Paper #4, `v0.5.14`/`main`/PyPI, Phase C / Ca2+ / bAP, `Cut 2`, `jomission` simulations, `jnwb v0.2.20`, and `ocma` `paper/ocma1_integrated/` & `paper/ocma1/` untouched by this transfer (`0` diff vs `origin/dev@59fb5c77`). Zero public API/default changes (`209` exports; optional backward-compatible `include_chc_in_pv`, `schema`, and `anatomy_preset` provenance added in `jaxfne/anatomy_chen2023.py`).

## 1. Technical & Scientific Advancement (`561d4ef5`)

| Track | Scope & Verified Evidence |
| --- | --- |
| **C3-1 CUDA TF32, AD & Cancellation** | Added `jax.lax.Precision.HIGHEST` across `fields/{proxy,probes,solvers,head,kernel_lfp}.py`, `emitters_adex2comp.py`, `emitters_adex.py`, `emitters.py`, `emitters_homeostatic_ei.py`; forwarded optional `dt_ms` into `HDPRuleContext` across `hdp_rule.py`, `emitters_adex2comp.py`, `emitters_adex.py`, `emitters_lif.py`. Fixed double-where `|z|` & DC slice (`analysis/spectral.py`), `jax.nn.sigmoid` (`emitters_jansen_rit.py`), `bool(jnp.isfinite(loss))` (`optim/core.py`), Schur-complement + `math.log1p` (`analysis/granger.py`), 6-pt Gauss-Legendre short-segment quadrature (`fields/kernel_lfp.py`), cancellation-free `fleiss_kappa_binary` (`analysis/metrics.py`), `-jnp.expm1` PCL homeostasis (`emitters_lif.py`), and tracer-safe concrete 1-comp check (`emitters_adex2comp.py`). |
| **C3-2 Downstream Interop & Cleanup** | Fixed `neuron_metadata` + `neuron_metadata_summary` on `_simulate_{adex,adex2comp,hh,lif,lif_scan}` and `"V_m_unit": "mV"` on `_simulate_{hh,lif,lif_scan}` (`jaxfne/_model_simulate.py`); updated `jnwb_series_units()` (`jaxfne/jnwb_view.py`) to extract `AppliedCalibration.transform.units` and `Mapping` `transform.units`/`units`/`unit` before `view.field_level`; deduplicated `_construct_adex.py` / `_construct_adex2comp.py`. Live `JNWB@8a802dd4` bridge round-trip passed (`JNWB_CYCLE3_INTEROP_OK`, 7 series + `neuron_metadata`, `['area', 'cell_type', 'layer', 'neuron_id', 'spike_times']`). |
| **C3-3 Bounded Mechanistic Proofs** | `tests/test_cycle3_mechanistic.py`: proved `vogels2011` negative drift sign at `rho0` (`r_E* > rho0`) under $C_{IE}(u>0)<0$ (explicitly not claiming `4.13 Hz` magnitude); falsified pure `dt=0.2 ms` ZOH synaptic discretization (`< 3 deg` over `30–80 Hz`) as cause of `mazzoni2015` `S-GT1b` `~22 deg` lag (dendritic delay remains untested hypothesis); verified `Q < 1/sqrt(2)` in `8–25 Hz` (`Q=0.552..0.600`) shifting to stable `Q > 1.0` at `gain=2.2` in a reduced 5-state linearized laminar motif (not an S08 spiking derivation). |
| **C3-4 Zero-Registry OCMA Ontology Projector** | Extended `scripts/check_manuscript_claims.py` (`--emit-ontology-graph`, `--check-ontology-graph`) projecting `209` propositions + `336` relations from `publication_claim_ledger.json`, `atlas_coverage.json`, and `replications.json` into `ocma/tools/ontology_graph.py` (`importlib.util`, zero `sys.path` mutation; isolated fallback enforces unique IDs, root escape, dangling edges, `DependsOn` cycles). Honest statuses: `60 VERIFIED`, `8 INVALIDATED_BY_CONTRADICTION`, `86 STALE_VERSION` (historical `REPL:*` criteria lacking `watched_paths` vs `HEAD`), `55 UNQUALIFIED`; `semantic_truth_certified=False`. |

## 2. Computational Benchmarks (RTX A4000 CUDA GPU)

| Kernel | Baseline Cold | Cycle 3 Cold | Baseline Warm Med | Cycle 3 Warm Med |
| --- | --- | --- | --- | --- |
| `proj_laminar_sources` | `0.7211 s` | `0.8766 s` (+21.6% compile) | `0.168 ms` | `0.181 ms` |
| `adex2comp_group_masks` | `0.8163 s` | `0.7109 s` (-12.9%) | `391.137 ms` | `384.998 ms` |

`Precision.HIGHEST` imposes zero throughput penalty on `adex2comp_group_masks` while `proj_laminar_sources` shows a modest cold-compile increase (`+0.155 s`).

## 3. Orthogonal Cross-Model Critic Diversity & Negative/Constraint Findings

Three independent non-writer reviewers (`Claude`, `Neon`, `Pro`) inspected the Cycle 3 diff and uncovered **orthogonal** defect classes that each other missed:
- **`Claude` (`REJECT`, 4m29s):** Caught a **test-order-dependent GPU spy failure** (`_hdp_family_kernel` bound `apply_registered_rule_update` at import time before `hdp_rule` was monkeypatched), wrong $Q$ definition (`|Im|/(2|Re|)` vs `|lambda|/(2|Re|)`), and overclaimed `4.13 Hz`/`1.2 ms` mechanistic assertions.
- **`Neon` (`REJECT`, 5m15s, 752k in / 35k out):** Caught **`AppliedCalibration.transform.units` drop** (`jnwb_series_units` checked `isinstance(field_calibration, Mapping)` on a frozen dataclass, falling back to `"CALIBRATED"`), **`--check-ontology-graph` fallthrough** (did not return `1` on `ok=False` and corrupted JSON stdout with `scan()`), and unreachable dead `intra_step_rounds` refusal code.
- **`Pro` (`REJECT -> ACCEPT -> ACCEPT`):** Caught **silent drop of all 127 `REPL:*` evidence/claim links** (`build_ontology_graph` read `entry.get("evidence")` instead of `crit.get("evidence")` and `crit.get("name")` instead of `crit.get("claim")`, collapsing all 127 criteria to `UNQUALIFIED`), missing `emitters_lif` `dt_ms` coverage, and `todo_stack.md` item 28 option removal.
- **Frozen durability-manifest constraint (Negative/Trade-off):** Upgrading `cable_filter_sources` globally to `-jnp.expm1(-x)` improved `cable_filter_transfer.error` **3.05×** (`3.475e-7 -> 1.139e-7`), which broke `tests/test_score_field_invariant_checks.py` and (after regenerating `score.json`) broke `tests/test_receipt_durability.py:253` because `score.json` (`2846b385...`) is transitively pinned by frozen `artifacts/release/receipt_durability_manifest_2026-12-02.json:1186`. Resolved via piecewise `alpha = jnp.where(x_ratio < 1e-4, -jnp.expm1(-x_ratio), 1.0 - jnp.exp(-x_ratio))` (`561d4ef5`), preserving both the pinned `3.475e-7` receipt and `x < 1e-4` cancellation safety.
- **Preserved disagreements & gaps:** `jnwb@8a802dd4` `_resolve_series_unit` currently consults `metadata` then `field_level` (not `field_calibration`); pre-existing Cycle 2 (`1a231f5e`) `build_g0_latex.py --check-static` `replications.json` SHA mismatch remains untouched under `G-0` freeze; per-cycle USD cost is `UNKNOWN`.

## 4. Verification Receipts (`561d4ef5`)

- Clean shared-clone `broad --no-stamp` (CPU): **`9,055 passed, 55 skipped, 0 failed`** (`667.97s` main pytest; `24m45s` total; `11/11` paper lanes PASS: `brunel2000` `25`, `caminos` `300`, `gsdr2026` `15`, `jansenrit1995` `19`, `lee2025` `7`, `mazzoni2015` `10`, `mejias2016` `15`, `pcl` `89/14 skip`, `potjans2014` `36`, `qlearning` `9`, `vogels2011` `35`).
- Live GPU alphabetical HDP + Cycle 3 parity: `5 passed in 17.59s`.
- Static/integrity gates: `score_field_invariant_checks.py --check` fresh; `check_record_integrity.py --check` `303/303 pinned, violations=0`; `check_tree_size.py` `2,922 files, violations=0`; `generate_errors_index.py --check` `2,807` sites; `check_manuscript_claims.py --strict` `exit=0`; `check_manuscript_claims.py --check-ontology-graph` `exit=0`; `ruff` `All checks passed!`.
- OCMA post-merge full-suite verification (`ocma@b4341a0`): `pytest -q` **`189 passed in 624.47s (0:10:24)`**; Cycle 3 closed per owner assessment, `JaxFNE` transitioned to `posture: maintenance_only` (`jaxfne@dev@0b5a5556`), and `Valid(c, v_historical)` vs `Applicable(c, v_current)` distinction recorded for the `86` stale historical `REPL:*` propositions.
