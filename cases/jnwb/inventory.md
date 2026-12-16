# Case 2 inventory at jnwb `92d118ea` (2026-11-12)

Replaces the unit table in `README.md` that cited `5bfee7b0`. Paths are relative to `$OCMA_REPO` (`jnwb` checkout).
Observed with `Test-Path` / directory listing on 2026-11-12; git wins if HEAD moves.

| Kind | id / path | Present |
|---|---|---|
| Replication (DANDI 000253) | `glo_s1_responsive` | yes — `artifacts/showcases/openscope_glo.json` |
| Replication | `glo_s1_allunits` | yes |
| Replication | `glo_s2v2` | yes |
| Replication | `glo_lfp_clock` | yes |
| Related | `paper2agent_glo` | yes — `artifacts/showcases/related.json` |
| Validation calibration | `xflip_calibration_0.2.5` | yes |
| Validation calibration | `vflip_calibration_0.2.4` | yes |
| Validation calibration | `curation_calibration_0.2.13` | yes |
| Validation calibration | `cuda_parity_0.2.4` | yes |
| Validation performance | `baseline_performance` | yes — `artifacts/benchmarks/performance/baseline_performance.json` |
| Validation performance | `peak_memory` | yes |
| Validation performance | `import_breakdown` | yes |
| Validation frozen | `frozen_validated` | yes — `artifacts/process/frozen_validated.json` |
| Validation studies | Fleiss / Hill / Major / Siegle-Jia | yes — cited in `docs/references.md` (build-time) |
| Validation closure | `blocker_fixpoint_receipt` | yes — build list |
| Receipt, no card | `curation_calibration_0.2.14` | yes — `artifacts/benchmarks/calibration/curation_calibration_0.2.14.md` |
| Receipt, no card | `vflip2_separation_0.2.14` | yes |
| Receipt, no card | `gpu_launch_overhead_0.2.5` | yes |
| Receipt, no card | `complexity_inventory` | yes |
| Roadmap candidate | 16-12 isi_cv | pending 17-144 |
| Roadmap candidate | 16-12 WaveMAP | needs corpus + card spec (decision 5); evidence tree `<local-workspace>/wavemaps-jnwb` |
| Roadmap candidate | 16-12 empirical_corpus | needs card spec + public-dashboard ruling |
| Roadmap candidate | 15-11 vflip2 planted | needs reference simulation code |
| Roadmap candidate | 12-21 planted delay/direction | needs jaxfne broadband field |

Counts at this SHA: 4 replication + 1 related + 13 validation cards the build reads + 4 cardless receipts on disk.
Delta vs `5bfee7b0` README table: same public unit set; HEAD advanced; no PhysMAP units in jnwb.
