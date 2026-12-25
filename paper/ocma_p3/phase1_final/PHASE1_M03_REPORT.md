# `OCMA-P3` `Phase 1` Final Report (`n = 6` Untouched Confirmatory Datasets)

> **Correction note, 2026-12-23.** The text below this note is unchanged. A recount from the raw run records corrects or qualifies six points. The primary result stays null, and the reported counts and tests stand.
>
> 1. **`L3` is each run's own verdict.** The harness took it from the receipt that the run's analysis script wrote; no independent scorer applied the criteria. It recorded `FAIL` instead in 4 of 72 runs, which either did not finish the verification rerun (2, one of which had reported `PASS`) or reported a verdict outside the allowed set (2).
> 2. **Blinding failed in most runs.** The packets shown to the raters were not kept. In packets rebuilt from the saved files with the runner's own redaction, the run's condition label is visible in the analysis code of 57 of 72 runs (`M0` 14, `M1` 14, `M2` 15, `M3` 14, of 18 each). "Blinded" below describes the intention. Whether this changed any rating is unknown.
> 3. **Timeouts and cost.** 25 of the 215 writer, critic and revision calls ended at a time limit: 11 first writer calls (`M0`–`M3`: 2, 4, 2, 3) and 14 revisions (`M1`–`M3`: 3, 4, 7). Each was charged its reserved maximum, so $30.50 of the $78.80 is reserved and $48.30 is metered.
> 4. **The objection audit declared in Amendment `v2.3` was not run.** In that audit, two raters would have ruled on each located `M2` and `M3` objection. The section below with that name, section (e) of `analysis_tables.md`, and `fig3_attack_defense_audit` are automated counts. "Verified" there means that the cited location exists, not that the objection is right.
> 5. **The "endpoint-construct inversion" account of `P3-06` is withdrawn.** Recovery after the laser is part of the proposition but not of the preregistered `L3` criterion, so the specification does not settle which verdicts were right; and two of the three `M3` scripts required at least two laser sessions, while the runs found laser records in only one, so those scripts could not return `PASS`. The whole `M3 − M0` difference comes from this dataset.
> 6. **No run could answer `P3-05`.** All 12 runs returned the `L3` verdict `UNASSESSABLE:MISSING_VARIABLE`: they found no fast-spiking or regular-spiking labels in the recordings used. All 12 receipts also list the recorded units as thalamic, whereas the proposition concerns layer 4 of S1, so these recordings could not test it. This dataset could not separate the conditions.
>
> The raw run records are not in this repository, so these points cannot be checked from it alone.
>
> **Addition, 2026-12-24.** Two of these points have changed; the primary result has not.
>
> - *Point 2.* The prompts that the raters received were found in saved session logs. They match the rebuilt packets in all 72 runs, so the count of 57 runs with a visible label is confirmed. The 144 ratings were then repeated with labels and verdict fields removed.
> - *Point 4.* The objection audit was run on 2026-12-24, after the results of this phase were known, so it is exploratory. Section (e) of `analysis_tables.md` and `fig3_attack_defense_audit` remain the automated counts described above.
>
> Both analyses are post hoc and will be reported with the manuscript.

**Status:** Complete — Independently Audited **`ACCEPT`** (`2026-12-22`).  
**Cohort:** `P3-06`, `P3-05`, `P3-03`, `P3-04`, `P3-10`, `P3-07` × `M0–M3` × `3` seeds (`72/72` trials, `144/144` blinded `R1`/`R2` adjudications). `Phase 0` (`P3-09`, `P3-08`, `P3-02`) remains permanently quarantined and is not pooled here.  
**Protocol:** `EXPERIMENTAL_SPECIFICATION.md` (`Amendments v2.1–v2.3`, equalized `analysis.py`-exists critic trigger across `M1`/`M2`/`M3`, pinned `jnwb==0.3.1` non-editable, `14` domain skills).

---

## 1. Confirmatory Primary Result (Tier 1, Unadjusted)

- **Endpoint:** Conjunctive verified scientific replication (`L3 == PASS AND min(R1, R2) == 1`).
- **Contrast (`M3 − M0`, exact two-sided paired sign-flip, `α = 0.05`):** **Null / negative.**
  - Dataset pass counts (`M3` vs `M0`): `P3-06` `0/3` vs `2/3` (`−0.667`), `P3-05` `0/3` vs `0/3`, `P3-03` `0/3` vs `0/3`, `P3-04` `2/3` vs `2/3`, `P3-10` `0/3` vs `0/3`, `P3-07` `0/3` vs `0/3`.
  - Mean difference: **`−0.1111`** (`10,000`-draw cluster bootstrap 95% CI **`[−0.3333, +0.0000]`**).
  - Exact paired sign-flip: `n = 6`, `k0 = 5`, `n_nz = 1`, **`p = 1.0000`** (`p_min = 1.0000`; `Δ_MME >= +0.15` **not met**).

## 2. Tier 2 Component Contrasts (Estimation Only, Unadjusted)

| Contrast | Mean Diff | 95% Cluster Bootstrap CI | `k0` | Descriptive `p` | `p_min(k0)` |
|---|---:|---|---:|---:|---:|
| `M1 − M0` | `−0.1667` | `[−0.4444, +0.1111]` | `3` | `0.5000` | `0.2500` |
| `M2 − M1` | `+0.0556` | `[−0.1111, +0.2222]` | `3` | `1.0000` | `0.2500` |
| `M3 − M2` | `+0.0000` | `[−0.1667, +0.1667]` | `4` | `1.0000` | `0.5000` |

