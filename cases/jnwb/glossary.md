# OCMA-N24 glossary: dashboard evidence for one jnwb card (draft, not frozen)

Case 2 of `method/ontology_core.md`, which fixes the scale, the 0-vs-null rule, the evidence rule, the council and
versioning; this file defines only the factors, groups and decision rules. Form follows OCMA-J24.1 (case 1).
Unit of analysis: one dashboard card or card candidate of jnwb (inventory in `README.md`). Every non-zero score
cites a locator in the jnwb repository at the commit the run names: a `path:line` from the repository root, a
DANDI `{id, version, asset_id}`, or a receipt path. Vocabulary is jnwb's own: datasets and verdicts from
`scripts/dashboard/data.schema.json`, operations from `jnwb.__all__`, claim classes from `artifacts/fact_stack.md`.

## H1 Analysis grounded in jnwb (IDs 1-8)

| ID | Key | Definition |
|---|---|---|
| 1 | Dataset identified | the input is named exactly: DANDI id, version and asset sha256, or a corpus session id |
| 2 | Public operation | every reported quantity is computed by a symbol in `jnwb.__all__` (`docs/api.md`) |
| 3 | Signal class | spikes or LFP is stated, and the two are never pooled |
| 4 | Units and axes | sample rate, units, axis order and index base are recorded with the result |
| 5 | Claim class | the claim is declared as magnitude, prevalence, lag asymmetry, delay or inference |
| 6 | Controls declared | a known positive, known negative, null or shuffle is named for the estimand |
| 7 | Explicit randomness | every random draw takes a recorded `rng` or seed |
| 8 | Invariant breach | gap factor: -1 when an invariant is broken (invented value, pooled classes, log before mean); 0 searched and none found; null n/a |

## H2 Evidence in the repository (IDs 9-16)

| ID | Key | Definition |
|---|---|---|
| 9 | Receipt committed | a tracked receipt holds the result, with its sha256 |
| 10 | Rerunnable | a stated command at a stated commit regenerates the receipt |
| 11 | Independent recomputation | the number was recomputed without importing jnwb (the 16-12 rule) |
| 12 | Quantitative match | a published value or planted ground truth is compared with a declared tolerance, and the comparison is recorded |
| 13 | Preregistered | estimand, controls, tolerance and verdict rule were committed before the scored run |
| 14 | Scored | a verdict exists: +1 whatever its outcome; the outcome is scored in factor 12; -1 only when withdrawn |
| 15 | Replicated | a `replications[]` entry by another agent or host carries a `report_sha256` |
| 16 | No target fitting | no parameter was tuned to the target, or the tuning is declared |

## H3 Dashboard readiness (IDs 17-24)

| ID | Key | Definition |
|---|---|---|
| 17 | Named target | a reference figure, panel or stated number, or a validation section, is named |
| 18 | Schema-valid | the entry validates against `scripts/dashboard/data.schema.json` |
| 19 | Build accepts | `python scripts/build_dashboard.py` accepts the entry (dark twin, `relation_to_published`, `jnwb.functions`) |
| 20 | Figures complete | light and dark figures with units, controls and uncertainty |
| 21 | Publishable | public data, or project owner ruled the result public (private empirical corpora remain withheld until ruled) |
| 22 | Cheap run | the receipt regenerates in under 10 min on one CPU core |
| 23 | Frozen functions | the functions used are in `artifacts/process/frozen_validated.json` |
| 24 | Limitations stated | the card names what the result does not show |

## Derived scores

H1 is the mean of non-null factors 1-7, with factor 8 included only when negative. H2 and H3 are the means of their
non-null factors. Card action, first match wins:

1. the card is on the dashboard: `exists` (update it when the council found new evidence);
2. H2 >= 0.6 and H3 >= 0.5: `card` from existing evidence;
3. H1 >= 0.6 and H3 >= 0.5: `card (build)`: a receipt or scorer is still to write;
4. H1 >= 0.6: `roadmap` row with its first target;
5. otherwise the unit stays in the inventory.

## Versions

- N24 (2026-11-08): draft. Freezes before the pilot council; a change after seeing pilot outputs is N24.1.
