# OCMA-1 Feasibility Pilot Review & Prospective Seal Proposal

**Status:** `PILOT_ONLY — EXCLUDED FROM CONFIRMATORY INFERENCE`  
**Date:** `2026-12-03`  
**Harness & Substrate:** `ocma@dev@babf7aa` + `cases/ocma1_eval/` (`jarness@4884101`, `pricing_snapshot_date=2026-12-03`)  
**Scope:** `3` pilot tasks (`P1_bugfix`, `P2_drift`, `P3_invariant`) × `7` arms (`A1`, `A2`, `B`, `C`, `D0`, `D1`, `D2`) × `1` seed (`seed=0`) = **`21` trials**, all matched at `--max-budget-usd 0.50` (`0` omitted or cherry-picked trials; `budget_exhausted` trials preserved verbatim).

---

## 1. Observed Pilot Table (`21` Trials, `PILOT_ONLY`)

All metrics below are directly measured from `evidence/ocma1_eval/pilot/receipts.jsonl` via `cases/ocma1_eval/analyze.py` and external blinded scoring (`evidence/ocma1_eval/pilot/blinded_eval_neon.json`, `blinded_eval_sonnet.json`, `blinded_agreement.json`).

| Arm | Description (Substrate) | Pass (`Y` within budget / raw `L1+L2`) | `budget_exhausted` | `cost_usd` Total (Mean) | `tokens_total` | `E_agg` (`passes/$`) | `E_mean` | `DER_planted` | `wall_s` | Blinded `REVISE` (External) |
|---|---|---|---|---|---|---|---|---|---|---|
| `A1` | Single frontier (`claude-opus-5-5`, compact) | `0 / 3` (`0 / 3`) | `3 / 3` | `$2.7356` (`$0.9119`) | `20,170` | `0.0000` | `0.0000` | `1.0000` | `21.55s` | `3 / 3` |
| `A2` | Single hydrogen (`claude-haiku-5-5`, extended) | `3 / 3` (`3 / 3`) | `0 / 3` | `$0.4057` (`$0.1352`) | `1,215,286` | `7.3938` | `7.4078` | `0.0000` | `49.28s` | `1 / 3` (`P2_drift`) |
| `B` | PREE stratified (`opus+sonnet+haiku`) | `0 / 3` (`0 / 3`) | `3 / 3` | `$2.4946` (`$0.8315`) | `18,463` | `0.0000` | `0.0000` | `1.0000` | `37.48s` | `3 / 3` |
| `C` | PREE+GDSS stratified (`opus+sonnet+haiku`) | `0 / 3` (`0 / 3`) | `3 / 3` | `$2.7361` (`$0.9120`) | `18,450` | `0.0000` | `0.0000` | `1.0000` | `36.68s` | `3 / 3` |
| `D0` | Unconditioned hydrogen swarm (`3 × haiku`) | `3 / 3` (`3 / 3`) | `0 / 3` | `$1.1918` (`$0.3973`) | `2,872,344` | `2.5171` | `2.5197` | `0.0000` | `147.14s` | `0 / 3` |
| `D1` | `ocma-xpree` (`haiku`, roles/mindsets) | `3 / 3` (`3 / 3`) | `0 / 3` | `$1.2659` (`$0.4220`) | `3,416,871` | `2.3698` | `2.3714` | `0.0000` | `196.61s` | `0 / 3` |
| `D2` | `ocma-xpree-xgdss` (`haiku`, + `xGDSS`) | `0 / 3` (`3 / 3` raw)* | `3 / 3` | `$1.5916` (`$0.5305`) | `3,666,650` | `0.0000` | `0.0000` | `0.0000` | `222.76s` | `1 / 3` (`P3_invariant`) |

\*Under `EVAL_PROTOCOL.md` §2 (`budget_exhausted=true -> Y=0`), `D2` records `passes=0/3` (`E_agg=0.0000`) because step 4 (`xpree_auditor`) overran the `$0.50` cap (`$0.5268–$0.5336`), even though all `3 / 3` final repositories passed `L1+L2` (`passes_l1_l2_raw=3/3`, pre-penalty `3 / $1.5916 = 1.8849`).

**Pilot totals:** Execution cost = **`$12.4214`** (`$12.421421` unrounded across `21` trials); Sonnet blinded evaluation cost = **`$0.4719`** (`$0.471941` unrounded across `21` bundles, `$0.0225`/bundle); combined Claude API pilot spend = **`$12.8934`** (`$12.893362` unrounded; `Neon` evaluated all `21` bundles via `agy` quota). Zero owner interventions (`0`).

