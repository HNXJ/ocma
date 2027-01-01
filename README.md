# OCMA

**OCMA** (Ontology-Constrained Multi-Agent Research Workflows) is an open methodological and computational framework for organizing human–AI scientific research and software engineering.

An expert ontology—hypothesis-grouped factors, a signed scale, and a `null` distinction for unaddressed claims—constrains both execution and independent review. Agents are not asked to comply or to approve: given a paper, a package, or a project, they attack what violates its rules, its logic, or its own objectives, its author defends it, and a third party rules on the evidence. This attack-and-defence review is prospective: it is [not yet tested](method/ontology_core.md#violations-attack-and-defence).

## Quick Start

Requires Python `>=3.11`:

```bash
# Config, ontology-graph, and formation checks
python3 -B tools/check_config.py configs/*.json
python3 -B -m pytest -q -p no:cacheprovider tools/

# Full suite (requires optional numpy, scipy; 8–9 min on two cores; tests of an absent repository or package are skipped;
# without node or deno on PATH the tests of method/council.js and method/review.js are skipped too, so read the -rsx lines)
python3 -B -m pytest -p no:cacheprovider -q -rsx
```

## Contents

| Path | Description |
|---|---|
| [method/ontology_core.md](method/ontology_core.md) | Core ontology rules, decision tiers, Epistemic Mindset Space, and [standalone harness](method/public_harness.md) |
| [method/stream_automata.md](method/stream_automata.md) | Persistent `ocma-stream-automata` loop, unified terminal states, and self-improvement proposal lifecycle (`tools/automata.py`) |
| [formations/](formations/README.md) | Multi-agent formations in three categories: `ocma-research-*` (structured research loop for peer-review-sensitive work), `ocma-tournament-*` (goal-directed expansion, review sweeps, debugging), and `ocma-aux-*` (`PREE`/`GDSS` primitives, experiment variants, and contracts) |
| [method/review_rubric.md](method/review_rubric.md) | Scoring from 0 to 100 for studies, syntheses, and mathematics or code; one review runs with [method/review.js](method/review.js) in an agent runner |
| [tools/](tools/) | Config validator, executable ontology graph, review-record checker, and expenditure guard |
| [paper/](paper/main.md) | Plan and claims table of `OCMA-P2`, preregistered study protocols, and bibliography |
| [cases/](cases/) & [evidence/](evidence/) | Reproducible benchmarks, council outputs, and experimental receipts ([index](evidence/README.md)) |

## Publications

| Study | Scope | Record |
|---|---|---|
| **OCMA-P1** | Ontology-constrained multi-LLM scoring of predictive-processing literature (*Sci Rep* 2026) | [paper/ocma-p1/](paper/ocma-p1/README.md) |
| **OCMA-P2** | Computational verification across 10 `JaxFNE` models and controlled council benchmarks (in prep) | [paper/ocma-p2/](paper/ocma-p2/README.md) |
| **OCMA-P3** | Preregistered test of critic agents on public DANDI recordings with `JNWB` (10 datasets shortlisted). Phase 1 is complete on 6 of them, with a null primary result: verified runs 2/18 with ontology critics and re-checked repairs against 4/18 for a lone writer (difference −0.11, p = 1.00; five of the six datasets tied, so the test could not detect a difference) | [spec](paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md) · [Phase 1 report](paper/ocma_p3/phase1_final/PHASE1_M03_REPORT.md) |

## How to Cite

To cite OCMA's software, ontologies, formations, or benchmarks (see [CITATION.cff](CITATION.cff)):

```bibtex
@software{nejat2026ocma,
  author  = {Nejat, Hamed},
  title   = {OCMA: Ontology-Constrained Multi-Agent Research Workflows},
  version = {0.1.0},
  year    = {2026},
  doi     = {10.5281/zenodo.25506161},
  url     = {https://github.com/HNXJ/ocma},
  license = {Apache-2.0}
}
```

For the published predictive-processing literature study (`OCMA-P1`):

```bibtex
@article{nejat2026ocma0,
  author  = {Nejat, Hamed and Westerberg, Jacob A. and Maier, Alexander and Spencer-Smith, Jesse and Bastos, Andr{\'e} M.},
  title   = {Ontology-constrained multi-LLM scoring of hypothesis support in the predictive processing literature},
  journal = {Scientific Reports},
  year    = {2026},
  doi     = {10.1038/s41598-026-77038-y}
}
```

## License

Code is licensed under [Apache-2.0](LICENSE); documentation, ontologies, and methodological materials under [CC BY 4.0](LICENSE-DOCS). See [NOTICE](NOTICE).