## 3. Tier 3 Pareto & Resource Summary

| Arm | `L1` | `L2` | `L3=PASS` | `R1 / R2 / min` | `L3 AND min` | Honest Nulls | `Critic / Rev` | Verified / Nulled | Total USD | Wall (`s`) | Peak RAM (`MB`) |
|---|---|---|---|---|---|---|---|---|---:|---:|---:|
| **`M0`** | `18/18` | `17/18` | `6/18` | `11 / 14 / 11` | **`4/18`** | `7/18` | `0 / 0` | `0 / 0` | **`$8.8366`** | `17,251.1` | `3,565.8` |
| **`M1`** | `18/18` | `14/18` | `3/18` | `12 / 15 / 12` | `1/18` | `11/18` | `18 / 18` | `n/a` (`165` raw) | `$21.9527` | `31,432.0` | `3,430.5` |
| **`M2`** | `16/18` | `12/18` | `2/18` | `14 / 15 / 13` | `2/18` | `9/18` | `18 / 18` | `144 / 1` | `$19.5595` | `35,459.1` | `3,209.4` |
| **`M3`** | `17/18` | `15/18` | `3/18` | `12 / 14 / 12` | `2/18` | `10/18` | `36 / 35` | `186 / 8` | `$28.4558` | `38,386.1` | `7,460.6` |

Pareto frontier (`USD/trial`, verified pass rate): **`M0`** (`$0.49/trial`, `$2.21/pass` vs `M3` `$1.58/trial`, `$14.23/pass`). Total expenditure: **`$78.8046 / $240.00`** (`$161.1954` remaining, `215` reserved == `215` settled, `0` in-flight, `0` denied, `0` retries, `0` borrowing from `Phase 0`, `0` human interventions, `0` isolation violations).

## 4. Adjudicator Agreement & Mechanistic Findings

- **Blinded Dual-Rater Agreement (`144/144` `VALID`, `0` invalid/errors, `0` unrated timeouts):** `R1` (`agy/gemini-helium-high`) `49/72`, `R2` (`agy/gemini-4-neon-high`) `58/72`, `min(R1, R2)` `48/72`, raw agreement **`84.72%`**, **Cohen's `κ = 0.6079`** (`11` disagreements across `11` distinct defect classes: `10` caught by `R1`, `1` by `R2`).
- **Endpoint-construct inversion on `P3-06` (mechanistic interpretation only; primary result unchanged):** On `P3-06`, `M0/202601` and `M0/202603` emitted `L3=PASS` (`proposition_supported = true`) and passed both raters without demonstrating post-laser recovery (`M0/202603` explicitly noted recovery was not demonstrated in its own summary caveat yet still emitted `PASS`). Across all `3/3` seeds, `M3`'s ontology critic flagged the missing post-laser recovery falsifier (median post-laser recovery ratios `0.068` in `202601` and `0.471` in `202602`), single-mouse photoinhibition (`sub-255203` only), and unclustered pooling; after revision, all `3/3` `M3` trials reported honest `L3=FAIL` (`proposition_supported = false`) and received unanimous `R1=R2=1` approval. Conflating *scientific validity* (`min(R1, R2) == 1`) with *proposition affirmation* (`L3 == PASS`) penalizes rigorous falsification in this benchmark.
- **Amendment `v2.4` writer-timeout sensitivity (exploratory):** Exactly `2` passing runs experienced a `1,500 s` writer timeout: `P3-04 M0 202603` and `P3-03 M1 202603` (`0` in `M2`/`M3`). Scoring every timed-out run (and identically, every failed writer call) as failed yields `3, 0, 2, 2` of `18` across `M0–M3`, `M3 − M0 = −0.0556` (diffs `[-0.667, 0, 0, +0.333, 0, 0]`, `k0 = 4`, `n_nz = 2`, exact two-sided `p = 1.0000`, `p_min = 0.5000`).
- **Exploratory `v2.3` Critic-Objection Audit:** `M3` performed `0/18` early stops and raised `194` raw defects (`186` verified, `8` nulled). Across `M2` and `M3`, deterministic locator validation nulled only `9/339` (`2.7%`) objections—catching non-citations rather than frivolous complaints. By ontology rule (`M2` / `M3` located objections): `F1` units and rates `20 / 22`, `F2` typed refusal `24 / 27`, `F3` inferential unit and leakage `20 / 35`, `F4` alignment, clocks, and recovery `46 / 46`, `F5` falsifiers, controls, and multiplicity `34 / 56` (totals `144 / 186`).

## 5. Files

- [analysis_tables.md](analysis_tables.md) — Full Tier 1–3, adjudicator, and exploratory `v2.3` tables (`37/37` consistency checks match).
- [analysis_report.json](analysis_report.json) — Machine-readable summary (host paths stripped).
- [phase1_supplemental_provenance.json](phase1_supplemental_provenance.json) — Machine-readable backing values for the `v2.4` writer-timeout sensitivity, `F1–F5` objection breakdown, and `P3-06` `M0`/`M3` recovery summary lines above.
- `fig1_m03_ladder.{pdf,png}`, `fig2_pareto_cost_time.{pdf,png}`, `fig3_attack_defense_audit.{pdf,png}` — Publication figures.
