# Ontology core (shared by every case)

A case's domain glossary defines its factors and hypothesis groups; this file fixes what every case shares.
Origin: Nejat et al., Sci Rep 2026 (doi:10.1038/s41598-026-77038-y; `hnxj/mllm-public`). First instance:
OCMA-J24.1, `cases/jaxfne/glossary.md`.

## Unit and factors

One unit of analysis per case (a reference paper, a dashboard card). Factors are grouped by hypothesis, 6 to 10
per group; each factor has an ID, a short key used verbatim in the output JSON, and a one-line definition that
names where the evidence lives.

## Scale

| Score | Meaning |
|---|---|
| +1.0 | present and verified: the cited evidence shows it for this unit |
| +0.6 | present, partial (a subset, a qualitative match, a value without tolerance) |
| +0.2 | indirect (a generic capability, no unit-specific use) |
| 0.0 | searched and absent |
| -0.6 | present but disagrees (a documented departure, a recorded comparison that misses) |
| -1.0 | refused or withdrawn |
| null | not applicable to this unit |

0 and null are distinct: 0 is a search result, null is a property of the unit. A score that records existence
(e.g. "scored") is +1 whatever the outcome; the outcome is its own factor.

## Evidence rule

Every non-zero score cites at least one locator that a script can check (a `path:line` relative to the
repository root, a dataset id, a receipt path). The case's validator rejects a score whose locator does not
resolve. Factors about the unit's source document may cite the source instead; the glossary lists them.

## Council and agreement

Independent raters (same prompt, no shared context) score every unit; one feedback round shows each rater the
others' outputs and requires keep-or-revise, with evidence, on every factor whose spread exceeds 0.4. Agreement:
Krippendorff alpha per hypothesis group, against a shuffled baseline (unit labels permuted, 1000 draws),
reported before and after feedback. Residual disagreements on the group that carries the case's main claim go to
keeper adjudication, each verdict citing its evidence.

## Derived scores

Group score = mean of non-null factors; a "gap" factor counts only when negative. A /100 summary, where a case
reports one, is derived from the group scores and never rated directly. Decision rules (which unit earns which
action) are declared in the case glossary before the full council runs.

## Versioning

Glossary and prompt are frozen per council run. A change after seeing outputs is a new version (J24 -> J24.1),
the earlier run is kept, and the version note gives the defect and its evidence.

## Version-dependent verification

A verified scientific or numerical claim is always conditional:
`Verified(P | v, D, epsilon, M)`
where `P` is the proposition, `v` is the implementation version/commit, `D` is the tested domain and transition
boundaries, `epsilon` is the acceptance tolerance, and `M` is the verification method (oracle, precision, device).
Modifying `v` or its dependencies invalidates prior verification of `P` until proportionate requalification confirms
`(D, epsilon, M)` without relying on stale boundary fixtures.

Two epistemic boundaries hold without adding registries or ceremony:
1. Runtime interoperability across development heads is distinct from released-package distribution compatibility.
2. Implementation and provenance audits verify receipts, builds, and hygiene, and do not close scientific peer review.

## Operational relations and constraints

To distinguish a scientific ontology from a procedural operating contract, claims and evidence are typed over propositions ($P, Q$), evidence ($E$), explicit assumptions ($A$), verification methods ($M$), artifacts ($V$), software versions ($v$), domain boundaries ($D$), and tolerances ($\epsilon$):

- **Core relations:**
  - `Supports(E, P | A, M)` — evidence $E$ supports proposition $P$ under assumptions $A$ and method $M$.
  - `Contradicts(E, P | A, M)` — evidence $E$ falsifies or departs from $P$ under $(A, M)$; negative outcomes remain preserved rather than deleted.
  - `DependsOn(P, Q)` — validity of $P$ relies on upstream lemma, dataset, or software proposition $Q$ (optional `expected_status`, default `"VERIFIED"`, allowing negative-baseline dependencies such as `"INVALIDATED_BY_CONTRADICTION"`).
  - `Qualifies(V, P | D, epsilon)` — verification artifact $V$ bounds $P$ within domain $D$ and tolerance $\epsilon$ (with optional `required_units`/`measured_units` dimensional compatibility checks).
