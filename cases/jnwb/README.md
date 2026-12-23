# Case 2: jnwb dashboard cards (OCMA-N24)

Unit: one dashboard card or card candidate of jnwb (`github.com/hnxj/jnwb`, read at jnwb `92d118ea`; dashboard
https://hnxj.github.io/jnwb/). Question: what evidence each card carries, and which candidates earn a card.
Executor: `jnwb-critic` on a host with the empirical corpus; integration and pushes to jnwb by its maintainer.

| Item | Path |
|---|---|
| Ontology (24 factors, 3 hypothesis groups) | `cases/jnwb/glossary.md` (draft N24) |
| Live inventory | `cases/jnwb/inventory.md` (at jnwb `92d118ea`, 2026-11-12) |
| jnwb task plan | jnwb `artifacts/process/ocma_plan.md` |
| OCMA object schema | jnwb `artifacts/process/ocma.schema.json` |
| Card schema and build | jnwb `scripts/dashboard/data.schema.json`, `scripts/build_dashboard.py` |
| Rater prompt | `cases/jnwb/prompt.md` |
| Validator | `cases/jnwb/tools/validate.py` |
| Council outputs | `cases/jnwb/council/r1/` (one `work` round, 2026-11-14: `RESULT.md`; the rating council has not started) |

## Inventory

See `inventory.md` for the unit table at the current jnwb SHA. The older `5bfee7b0` listing is retired.

Difference from case 1: the unit is a card, not a paper, and three units (16-12) need the private empirical corpus,
so factor 21 holds them off the public dashboard until the project owner rules.