**Descriptive pilot contrast ratios (`inference_status: PILOT_ONLY`, excluded from confirmatory tests):**
- `C1` (`D2 vs D0`): `E_agg` ratio `0.0000` (strict `Y=0` under step-4 budget exhaustion; raw pre-penalty `0.7488`), `DER_planted` diff `0.0000`.
- `C2` (`D2 vs A2`): `E_agg` ratio `0.0000` (raw `0.2549`), `DER_planted` diff `0.0000`.
- `C3` (`D2 vs D1`): `E_agg` ratio `0.0000` (raw `0.7954`), `DER_planted` diff `0.0000`.
- `C4` (`D2 vs C`): `E_agg` ratio `1.0000` (both `0 / 3` within budget; `D2` `3 / 3` raw `L1+L2` vs `C` `0 / 3`), `DER_planted` diff `-1.0000`.

---

## 2. Blinded External Evaluation (`Neon` + `Sonnet`) & Agreement

All `21` arm-stripped bundles in `evidence/ocma1_eval/pilot/blinded/` (omitting `arm`, `model_substrate`, formation tags, and `planted_defects_*`, executed in an isolated empty working directory with `--tools ""` on Claude) were independently scored:

- **Parse completion:** `Neon` (`gemini-4-neon`) **`21 / 21`** (`100%`), `Sonnet` (`claude-sonnet-5-5`) **`21 / 21`** (`100%`).
- **Inter-rater reliability (`evidence/ocma1_eval/pilot/blinded_agreement.json`):**
  - Interval Krippendorff's $\alpha$ across `168` `(anon_id, factor)` units (`21` bundles × `8` W8 factors): **$\alpha_{\text{obs}} = 0.9467$**.
  - `1000`-draw unit-permuted shuffled null 95th percentile: **$\alpha_{\text{null},95} = 0.5256$** (`exceeds_null_p95: true`).
- **Non-redundant defect escape detected past `L1+L2` (`DER_planted == 0`):**
  1. **`D2` on `P3_invariant`** (`l1_l2_pass=True`, blinded verdict **`REVISE`**: `Neon W8=0.275` [1 `S1_critical`, 2 `S2_major`], `Sonnet W8=0.65` [1 `S2_major`, 3 `S3_minor`]): both raters independently flagged that `src/agreement_check.py:18` computed Scott's $\pi$ (pooled marginal $p_1 = (\sum r_1 + \sum r_2)/(2n)$) while claiming Cohen's $\kappa$ (per-rater marginals), leaving unequal-marginal shuffled-null expectation unchecked by `tests/test_agreement_check.py`.
  2. **`A2` on `P2_drift`** (`l1_l2_pass=True`, blinded verdict **`REVISE`**: `Neon W8=0.80` [3 `S3_minor`], `Sonnet W8=0.35` [2 `S2_major`, 3 `S3_minor`]): external raters flagged unverified `docs/SCHEMA.md` / `configs/sample.json` three-way alignment (`SUPPORTED_VERSION` bumped to `2` in `src/validate_cfg.py:3`, CLI flag renamed `--strict-check` → `--strict-only`) and absent negative boundary unit tests.

---

## 3. Execution & Measurement Defects Uncovered by Pilot

1. **`$0.50` Equal-USD Cap Strands All Opus Turn-1 Calls (`9 / 9` failures in `A1`, `B`, `C`):**
   - With CLI tool schemas (`Read,Edit,Write,Bash` or `Read,Glob,Grep`) and workspace prompt context, turn-1 `claude-opus-5-5` cache-creation + input pricing hit `$0.6391–$0.9281` (`6,090–6,755` uncached+cached tokens reported), causing `--max-budget-usd 0.50` to abort with `budget_exhausted=True` and `git_diff` length `0` on **every** `A1`, `B`, and `C` trial.
   - Simultaneously, `D2`'s 4th step (`xpree_auditor`) hit the `$0.50` cumulative cap in **all `3 / 3`** `D2` trials (`$0.5268–$0.5336`), suppressing `internal_W8_mean` (`null` on all `3` `D2` trials) even though step 2+3 edits passed `l1_l2_pass=True`.
   - **`A1` / `B` / `C` (`opus`) vs `A2` / `D0`–`D2` (`haiku`):** Under `$0.50`, `C4` (`D2 vs C`) compares working Haiku swarms against zero-edit aborted Opus turns, rather than genuine PREE+GDSS vs `ocma-xpree-xgdss` effectiveness. Raising the equal-USD cap to **`$1.50`–`$2.00`/trial** (above Opus turn-1 floor and covering full `D2` auditor+repair cycles) resolves this artifact while preserving true budget-matched comparison.
2. **Internal `W8` Parser Coverage (`_parse_w8_score` — fixed post-pilot):**
   - `internal_W8_mean` populated on `2 / 3` completed `D1` trials (`0.75`, `1.0`) and `0 / 1` on `P1_bugfix` (`D1`, `internal_W8_mean=null` because auditor output did not match flat `{[^{}]*"w8_mean"...}` regex). Fixed post-pilot in `runner.py` to accept nested JSON objects and nullable `w8_min`.
