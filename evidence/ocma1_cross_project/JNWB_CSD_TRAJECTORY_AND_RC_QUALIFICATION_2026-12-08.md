# JNWB `0.2.20` CSD Correction Trajectory, `push_guard` Root Cause & RC Qualification (`2026-12-08`)

- **Source:** `HNXJ/jnwb@dev` (`e1bd91a9` -> `7032dc38` RC -> `358117e7` blocker fixpoint receipt)
- **Target:** `HNXJ/ocma@dev` (`OCMA-1` natural `PREE+GDSS` evidence)
- **Owner Holds Preserved:** `origin/main` remains at `40612106` (`v0.2.19`); `v0.2.20` tag, TestPyPI, PyPI, and GitHub Release remain owner-reserved (`20-15`, `AUTONOMY: none`).

---

## 1. `18-14` (`evoked_csd_sink`) Option A CSD Trajectory & 4 Closure Qualifications

- **Ruling (`artifacts/rulings/2026-12-08.md`):** The project owner authorized **Option A**: `C1+C2+C3` (`edge_policy="interior"`, `baseline_mode="per_contact"`, `onset_earliest_ms=10.0`) as the corrected default in `jnwb/laminar_curation.py`, preserving explicit legacy reproduction (`edge_policy="repeat"`, `baseline_mode="pooled"`, `onset_earliest_ms=25.0`), documented under `[results change: deterministic]` (`CHANGELOG.md`, `docs/numerical_changes.md`).
- **Four closure qualifications verified (`artifacts/evidence/0.2.20/csd_corrections_receipt.md`, `89ee5644`, `n=50` probes/cell, `32` contacts, `100 um`, `1000 Hz`):**
  1. **Standardized sink strength vs absolute physical CSD magnitude:** `evoked_csd_sink` separates standardized `strongest_z` / `strongest_csd_magnitude` from `peak_csd_contact` / `peak_csd_magnitude` / `peak_csd_position_um` (`ERP_unit / m^2`). On a heteroscedastic magnitude-vs-SNR separation control (quiet sink at `z=10`, larger noisy sink at `z=20`), `strongest_contact` selects `10` (`strongest_z=14.78`, `strongest_csd_magnitude=2.47e+07`) while `peak_csd_contact` selects `20` (`peak_csd_magnitude=5.43e+08`).
  2. **Global `SNR=0` null false acceptance (preserved negative result):** Across `50` null probes (`SeedSequence(18141)`), `C1+C2+C3` cuts `5x` edge-noise false-accept on edges (`0,1,30,31`) from `42/50` (`0.84`) to `3/50` (`0.06`, `[0.01, 0.17]`) under white noise and `31/50` to `0/50` (`[0.00, 0.07]`) under `40 Hz` low-pass LFP-like noise. However, because `min_sink_z=3.0` and `onset_z=3.0` are unadjusted per-contact thresholds, **global** `SNR=0` false acceptance remains `50/50` (`strongest_contact`, white) and `49/50` / `50/50` (`40 Hz` LP). Preserved explicitly in `docs/common_mistakes.md`, docstring, and receipt.
  3. **Boundary ramp + `5x` edge noise + planted interior sink (`SeedSequence(18142)`):** Recovery `<= 100 um` rises from `0/50` (`0.00`, `[0.00, 0.07]`, med err `1300.0 um`) to `42/50` (`0.84`, `[0.71, 0.93]`, med err `50.0 um`); false edge strongest drops `29/50 -> 1/50`.
  4. **Floor censoring separated from residual onset bias (`SeedSequence(18143)`):** At `t0=15 ms`, floor-bound rate drops `13/50 (0.26) -> 0/50 (0.00)` and at `t0=20 ms` `2/50 -> 0/50`, isolating the `+9.0` to `+11.0 ms` (`IQR ~4–5 ms`) uncensored threshold-crossing lag.

---

## 2. `18-15` Real-Data CSD vs MUAe Attribution (`Omission` Firewall)

