# Public OpenScope (`DANDI 000253`) Validation with `JNWB` (`2026-12-09`)

- **Scope:** Strictly read-only validation against public Allen Institute OpenScope Global/Local Oddball data (`DANDI:000253`, Westerberg et al. 2024 / `PMC11741236`) using `jnwb` (`0.2.20` RC, `dev@96beafda`). Reproducible runner: `tools/validate_openscope_jnwb.py`; receipt: `evidence/ocma1_cross_project/openscope_jnwb_validation_2026-12-09.json`. Zero private `Omission` data or empirical findings are used.

## 1. Verified Public OpenScope Showcases (`openscope_glo.json`)

1. **`glo_s1_responsive` (`verified`):** Across `20` tested mouse visual area × contrast cells (`exact_sign_flip`, Benjamini–Hochberg `q < 0.05`, `10,000` bootstrap draws), `0/20` pass (`min p = 0.090`, `min q = 0.81`; drift contrast `D` comparable in magnitude), reproduced independently across `288/297` checks.
2. **`glo_s2v2` (`verified`):** Nested CV linear SVM decoding of `main 2` vs. `sequenced` context after linear block-position residualization yields `0/6` areas above majority baseline (`min q = 0.18`, `AUC 0.46–0.63`, `0/11` fields differing `> 1e-6` on independent rerun).
3. **`glo_lfp_clock` (`verified`):** Spike-triggered LFP trough lag catches a constant `-10.03` / `-10.20 ms` LFP-vs.-spike clock offset on `sub-649323_ses-1232959154_probe-1` (reproduced at `-9.73` / `-9.76 ms`), vs. `-0.26` / `-0.33 ms` (`<= 1` sample at `1250 Hz`) on `sub-632485_ses-1203581890_probe-1`.

## 2. Live `JNWB` (`0.2.20`, `96beafda`) `evoked_csd_sink` & `vflip2` Validation on `sub-649323_ses-1232959154_probe-1`

- **Data & Geometry:** `20` contiguous cortical channels spanning `VISpm1` (`3120 um`) to `VISpm6b` (`2360 um`) at uniform `pitch_um = 40.0 um` (`VISpm4` at indices `9–10`, depth `360–400 um` below `VISpm1`); `n = 500` valid grating epochs (`[-200, +300] ms`, `1250 Hz`, `erp_peak_abs_uV = 77.97 uV`) aligned via the documented `30,000 Hz` sample-count clock + `3.5661 s` offset.
- **CSD (`evoked_csd_sink` Legacy vs. Option A `C1+C2+C3`):**
  - **Earliest & physical peak sink:** Both `legacy` (`repeat`, `pooled`, `25.0 ms`) and `Option A` (`interior`, `per_contact`, `10.0 ms`) localize `earliest_position_um` and `peak_csd_position_um` to contact `4` (`160 um`, `VISpm2/3`, physical magnitude `5.214e9`), `200–240 um` superficial to anatomical `VISpm4`, with onsets `25.6 ms` (`legacy`) and `28.0 ms` (`Option A`; subject to the documented `~10 ms` `glo_lfp_clock` offset).
  - **Standardized-vs.-physical separation (`C2`):** `strongest_position_um` (standardized z-score peak) shifts from contact `4` (`160 um`, `z = 31.03`) under `legacy` to contact `15` (`600 um`, `VISpm5`, `z = 48.97`, physical magnitude `4.584e9`) under `Option A` due to lower baseline SD at contact `15`—directly illustrating on public data why `Option A` must separate standardized sink strength from physical CSD magnitude.
- **`vflip2` (`1–150 Hz` Welch PSD, `contact_spacing_um = 40.0`):** `accepted = False`, `orientation = None`, `omega = None`, `motif_quality = None` (negative/null spectrolaminar detection on this single `VISpm` session, consistent with `vflip2`'s non-universal performance on prior negative controls).