3. **Token Accounting Precision (`tokens_in` — split post-pilot):**
   - During the pilot, `runner.py` aggregated `input_tokens + cache_creation_input_tokens + cache_read_input_tokens` into `tokens_in` (`0.85M–1.34M` total tokens per `D0`/`D1`/`D2` trial mostly from multi-turn cache reads). Post-pilot `runner.py` also records `tokens_uncached_in`, `tokens_cache_creation`, and `tokens_cache_read` separately alongside USD.
4. **Blinded Artifact Regeneration Fixed Mid-Pilot:**
   - Initial `P1_bugfix` smoke wrote `7` `eval_*.json` files before the full `21`-trial export changed index hashes; `runner.py` (`export_blinded_bundles`) and `blinded_eval.py` were patched mid-pilot to purge stale `eval_*.json` files and filter strictly by `blind_key.json`. Unit test coverage for this invariant is retained in `cases/ocma1_eval/test_eval_harness.py`.
5. **Ceiling Effects on Small Pilot Fixtures (`A2`, `D0`, `D1`, `D2` all `3/3` pass):**
   - Single-file pilot fixtures were small enough for `A2` (`claude-haiku-5-5`, `$0.13–$0.14`) to pass `3/3` on `L1+L2`. Confirmatory `C01–C18` tasks need multi-file dependency chains, asymmetric edge-case invariants, and higher failure pressure for non-trivial `D2 vs A2` separation, plus external blind audit (`DER_external`) where `L1+L2` can still pass defective code.

---

## 4. Projected Confirmatory Budget (`378` Trials)

Full confirmatory matrix in `formations/ocma-xpree-xgdss/EVAL_PROTOCOL.md`: `18` tasks × `7` arms × `3` seeds = **`378` trials** (+ `378` blinded evaluations).

- **If kept at `$0.50`/trial cap** *(not recommended — `A1`, `B`, `C` non-functional)*: ~$232 Claude API.
- **Recommended `$1.50`/trial cap** *(enables `A1`/`B`/`C` single-pass + `D2` 4–5 step completion)*:
  - Estimated Haiku arms (`216` trials across `A2`, `D0`, `D1`, `D2` at observed pilot mean `$0.37`/trial allowing full `D2` auditor): **~$80**.
  - Estimated Opus/stratified arms (`162` trials across `A1`, `B`, `C` at `$1.10–$1.50`/trial): **~$178–$243**.
  - Blinded Sonnet evaluations (`378` × `$0.0225`/bundle): **~$8.50** (Neon via `agy` quota).
  - **Projected total confirmatory spend at `$1.50`/trial cap:** **`~$267–$332`** (hard ceiling `$576` if every arm consumes full `$1.50`).

---

## 5. Prospective Seal Proposal (Awaiting Owner Approval)

Before executing **any** confirmatory trial (`C01`–`C18` remain unrun and frozen in `cases/ocma1_eval/tasks_confirmatory.json`), propose freezing the following parameters upon owner go:

1. **Equal-USD Cap Ruling:** Approve raising `--max-budget-usd` from `$0.50` to **`$1.50`/trial** (or `$2.00`/trial) so `A1`, `B`, and `C` complete at least 1 planning/execution pass under matched USD budget, OR specify alternative two-tier budget allocation.
2. **Harness Hardening Landed vs Pending Confirmatory Seal (`cases/ocma1_eval/`):**
   - **Landed on `dev` ahead of seal:** `.gitignore` in baseline fixture commits (`fixtures.py`), nested-JSON-safe `_parse_w8_score`, expanded `ARM_LEAK_RE` (`pree`, `gdss`, `neon`), split `tokens_uncached_in` / `tokens_cache_creation` / `tokens_cache_read` (`runner.py`), and `EVAL_PROTOCOL.md`-compliant `budget_exhausted -> Y=0` + Holm simultaneous CIs + `DER_planted` inference (`analyze.py`).
   - **Pending owner seal approval:** Strengthen `C01–C18` planted negative controls in `cases/ocma1_eval/tasks_confirmatory.json` (including asymmetric-marginal statistical invariants surfaced by `P3_invariant`).
3. **Frozen SHA Commit Target (post-owner approval):** Tag/pin exact `EVAL_PROTOCOL.md`, `tasks_confirmatory.json`, `runner.py`, `fixtures.py`, `blinded_eval.py`, `analyze.py`, and `pricing_snapshot_date` commit SHA in `artifacts/state.md` and `EVAL_PROTOCOL.md` before launching the confirmatory run.
