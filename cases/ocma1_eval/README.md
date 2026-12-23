# OCMA-1 Comparative Evaluation Harness (`cases/ocma1_eval`)

Reproducible execution, blinding, and statistical analysis harness for [EVAL_PROTOCOL.md](../../formations/ocma-xpree-xgdss/EVAL_PROTOCOL.md).

## Pricing Snapshot (`2026-12-03`, CLI list pricing)

- `claude-opus-5-5`: `$15.00 / 1M` input, `$75.00 / 1M` output (SDK `total_cost_usd` reported verbatim).
- `claude-sonnet-5-5`: `$3.00 / 1M` input, `$15.00 / 1M` output.
- `claude-haiku-5-5`: `$1.00 / 1M` input, `$5.00 / 1M` output.
- Equal monetary trial cap (`--max-budget-usd`): `$0.50` per pilot trial across all 7 arms (`A1`, `A2`, `B`, `C`, `D0`, `D1`, `D2`). Trials execute with `--setting-sources local --disable-slash-commands` so per-trial context is strictly arm-controlled rather than contaminated by ambient user-global hooks/skills.

## Disjoint Task Inventory

- `tasks_pilot.json`: `3` pilot tasks (`P1_bugfix`, `P2_drift`, `P3_invariant`), excluded from confirmatory inference.
- `tasks_confirmatory.json`: `18` frozen confirmatory tasks (`C01`–`C18`, `6` per stratum), status `SEALED (c4d6198c); confirmatory runs (A2, D0, D2, C, B) completed` (see `evidence/ocma1_eval/confirmatory_report_2026-12-03.md` for `A2` vs `C` substrate confounding and substrate-matched `D2` vs `A2` `0.139x` cost ratio).

## Commands

Run from OCMA repository root:

```bash
python -B -m pytest -q -p no:cacheprovider cases/ocma1_eval/
python -B cases/ocma1_eval/runner.py --phase pilot --max-budget-usd 0.50 --out-dir "$(mktemp -d)"
python -B cases/ocma1_eval/analyze.py --receipts evidence/ocma1_eval/pilot/receipts.jsonl
```

`runner.py` makes paid model calls. Always give `--out-dir`: its default is the archived `evidence/ocma1_eval/pilot_v2/`, where it would append to the receipts and rewrite the blinded bundles.
