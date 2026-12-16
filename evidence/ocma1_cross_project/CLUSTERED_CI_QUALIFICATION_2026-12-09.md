# Task/Commit-Clustered 95% Bootstrap CI Qualification (`OCMA-1`, `OCMA-2 B6`, `Exp C`, 2026-12-09)

- **Purpose:** Resolve DPR4's statistical-clustering deficiency using existing trial-level receipts (`receipts.jsonl`) without running new trials.
- **Method:** Nonparametric cluster bootstrap resampling unique `task_id` / commit clusters with replacement (`10,000` draws, `np.random.default_rng(np.random.SeedSequence(20261209))`), verified against exact pass counts in `evidence/ocma1_eval/confirmatory/analysis_summary.json`, `evidence/ocma2_routing/b6_confirmatory/analysis_option_b.json`, and `evidence/ocma3_escalation/exp_c_historical_analysis.json`.

## 1. `OCMA-1` Confirmatory (`18` task clusters × `3` seeds = `54` trials/arm)

| Arm | Strict Passes (`k/n`) | Rate (%) | Unclustered 95% Wilson CI (%) | Task-Clustered 95% Bootstrap CI (%) |
|---|---:|---:|---|---|
| `A1` | `36/54` | `66.7` | `[53.4, 77.8]` | `[44.4, 88.9]` |
| `A2` | `39/54` | `72.2` | `[59.1, 82.4]` | `[51.9, 90.7]` |
| `B` | `38/54` | `70.4` | `[57.2, 80.9]` | `[48.1, 88.9]` |
| `C` | `39/54` | `72.2` | `[59.1, 82.4]` | `[53.7, 90.7]` |
| `D0` | `35/54` | `64.8` | `[51.5, 76.2]` | `[42.6, 85.2]` |
| `D1` | `35/54` | `64.8` | `[51.5, 76.2]` | `[44.4, 83.4]` |
| `D2` | `38/54` | `70.4` | `[57.2, 80.9]` | `[51.9, 87.0]` |

## 2. `OCMA-2 B6` Confirmatory (`108` task clusters × `2` seeds = `216` trials/arm)

| Arm | Strict Passes (`k/n`) | Rate (%) | Unclustered 95% Wilson CI (%) | Task-Clustered 95% Bootstrap CI (%) |
|---|---:|---:|---|---|
| `A2` | `184/216` | `85.2` | `[79.8, 89.3]` | `[78.2, 91.2]` |
| `D0` | `184/216` | `85.2` | `[79.8, 89.3]` | `[78.7, 91.2]` |
| `D2*` | `182/216` | `84.3` | `[78.8, 88.5]` | `[77.8, 90.3]` |
| `R_comp` | `179/216` | `82.9` | `[77.3, 87.3]` | `[75.9, 89.4]` |
| `R_ast` | `184/216` | `85.2` | `[79.8, 89.3]` | `[78.2, 91.2]` |

## 3. `Experiment C` (`10` commit clusters × `2` seeds = `20` trials/arm)

| Arm | Hidden Passes (`k/n`) | Rate (%) | Unclustered 95% Wilson CI (%) | Commit-Clustered 95% Bootstrap CI (%) |
|---|---:|---:|---|---|
| `A2` | `16/20` | `80.0` | `[58.4, 91.9]` | `[50.0, 100.0]` |
| `A2_verify` | `17/20` | `85.0` | `[64.0, 94.8]` | `[60.0, 100.0]` |
| `E_cond_v2` | `16/20` | `80.0` | `[58.4, 91.9]` | `[59.9, 100.0]` |

*All primary §5 directional conclusions remain intact under cluster-level uncertainty (`A2` dominates cost efficiency; `R_comp` fails critical-defect non-inferiority; `E_cond_v2` incurs `1.97×` USD with `0/20` causal repairs).*

## 4. Paired Task/Commit-Cluster 95% Bootstrap Contrasts

Resampling shared `task_id` / commit clusters jointly across compared arms (`10,000` draws, `SeedSequence(2026120901)`, `tools/compute_clustered_cis.py`, receipt `evidence/ocma1_cross_project/ocma_clustered_cis_2026-12-09.json`):

| Campaign (Clusters) | Contrast (`A - B`) | $\Delta$ Pass Rate (95% CI) | $\Delta$ USD / Trial (95% CI) | $E_{\mathrm{agg}}$ Ratio `A/B` (95% CI) |
|---|---|---:|---:|---:|
| `OCMA-1` (`18`) | `A2 - C` | `+0.0%` (`[-7.4, +9.3]%`) | `-$0.0738` (`[-0.0783, -0.0690]`) | `30.52×` (`[25.75, 37.16]×`) |
| `OCMA-1` (`18`) | `D2 - C` | `-1.9%` (`[-18.5, +16.7]%`) | `-$0.0587` (`[-0.0628, -0.0545]`) | `4.23×` (`[3.39, 5.33]×`) |
| `OCMA-1` (`18`) | `D2 - A2` | `-1.9%` (`[-18.5, +16.7]%`) | `+$0.0151` (`[+0.0135, +0.0169]`) | `0.139×` (`[0.110, 0.178]×`) |
| `OCMA-2 B6` (`108`) | `R_comp - D2*` | `-1.4%` (`[-4.6, +1.9]%`) | `-$0.0030` (`[-0.0039, -0.0022]`) | `1.35×` (`[1.20, 1.52]×`) |
| `OCMA-2 B6` (`108`) | `A2 - D2*` | `+0.9%` (`[-2.8, +4.6]%`) | `-$0.0090` (`[-0.0096, -0.0084]`) | `4.94×` (`[4.63, 5.27]×`) |
| `OCMA-2 B6` (`108`) | `R_ast - A2` | `+0.0%` (`[-3.2, +3.2]%`) | `+$0.0052` (`[+0.0042, +0.0061]`) | `0.309×` (`[0.278, 0.347]×`) |
| `Exp C` (`10`) | `E_cond_v2 - A2` | `+0.0%` (`[-15.0, +15.0]%`) | `+$0.0088` (`[+0.0051, +0.0125]`) | `0.508×` (`[0.388, 0.688]×`) |
| `Exp C` (`10`) | `E_cond_v2 - A2_verify` | `-5.0%` (`[-20.0, +10.0]%`) | `+$0.0083` (`[+0.0045, +0.0123]`) | `0.504×` (`[0.367, 0.685]×`) |
