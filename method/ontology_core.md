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
resolve. Factors about the unit's source document may cite the source instead, but must cite something; the glossary
lists them.

## Council and agreement

Independent raters (same prompt, no shared context) score every unit; one feedback round shows each rater the
others' outputs and requires keep-or-revise, with evidence, on every factor whose spread exceeds 0.4. Agreement:
Krippendorff alpha per hypothesis group, against a shuffled baseline (unit labels permuted, 1000 draws),
reported before and after feedback. Residual disagreements on the group that carries the case's main claim go to
keeper adjudication, each verdict citing its evidence.

A config with `agreement.feedback_scope: "contested"` limits the feedback round to contested cells: a factor of a
unit where the first-round scores differ by more than `agreement.feedback_spread`, or where some raters give a number
and others null. Raters are asked again about those cells only; every other cell keeps its first-round score and
evidence, whatever the second round returns. Without the key (OCMA-J24.1, frozen) the second round may move any cell.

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

## Violations, attack, and defence

The ontology is everything an agent is given to hold a piece of work against: definitions, units, rules of inference,
instructions, protocols, objectives, and the claims the work makes for itself. It does more than direct the agent that
writes. It gives every other agent grounds to object: *given what I know, this is a violation.* Independent review in
OCMA means trying to break the work on those grounds, while its author tries to defend it.

`Violates(X, r | K, E)`: part $X$ of the work breaks rule $r$ of ontology $K$, as evidence $E$ shows. The kind of violation
follows from where $r$ comes from:

| Kind | The rule broken | Example |
|---|---|---|
| `definition` | a definition, unit, scale, or construct boundary | adaptation release reported as prediction error |
| `rule` | a declared procedure | held-out data used for tuning; a family of tests left uncorrected |
| `logic` | a step that does not follow | a circular test; a proof gap; a conclusion wider than its evidence |
| `objective` | the work's own goal or claim | a review that lists studies but integrates nothing; $O(n^3)$ code where $O(n^2 \log n)$ gives the same result |

1. **Attack.** A reviewer who did not write the work names $X$, $r$, and $E$ (a locator), and what is wrong. An objection that
   breaks no rule is not an attack and needs no answer: a stated limit of scope, novelty, or reach may lower a score with
   its reason; a preference costs nothing. Two things are easy to accept and must be checked: a hazard the work names
   but does not handle although a result depends on it, and a cause it states for a failed or null result without evidence.
2. **Defence.** The author, or an agent defending the work, answers every attack: *concede* and repair, or *rebut* with
   evidence. An unanswered attack is conceded. Narrowing a claim to escape an attack is a concession and is recorded as one.
3. **Ruling.** Someone with no part in it (not the work's author, nor whoever made or defended that attack) settles each
   rebutted attack from the evidence: `upheld`, `dismissed`, or `open`. Having attacked elsewhere in the work bars nobody.
   Open attacks go to the human, not to a vote.
4. **Re-check.** A repair is new work. It counts only after someone other than the author, and other than a
   defender who made it, has checked it.
5. **Score.** Each reviewer scores the work 0–100 when attacking it, blind, with a reason for every point lost. A score
   changed after the rulings is reported beside the first and decides nothing ([review_rubric.md](review_rubric.md)).

**Stance.** Tell every agent the same thing: this is ongoing work, these are its objectives, this is how the work is done,
and how good is it? Nobody gains by passing it, failing it, agreeing, or raising more objections. Finding no violation is a
complete review. A missed violation and a false attack are both errors. False attacks can be counted in
any review, as the share of settled attacks that were dismissed. Misses need a list fixed beforehand and kept from the
reviewers: defects planted in the work, or known hazards of its inputs (duplicated rows, missing units, clocks that disagree).
A listed hazard counts only if the work leaves it unhandled, as someone with no part in the review finds before the
attacks are read.

**Prior work.** Two agents arguing before a judge is an old proposal for overseeing AI ([Irving et al. 2018](https://arxiv.org/abs/1805.00899)), and
debate between language models has helped weaker judges answer questions
([Khan et al. 2024](https://arxiv.org/abs/2402.06782)). What differs here: an attack must name a rule of a declared ontology and a
locator, neither side is rewarded for winning, and an attack ends in a repair that is re-checked. Evidence that a checking
agent helps remains thin. In [Gao et al. 2026](https://arxiv.org/abs/2612.25603), 4 of 75 runs failed with an auditor that
checked each reply against the run's logs and 11 of 75 without it (Fisher's exact test, $p = 0.10$, computed here from
their Table 4), and one model did the work, played the users, and graded the runs.

**Status: prospective.** In `OCMA-1` and `OCMA-2`, adding reviewers did not beat a lean single pass overall, with or
without a re-check of repairs (an exploratory cut on coupled tasks favoured two multi-agent arms in `OCMA-1`,
`12/18` and `11/18` against `8/18`; `OCMA-2` did not reproduce it, `55/72` against `58/72`). `OCMA-P3` Phase 1, now
complete, did not show a benefit from critique and repair, with or without a re-check. No arm so far let the author rebut
and a third party rule
([ocma-research evidence table](../formations/ocma-research/README.md#cross-project-evidence-behind-the-loop)). Use it
where being wrong is costly, not on routine work.

[review.js](review.js) runs one such review, and `tools/review_record.py` checks its record: an attack must name a rule and a
locator, nobody rules on their own work, attack, or defence, no score given after the rulings charges a dismissed attack, and no repair counts
without a re-check; whoever defended gives no review and does not re-check that repair, and a record with rulings
keeps the blind scores. The checker tests the record's form, not whether a ruling is right.

## Critique properties (no permanent roles or compulsory formations)

Independent criticism relies on three empirical properties rather than fixed reviewer personas or consensus:

1. **Critic diversity:** independent reviewers surface distinct defect classes.
2. **Critic independence:** prior scores and verdicts do not constrain subsequent judgments.
3. **Critic complementarity:** mathematical, empirical, methodological, and editorial criticism target orthogonal dimensions of validity, converging toward defensible claims rather than forced agreement.
