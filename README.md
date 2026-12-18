# OCMA — Ontology-Constrained Multi-Agent Research

**OCMA** is an open methodological and computational framework for organizing human–AI scientific research and software engineering around explicit ontologies, falsifiable verification gates, independent non-writer criticism, and cost-aware collaboration.

An expert ontology (hypothesis-grouped factors, a signed scale, and a `null` distinction for "not addressed") constrains both execution and independent council evaluation. Every nonzero claim cites a resolvable evidence locator, agreement is calibrated against a shuffled null, and disagreements are adjudicated by the project owner.

## Quick Start

OCMA runs standalone on Python `>=3.11` with zero external harness or private infrastructure dependencies:

```bash
# Lightweight config, ontology-graph, formation, and hygiene checks (stdlib + pytest)
python3 -B tools/check_config.py configs/*.json
python3 -B -m pytest -q -p no:cacheprovider tools/

# Full regression suite (requires optional scientific extras: numpy, scipy)
PYTHONPATH=. python3 -B -m pytest -p no:cacheprovider -q -rsx
```

## Architecture (`Frontend` / `Midend` / `Backend`)

| Layer | Purpose | Key Paths |
|---|---|---|
| **Frontend** | Human-facing manuscripts, documentation, and bibliography | `README.md`, `CONTRIBUTING.md`, `paper/main.md`, `paper/ocma-p1/`, `paper/ocma-p2/`, `paper/ocma_p3/`, `paper/ocma_p3_shortlist.md`, `paper/references.bib` |
| **Midend** | Reusable ontologies, agent formations, decision tiers, work scrolls, and validators | `method/`, `formations/`, `configs/`, `tools/`, `artifacts/` |
| **Backend** | Reproducible benchmarks, experimental receipts, and case studies | `cases/`, `evidence/` |

### Core Methodological Primitives & Formations
- **Ontologies (`method/`):** Core scoring & provenance rules ([method/ontology_core.md](method/ontology_core.md)), `W8` worker-result rubric ([method/work_ontology.md](method/work_ontology.md)), risk-calibrated escalation tiers ([method/decision_tiers.md](method/decision_tiers.md)), nine-anchor Epistemic Mindset Space ([method/epistemic_mindset_space.md](method/epistemic_mindset_space.md)), and council runner ([method/council.js](method/council.js)).
- **Formations (`formations/`):** Canonical [formations/README.md](formations/README.md) adaptive block contract covering [ocma-pree/README.md](formations/ocma-pree/README.md) (first-order execution), [ocma-gdss/README.md](formations/ocma-gdss/README.md) (second-order correction with no-op stop rule), [ocma-xpree-xgdss/README.md](formations/ocma-xpree-xgdss/README.md) (uniform-substrate swarm), [ocma-tournament-preegdss/README.md](formations/ocma-tournament-preegdss/README.md) (root-to-leaves sweep), [ADAPTIVE_HORIZON.md](formations/ADAPTIVE_HORIZON.md), [WORK_SCROLL.md](formations/WORK_SCROLL.md), and [EXAMPLES.md](formations/EXAMPLES.md).
- **Executable Ontology (`tools/ontology_graph.py`):** Verifies claim-dependency graphs with line-level locators, SHA-256 evidence integrity, unit compatibility, indirect dependencies, and expected negative statuses.

## Publications (`OCMA-P*` series)

| | OCMA-P1 (formerly OCMA-0) | OCMA-P2 (unified manuscript) | OCMA-P3/P4 (evidence & benchmarks) |
|---|---|---|---|
| **Status** | Published: Nejat et al., *Sci Rep* 2026, `doi:10.1038/s41598-026-77038-y` | In preparation (`paper/ocma-p2/README.md` placeholder; dual `OCMA-RF100` + strict gates) | Preregistered (`paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`, `Phase 0` ready) + `JNWB v0.3.1` (`378` trials) |
| **Contribution** | Ontology-constrained multi-LLM scoring of literature | 10-paper computational verification in `JaxFNE v0.5.16` + `OCMA` council & controlled benchmarks | 10-paper empirical electrophysiology verification in `JNWB v0.3.1` + DANDI |
| **Evidence** | 31 predictive-coding oddball studies | 10 `JaxFNE` models, `J24.1` (`88` papers), `OCMA-1/2/3` (`1,614` trials) | `JNWB v0.3.1` (`378` trials), `DANDI:000253` anchor + `9` untouched DANDI datasets |
| **Record** | `paper/ocma-p1/README.md` (`HNXJ/mllm-public`) | `paper/ocma-p2/README.md`, `paper/main.md`, `cases/jaxfne/`, `evidence/ocma{1,2,3}_*/` | `paper/ocma_p3/EXPERIMENTAL_SPECIFICATION.md`, `paper/ocma_p3_shortlist.md`, `cases/jnwb/`, `HNXJ/jnwb` |

## Optional External Integrations

OCMA defines clean, optional interfaces for an external agent harness, a persistent collective knowledge store, and an execution runtime (`formations/ADAPTIVE_HORIZON.md`, `formations/WORK_SCROLL.md`). External contributors and autonomous agents do not need access to any private harness or knowledge repository to run OCMA's ontologies, formations, benchmarks, or test suites.

## Onboarding

1. This `README.md` (and [CONTRIBUTING.md](CONTRIBUTING.md) for contributors).
2. [AGENTS.md](AGENTS.md) -> [artifacts/agents.md](artifacts/agents.md) (invariants, layout, gates, stop conditions).
3. [artifacts/open_stack.md](artifacts/open_stack.md), [artifacts/goal_stack.md](artifacts/goal_stack.md), and [artifacts/todo_stack.md](artifacts/todo_stack.md).

## How to Cite

If you use OCMA's software, ontologies, formations, or benchmarks, please cite this repository (see [CITATION.cff](CITATION.cff)):

```bibtex
@software{nejat2026ocma,
  author  = {Nejat, Hamed},
  title   = {OCMA: Ontology-Constrained Multi-Agent Research},
  year    = {2026},
  url     = {https://github.com/HNXJ/ocma},
  license = {Apache-2.0}
}
```

For the published predictive-processing literature scoring study (`OCMA-P1`), please cite:

```bibtex
@article{nejat2026ocma0,
  author  = {Nejat, Hamed and Westerberg, Jacob A. and Maier, Alexander and Spencer-Smith, Jesse and Bastos, Andr{\'e} M.},
  title   = {Ontology-constrained multi-LLM scoring of hypothesis support in the predictive processing literature},
  journal = {Scientific Reports},
  year    = {2026},
  doi     = {10.1038/s41598-026-77038-y}
}
```

## Licensing

- Original software code and tooling are licensed under [Apache-2.0](LICENSE); original documentation, ontologies, and methodological materials are licensed under [CC BY 4.0](LICENSE-DOCS). See [NOTICE](NOTICE) for attribution and third-party notices.
