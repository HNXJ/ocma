# Contributing

OCMA welcomes contributions from researchers, research software engineers, and autonomous agents.

- **Standalone harness:** [method/public_harness.md](method/public_harness.md)
- **Repository rules & gates:** [artifacts/agents.md](artifacts/agents.md)

## Workflow

1. **Claim one bounded task** with a clear closing check.
2. **Keep frozen baselines frozen** (glossaries, signed criteria, council outputs, historical results). Extend an ontology by creating a new version.
3. **Preserve provenance.** Every number cites its source file or receipt; bug fixes include a regression test.
4. **Submit reviewable changes** on a temporary branch (`_temp_<name>`) with small commits and verification output.
5. **Independent review** is required before integration into `dev`; `main` pushes and releases remain with the maintainer (`HNXJ`).