- **Implemented semantics vs. prospective formalization:** Locator resolution, optional `sha256` evidence/artifact authenticity, the 7-point scale, Krippendorff's $\alpha$, versioned JSON/Markdown audit receipts, and the executable claim-graph validator (`tools/ontology_graph.py`, including optional `indirect_dependencies` across external repo versions and demonstrated on `evidence/ocma1_cross_project/xfer10_ontology_graph.json`, `lansa_identifiability_ontology_graph.json`, `jnwb_numerical_ontology_graph.json`, and `fixation_stage1_prospective_ontology_graph.json`) are mechanically enforced today; automated CI hook integration across every repository remains prospective.
- **Structural validity vs. scientific truth:** A structurally valid claim graph and resolving `repo:` locators enforce acyclicity, scope/tolerance matching, version-staleness propagation, and contradiction preservation, and do **not** certify empirical or mathematical truth of cited evidence.
- **Minimal, demand-driven use:** Claim graphs are optional tools applied where real scientific cases expose dependency, version, or scope risks; routine scientific work is not required to construct a graph.

## Construct separation and discriminative tests

An ontology must separate experimental observables and task-state confounders from umbrella theoretical constructs, never collapsing distinct processes that share a surface contrast into one universal mechanism (e.g., equating every oddball or omission elevation with canonical prediction error; Nejat et al., Sci Rep 2026; Bastos et al., 2020; Westerberg & Xiong et al., 2025).

- **Five-construct separation (predictive-processing and circuit cases):**
  1. **Local sensory change:** response to a local stimulus transition after repeated elements (e.g., `x-x-x-y` local oddball), which can drive early feedforward L2/3 spiking (`>50%` of units across visual areas) even when fully expected after habituation and without monotonic deviance-probability scaling (Westerberg & Xiong et al., 2025, *Results*, Fig. 2, Extended Data Fig. 7).
  2. **Adaptation:** short- or intermediate-timescale response attenuation and its release across repetitions (rapid passive fatigue vs. multi-trial repetition buildup across dozens of trials), requiring controls such as `P4 - P3` double contrasts or matched inter-repetition intervals (Bastos et al., 2020, *Results* Figs. S5, S7, *Discussion*; Westerberg & Xiong et al., 2025, *Results*).
  3. **Learned expectation:** internal priors acquired from statistical regularities or habituation (`2,000–2,850` trials), assayed independently of stimulus violation—e.g., via pre-stimulus stimulus-specific spiking information, deep-layer feedback alpha/beta coupling, or pupillary violation responses (Bastos et al., 2020, Figs. 2F, 5F; Westerberg & Xiong et al., 2025, *Methods*, Extended Data Fig. 3).
  4. **Global mismatch:** violation of an acquired sequence or contextual rule holding local transition and adaptation constant (e.g., rare `x-x-x-x` vs. predictable `x-x-x-x` control block, or block-switch violation trials), which can emerge sparsely and late in higher-order extragranular feedback pathways without L2/3 feedforward error propagation or interneuron subtraction (Westerberg & Xiong et al., 2025, Figs. 3–5), or reflect uninhibited feedforward routing when pathway-specific alpha/beta preparation is absent (Bastos et al., 2020, Fig. S6A, Fig. 6).
  5. **Task state:** behavioral report contingencies (no-report fixation vs. active delayed match-to-sample report), attention or working-memory updating (e.g., area 7A high-beta reversal), arousal/locomotion covariates, and cross-session drift (Bastos et al., 2020, Figs. 1A, 3C; Westerberg & Xiong et al., 2025, *Introduction*, *Methods*).
- **Discriminative experiment requirement (`Discriminates(E, H_i, H_j | A, M)`):**
  - Evidence $E$ from an unseparated contrast cannot earn `Supports(E, P_mech | A, M)` at `+1.0` for a theoretical mechanism $P_{\mathrm{mech}}$ (score at most `+0.6` partial or `+0.2` indirect per case glossary, naming unexcluded rivals).
  - High-confidence mechanistic factors require discriminative controls separating competing accounts (canonical subtractive microcircuits vs. predictive routing vs. adaptation release): matched-stimulus/position control blocks, parametric deviance scaling, matched inter-repetition intervals, pre- vs. post-stimulus dissociation, no-report baselines, and laminar/cell-type interrogation.
  - Because components can dissociate across areas, layers, bands, and paradigms, `Contradicts(E, P_universal | A, M)` records remain preserved to scope or revise the model rather than forcing heterogeneous observables into a universal prediction-error scheme.

## Critique properties (no permanent roles or compulsory formations)

Independent criticism relies on three empirical properties rather than fixed reviewer personas or consensus:

1. **Critic diversity:** independent reviewers surface distinct defect classes.
2. **Critic independence:** prior scores and verdicts do not constrain subsequent judgments.
3. **Critic complementarity:** mathematical, empirical, methodological, and editorial criticism target orthogonal dimensions of validity, converging toward defensible claims rather than forced agreement.
