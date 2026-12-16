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
| **Frontend** | Human-facing manuscripts, documentation, and bibliography | `README.md`, `CONTRIBUTING.md`, `paper/main.md`, `paper/references.bib` |
| **Midend** | Reusable ontologies, agent formations, decision tiers, work scrolls, and validators | `method/`, `formations/`, `configs/`, `tools/`, `artifacts/` |
| **Backend** | Reproducible benchmarks, experimental receipts, and case studies | `cases/`, `evidence/` |

### Core Methodological Primitives & Formations
- **Ontologies (`method/`):** Core scoring & provenance rules ([method/ontology_core.md](method/ontology_core.md)), `W8` worker-result rubric ([method/work_ontology.md](method/work_ontology.md)), risk-calibrated escalation tiers ([method/decision_tiers.md](method/decision_tiers.md)), and council runner ([method/council.js](method/council.js)).
- **Formations (`formations/`):** Canonical [formations/README.md](formations/README.md) adaptive block contract covering [ocma-pree/README.md](formations/ocma-pree/README.md) (first-order execution), [ocma-gdss/README.md](formations/ocma-gdss/README.md) (second-order correction with no-op stop rule), [ocma-xpree-xgdss/README.md](formations/ocma-xpree-xgdss/README.md) (uniform-substrate swarm), [ocma-tournament-preegdss/README.md](formations/ocma-tournament-preegdss/README.md) (root-to-leaves sweep), [ADAPTIVE_HORIZON.md](formations/ADAPTIVE_HORIZON.md), [WORK_SCROLL.md](formations/WORK_SCROLL.md), and [EXAMPLES.md](formations/EXAMPLES.md).
- **Executable Ontology (`tools/ontology_graph.py`):** Verifies claim-dependency graphs with line-level locators, SHA-256 evidence integrity, unit compatibility, indirect dependencies, and expected negative statuses.

## Publications (`OCMA-P*` series)

| | OCMA-P1 (formerly OCMA-0) | OCMA-P2 (unified manuscript) | OCMA-P3/P4 (evidence & benchmarks) |
|---|---|---|---|
| **Status** | Published: Nejat et al., *Sci Rep* 2026, `doi:10.1038/s41598-026-77038-y` | In preparation (`paper/main.md`; earlier split drafts retired and archived privately) | Consolidated experimental evidence |
| **Contribution** | Ontology-constrained multi-LLM scoring of literature | Unified open-science manuscript grounded strictly in `JaxFNE`, `JNWB`, and `OCMA` | Limits of organization, evidence-conditioned escalation, and decision theory |
| **Evidence** | 31 predictive-coding oddball studies | `JaxFNE` & `JNWB` repository audits, `ontology_graph.py`, `formations/`, controlled benchmarks | OCMA-2 (`1,080` trials), Probe v6 (`80`), Exp A/B (`96`), Exp C (`60` trials, `0/20` repairs) |
| **Record** | Code and data in `HNXJ/mllm-public` | `paper/main.md`, `paper/references.bib`, `cases/jaxfne/`, `cases/jnwb/` | `evidence/ocma2_routing/`, `evidence/ocma3_escalation/`, `evidence/ocma23_programme/` |

## Optional External Integrations

OCMA defines clean, optional interfaces for an external agent harness, a persistent collective knowledge store, and an execution runtime (`formations/ADAPTIVE_HORIZON.md`, `formations/WORK_SCROLL.md`). External contributors and autonomous agents do not need access to any private harness or knowledge repository to run OCMA's ontologies, formations, benchmarks, or test suites.

## Onboarding

1. This `README.md` (and [CONTRIBUTING.md](CONTRIBUTING.md) for contributors).
2. [AGENTS.md](AGENTS.md) -> [artifacts/agents.md](artifacts/agents.md) (invariants, layout, gates, stop conditions).
3. [artifacts/open_stack.md](artifacts/open_stack.md), [artifacts/goal_stack.md](artifacts/goal_stack.md), and [artifacts/todo_stack.md](artifacts/todo_stack.md).

## Citation & Licensing

- **Citation:** See [CITATION.cff](CITATION.cff) (OCMA software authorship) and `paper/references.bib` (related publications, including OCMA-P1).
- **License:** Original software code and tooling are licensed under [Apache-2.0](LICENSE); original documentation, ontologies, and methodological materials are licensed under [CC BY 4.0](LICENSE-DOCS). See [NOTICE](NOTICE) for attribution and third-party notices.