- **Preregistered Methodology Preserved:** `artifacts/evidence/0.2.20/csd_muae_attribution_spec.md` defines the ablation comparing `C1` (`edge_policy="interior"`), `C2` (`baseline_mode="per_contact"`), `C3` (`onset_earliest_ms=10.0`), matched MUAe onset floor, and peak-amplitude localization, with a negative-result rule preserving any residual disagreement above `200 um` (`AGREE_UM`).
- **Empirical Quantities Withheld:** Because `18-15` and `15-11` were executed on unpublished `Omission` recordings, all empirical probe counts, `um` divergences, `p`-values, and stratum tables are withheld from public `OCMA` records under the `Omission` empirical firewall (`2026-12-08`).

---

## 3. `scripts/push_guard.py` Timing Root-Cause Analysis & Fix

- **Contention observation:** Under host CPU oversubscription (`load average 92.43–107.29` on 24 threads), `tests/test_push_guard.py:554` (`CD_CHAIN_1_MB`, `best of 3 < 1.5 s`) measured `2.55 s` (`1 failed` in `jnwb_suite.sh`). Controlled idle reproduction (`load 1.81`) passed in `1.08 s` (`~0.36 s` per call).
- **Root-cause fix (`e1bd91a9`, zero security weakening):** Hoisted `os.path.expanduser("~")` once per `_run()`, added zero-false-negative substring pre-checks (`"GIT_"`, `"$"`, `"eval"`, `"g"`/`"G"`), and fast-pathed single-base `cd` in `_settle()`.
- **Verified speedup:** `CD_CHAIN_1_MB` dropped `1.08 s -> 0.33 s` total for 3 calls (`~0.11 s` per call, `3.27x` idle speedup); `tests/test_push_guard.py`: `231 passed, 1 skipped` (Windows-only MSYS test skipped on Linux).

---

## 4. Independent Critic Catches & `0.2.20` RC Local Qualification

- **Pre-Release Critic (`8e42296a` `REJECT` -> `1a6cfff1` `ACCEPT`):** Caught host-load contamination in `performance_report_0.2.20`, `18 -> 26` frozen functions, and Family 1 vs Family 2 `18-14` edge-false-accept citation; resolved with uncontended `B01–B09` restoration and 1:1 receipt sync.
- **A6 Closure Critic (`7c37ca7f` `REJECT` at `1cb4368b`/`47ac3ea2` -> `ACCEPT` at `7032dc38`):** Caught 5 receipt/calibration currency failures after bumping `0.2.19 -> 0.2.20` (`curation_calibration_0.2.14`, `vflip2_separation_0.2.14`, `pooled_laminar_contrast_0.2.18` `declared_version`, `vflip2_recovery`/`vflip2_nuisance` `jnwb` digest), `release_plan.json` still holding `0.2.20`, dirty `peak_memory.json`, pre-`0.2.20` headers on `csd_*` / `vflip2_physiology_receipt.json`, and `docs/10_operation_specifications.md:132` (`4.0 -> 22.8002`). All refreshed and verified at `7032dc38` (`VERDICT: ACCEPT`).
- **Local Qualification at `7032dc38` / `358117e7`:**
  - `scripts/jnwb_suite.sh`: **`11,771 passed, 103 skipped, 31 xfailed, 36 subtests passed, 0 failed` (`272.07 s`)**.
  - `JNWB_SKIP_CI_CHECK=1 python scripts/release_gate.py`: **exit `0`** (`STEP 0a..8` + `STEP 1` **`11,900 passed, 103 skipped, 31 xfailed, 36 subtests passed` in `510.64 s`**, `measure_peak_memory.py` `293.4 MiB <= 505.875 MiB`; clean sdist/wheel build, `twine check`, isolated wheel install, `smoke_installed.py`, and all 6 tutorials PASS).
  - `_temp_prerelease_0220` retired cleanly; `HNXJ/jnwb@dev` pushed at `358117e7`.
