# OCMA-P2 — Unified Public Manuscript Plan

Unified manuscript plan grounded strictly in public, executable open-science evidence from **`JaxFNE`**, **`JNWB`**, and **`OCMA`**, building on published `OCMA-P1` (Nejat et al., *Sci Rep* 2026, `doi:10.1038/s41598-026-77038-y` [@nejat2026ocma0; @ocma2026repo; @jaxfne2026repo; @jnwb2026repo]).

- **Scope boundary:** Personal infrastructure (`Jarness`, `Jynx`) and unpublished private datasets are explicitly out of scope for the manuscript.
- **Retired split drafts:** Earlier split drafts (`paper/ocma1/`, `paper/ocma1_integrated/`) have been retired from the public repository and preserved privately.
- **Canonical bibliography:** `paper/references.bib` (verified by `tools/test_references.py`).

## Core Empirical Pillars

1. **Repository council audits (`cases/jaxfne/`, `cases/jnwb/`):** Ontology-constrained multi-agent evaluation of published model/analysis replications against `path:line` evidence locators and shuffled-label baselines.
2. **Executable claim-dependency ontologies (`tools/ontology_graph.py`):** Demand-driven verification graphs enforcing line-level locators, SHA-256 evidence integrity, unit compatibility, indirect dependency propagation, and expected negative statuses.
3. **Adaptive agent formations (`formations/`):** Reusable block contracts (`ocma-pree`, `ocma-gdss`, `ocma-xpree-xgdss`, `ocma-tournament-preegdss`) and `W8` worker-result scoring (`method/work_ontology.md`).
4. **Controlled routing and escalation benchmarks (`cases/ocma1_eval/`, `cases/ocma2_routing/`, `cases/ocma3_escalation/`):** Held-out task suites, cryptographic B5 seal (`cases/ocma2_routing/build_b5_seal.py`), and negative/bounded escalation results (`Exp C`, `0/20` repairs).
