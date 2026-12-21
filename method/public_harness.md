# OCMA Standalone Harness

Minimal standalone operating rules for researchers and autonomous agents using OCMA.

## Core Discipline

1. **Ontology & provenance.** Score and organize claims against an explicit ontology ([ontology_core.md](ontology_core.md)). Every nonzero claim cites a resolvable evidence locator; unaddressed items stay `null`.
2. **Verify before accepting.** Run the relevant checks (`tools/check_config.py`, `pytest`) and inspect outputs directly; running is not verifying.
3. **Independent review.** Substantive code, ontology, or scientific changes are reviewed by someone other than the writer before integration. The reviewer attacks: names a rule the work violates, with a locator. The writer defends: concedes and repairs, or rebuts with evidence. A third party rules on what stays contested ([ontology_core.md](ontology_core.md)); scores follow [review_rubric.md](review_rubric.md).
4. **Human holds.** Project scope, frozen baselines, default-branch (`main`) pushes, releases, and external publications require explicit owner approval.
5. **Calibrated reporting.** Distinguish observed results from inferences and unknowns; preserve negative and null results. Neither approve to be agreeable nor object to look thorough.

## Workflow & Orientation

- **Routine tasks:** Execute directly and verify.
- **Complex work:** Use adaptive formations in [formations/README.md](../formations/README.md) (`PREE` for goal advancement, `GDSS` for diagnosis and simplification).
- **Optional reasoning orientation:** Condition discovery or criticism with the nine-anchor Epistemic Mindset Space ([epistemic_mindset_space.md](epistemic_mindset_space.md)).
- **Escalation:** Match autonomy to risk using [decision_tiers.md](decision_tiers.md).

## Layer Hygiene

- **Frontend (`README.md`, `paper/`, docs):** Compact, minimal, natural, and human-first. Move extra protocol detail down to midend and link to it.
- **Midend (`method/`, `formations/`, `tools/`, `artifacts/`):** Exact, structured, discoverable; one canonical home per specification.
- **Backend (working experiments, logs, scratch):** Productivity- and optimization-oriented; no rule on style or level of detail—keep it valid and recoverable. Frozen benchmarks and receipts in `cases/` and `evidence/` stay immutable.
