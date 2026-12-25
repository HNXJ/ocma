# Evidence index

Receipts and reports of finished studies. Files here are records: they are not edited after the fact, and later corrections are stated in [paper/main.md](../paper/main.md) (claims `C1` to `C6`) and [artifacts/state.md](../artifacts/state.md). `OCMA-P3` evidence is in [paper/ocma_p3/](../paper/ocma_p3/), council outputs are in [cases/](../cases/).

| Path | Study | Claim | Read first |
|---|---|---|---|
| `ocma1_eval/` | OCMA-1: single agent against multi-agent arms on 18 tasks; two pilots and one confirmatory run | `C4` | [confirmatory report](ocma1_eval/confirmatory_report_2026-12-03.md) |
| `ocma2_routing/` | OCMA-2: choosing the set-up by code complexity; the confirmatory run is `B6` | `C4` | [B6 report](ocma2_routing/b6_confirmatory_report_2026-12-04.md) |
| `ocma2_routing_v2/` | OCMA-2 v2: a single pass against the full procedure on 252 new tasks, with the repaired harness; confirmatory | `C4` | [report](ocma2_routing_v2/report_2026-12-25.md) |
| `ocma2_fidelity/` | Three-rater fidelity scores (`OCMA-RF100`) for the ten JaxFNE models; descriptive | `C1` | [scores](ocma2_fidelity/ocma_rf100_council_2026-12-16.json) |
| `ocma3_escalation/` | OCMA-3: a falsifier agent on planted defects (`Exp A/B`) and on historical bugs (`Exp C`) | `C5` | [A/B report](ocma3_escalation/exp_ab_mechanism_report_2026-12-05.md), [C report](ocma3_escalation/exp_c_historical_report_2026-12-07.md) |
| `ocma1_cross_project/` | Observational use of OCMA in other projects, confidence intervals clustered by task, and the executable ontology graph | `C3` | [ontology audit](ocma1_cross_project/PROSPECTIVE_ONTOLOGY_UTILITY_EMPIRICAL_AUDIT_2026-12-09.md), [clustered intervals](ocma1_cross_project/CLUSTERED_CI_QUALIFICATION_2026-12-09.md) |
| `ocma23_programme/` | Synthesis of OCMA-2 and OCMA-3, and protocols that were held and not run | none | [synthesis](ocma23_programme/OCMA23_SCIENTIFIC_CONSOLIDATION_AND_THEORY_2026-12-09.md) |
| `ocma_review/` | OCMA applied to its own method and tools (2026-12-21) | none | [specification](ocma_review/mathcode_spec_2026-12-21.md), [record](ocma_review/mathcode_review_2026-12-21.json) |
| `scrolls/` | Log of natural work episodes | none | [log](scrolls/natural_work_scrolls.jsonl) |
| `*.md` in this folder | Three observational notes: adaptive organization, a JaxFNE v0.5.13 case, and the use of epistemic mindsets | none | the notes themselves |

`C2` (council agreement on 88 papers) rests on [cases/jaxfne/council/](../cases/jaxfne/council/), and `C6` on the public `HNXJ/jnwb` repository.

**File names.** `neon_*` and `sonnet_*` are review rounds by other models, numbered `_r1`, `_r2`; a file without a number is usually the last round. `*_receipts.jsonl` and `receipts.jsonl` hold one line per trial. `*_analysis.json` and `*_summary.json` are computed from them. In `ocma3_escalation/`, `p3_*`, `p4_*`, `probe_v*` and `q24_*` are pilots that shaped the assay, not results.
