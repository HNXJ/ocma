# OCMA-3 Q24 v1 Saturation Audit (2026-12-04)

- **Observed `A2` pass rate:** `48/48` (`1.0000`) across `24` `Q24 v1` tasks.

## 1. Why `A2` Solved Every `Q24 v1` Task

| Metric | Observed Value | Interpretation |
|---|---:|---|
| Prompts naming exact `src/*.py` file | `24/24` | Eliminates fault localization search |
| Prompts naming exact target symbol | `24/24` | Eliminates causal diagnosis across call sites |
| Prompts prescribing explicit rule/condition | `18/24` | Converts specification reasoning into transcription |
| Tasks with `docs/` spec/contract artifacts | `1/24` | Only `1/24` task (`Q21`) includes a `docs/` artifact |
| Mean baseline `src/*.py` lines/task | `14.5` | Tiny local context fits in one skim |
| `reference_patch` editing `>= 2` `src/` modules | `18/24` | `18/24` edit `>= 2` `src/` modules (`0/24` touch `tests/`) |
| `A2` editing `<= 1` `src/` file vs `>= 2` `src/` files | `11/48` vs `37/48` | `A2` edits `>= 2` `src/` files in `37/48` trials without difficulty |
| `A2` mean `src/` vs `tests/` changed lines | `37.52` vs `41.77` | Total mean/median/max `79.5`/`75.0`/`161` |
| Visible checks sharing symbol/exception with frozen | `24/24` | Contract boundary is locally obvious |

## 2. Structural Difficulty Proxies in `Q24 v1`

| Structural Proxy | Q24 v1 Tasks |
|---|---:|
| `prompts_without_exact_src_file` | 0/24 |
| `prompts_without_exact_symbol` | 0/24 |
| `prompts_without_explicit_rule` | 6/24 |
| `tasks_with_docs_artifacts` | 1/24 |
| `reference_patch_multifile_src` | 18/24 |
| `naive_local_fix_traps_defined` | 0/24 |
