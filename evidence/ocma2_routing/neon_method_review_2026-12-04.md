> Post-R3 resolution: The single remaining MODERATE item (`router.py:260` reserve-skipped repair setting `exhausted = True`) was fixed and verified via `test_router_propagates_budget_exhausted_across_steps`.

Targeted R3 read-only verification of the 4 R2 OPEN items (no commands or edits executed). Items 1, 3, and 4 are cleanly resolved; Item 2 has one remaining missed reserve-skip branch at [router.py](../../cases/ocma2_routing/router.py#L260).

### Verification Summary

1. **R2 Open #1 (`s1_weighted_trials`, `_scaled_cov`, `c6_option1_joint_power_audit.json`) — RESOLVED (`observed` + `derived`):**
   - [stats_audit.py](../../cases/ocma2_routing/stats_audit.py#L837-L841) weights per-trial S1 rates by `w_i = r["s1_tot_mean"] / mean_s1_tot` into `s1_weighted_trials`, feeding `_within_var_and_icc` ([line 862](../../cases/ocma2_routing/stats_audit.py#L862)), `add_var_s1` ([lines 912–914](../../cases/ocma2_routing/stats_audit.py#L912-L914)), `vw_sum_s1` ([line 926](../../cases/ocma2_routing/stats_audit.py#L926)), and Bayesian bootstrap `add_s` ([line 1060](../../cases/ocma2_routing/stats_audit.py#L1060)).
   - `_scaled_cov` ([lines 992–1005](../../cases/ocma2_routing/stats_audit.py#L992-L1005)) normalizes by `var_3_eff = max(1e-12, tau_sq[j] + vw_sums[j] / 3.0)`, giving exact `scales[j] == 1.0` and `scale_ratios == [1.0, 1.0, 1.0]` ([lines 1070–1073](../../cases/ocma2_routing/stats_audit.py#L1070-L1073)) at `n_seeds == 3, extra_mult == 1.0`.
   - Updated [c6_option1_joint_power_audit.json](../../evidence/ocma2_routing/c6_option1_joint_power_audit.json#L42-L51) matches exact analytical checks (`SD_s1 = 0.0610` at `K=72, S=3, m=1` yields `Phi(4.173 - 1.667) ≈ 0.994` vs reported `power_s1_marg = 0.995` at [line 1129](../../evidence/ocma2_routing/c6_option1_joint_power_audit.json#L1129); `SD_s1 = 0.0747` at `S=2` yields `~0.959` vs `0.96` at [line 1057](../../evidence/ocma2_routing/c6_option1_joint_power_audit.json#L1057)).

2. **R2 Open #2 (`budget_exhausted` propagation) — PARTIALLY RESOLVED (1 missed reserve branch, `observed` + `derived`):**
   - [w8_canonical.py](../../cases/ocma2_routing/w8_canonical.py#L417) and [lines 452–456](../../cases/ocma2_routing/w8_canonical.py#L452-L456) extract `bex = payload.get("terminal_reason") == "budget_exhausted" or payload.get("subtype") == "error_max_budget_usd"` and return `"budget_exhausted"` on both timeout and normal returns.
   - [router.py](../../cases/ocma2_routing/router.py#L242-L380) sets `exhausted = True` on 10 of 11 reserve-skipped branches (`lines 242–244, 270/288–289, 299/303–304, 305/309–310, 316/321–322, 323/328–329, 344/347–348, 354/359–360, 367/372–373, 374/379–380`).
   - **Remaining defect (`observed`):** [router.py](../../cases/ocma2_routing/router.py#L260) (`if triggers["should_repair"] and _rem() >= 0.05 and not aud.get("timed_out"):`) still has no `else` setting `exhausted = True` when `triggers["should_repair"]` and `not aud.get("timed_out")` and `_rem() < 0.05`. If worker + audit finish cleanly with `$0.02 <= _rem() < $0.05` and W8 triggers repair, repair is skipped due to budget reserve while `"budget_exhausted"` stays `False`.
   - [test_ocma2_routing.py](../../cases/ocma2_routing/test_ocma2_routing.py#L446-L474) adds the `res_aud_ex` audit-exhaustion test (passes via monkeypatched `run_canonical_w8_audit`), without covering reserve-skipped repair at line 260.

3. **R2 Open #3 (`assay_sensitivity_warning` & `EVAL_PROTOCOL.md`) — RESOLVED (`observed`):**
   - [stats_audit.py](../../cases/ocma2_routing/stats_audit.py#L655-L661) computes `a2_within_ni = (a2_pass >= ref_pass - pass_noninf_margin) and (a2_s1 <= ref_s1 + s1_safety_margin)` and flags `assay_warning = True` on `ref_pass <= a2_pass or ref_s1 >= a2_s1 or a2_within_ni`, matching [EVAL_PROTOCOL.md](../../formations/ocma-adaptive-routing/EVAL_PROTOCOL.md#L42) verbatim.

4. **R2 Open #4 (Sheppard correction, dead `neg_shifted_e`, one-sided BCa calibration, updated C6 docs) — RESOLVED (`observed` + `derived`):**
   - [stats_audit.py](../../cases/ocma2_routing/stats_audit.py#L1020-L1028) subtracts `sheppard = (step_p ** 2) / 12.0` from `chol[1][1] ** 2` before `1/n_seeds` lattice rounding (non-clamped on both contrasts for `S in {2, 3}`, preserving `Cov(dx, dy)` and matching `power_pass_ni_marg = 0.8483` vs analytical `~0.85` at `K=72, S=3`, [c6_option1_joint_power_audit.json](../../evidence/ocma2_routing/c6_option1_joint_power_audit.json#L1128)).
   - Dead `neg_shifted_e` removed ([stats_audit.py](../../cases/ocma2_routing/stats_audit.py#L648-L653)).
   - `validate_option1_calibration` ([stats_audit.py](../../cases/ocma2_routing/stats_audit.py#L753-L763)) checks `bca_one_sided_bound(..., alpha=0.05, side="lower")` and outputs `empirical_one_sided_bca_95_coverage = 0.9375` in [b4_stats_power_audit.json](../../evidence/ocma2_routing/b4_stats_power_audit.json#L15) (asserted in [test_ocma2_routing.py](../../cases/ocma2_routing/test_ocma2_routing.py#L364)).
   - All quoted C6 covariance, power, assurance, and budget figures in [EVAL_PROTOCOL.md](../../formations/ocma-adaptive-routing/EVAL_PROTOCOL.md#L49-L54) and [option1_preseal_qualification_2026-12-04.md](../../evidence/ocma2_routing/option1_preseal_qualification_2026-12-04.md#L4) ([lines 36–54](../../evidence/ocma2_routing/option1_preseal_qualification_2026-12-04.md#L36-L54)) match [c6_option1_joint_power_audit.json](../../evidence/ocma2_routing/c6_option1_joint_power_audit.json#L25-L115) ([lines 977–1353, 2489–2505, 4793–4881](../../evidence/ocma2_routing/c6_option1_joint_power_audit.json#L977-L1353)) verbatim.

---

`RESULT: REVISE`

`EVIDENCE:`
- `cases/ocma2_routing/router.py:259-290` — `if triggers["should_repair"] and _rem() >= 0.05 and not aud.get("timed_out"):` omits setting `exhausted = True` when `triggers["should_repair"] and not aud.get("timed_out") and _rem() < 0.05`, silently skipping bounded repair without marking `budget_exhausted` (`observed` + `derived`).
- `cases/ocma2_routing/w8_canonical.py:417, 452-456` & `cases/ocma2_routing/router.py:242-244, 270, 288-289, 299-310, 316-329, 344-348, 354-360, 367-380` & `cases/ocma2_routing/test_ocma2_routing.py:446-474` — `run_canonical_w8_audit` `"budget_exhausted"` return, all other 10 reserve-skip branches, and `res_aud_ex` test verified resolved (`observed`).
- `cases/ocma2_routing/stats_audit.py:648-662, 753-763, 837-841, 862, 912-914, 926, 992-1005, 1020-1028, 1060, 1070-1073` — R2 Open #1, #3, #4 code fixes verified (`observed` + `derived`).
- `evidence/ocma2_routing/c6_option1_joint_power_audit.json:25-115, 208-290, 977-1353, 2489-2505, 4793-4881`, `evidence/ocma2_routing/b4_stats_power_audit.json:9-16`, `formations/ocma-adaptive-routing/EVAL_PROTOCOL.md:42, 49-54`, `evidence/ocma2_routing/option1_preseal_qualification_2026-12-04.md:4, 36-54` — JSON outputs and doc tables verified numerically consistent (`observed` + `derived`).

`OPEN:`
1. **[MODERATE] Set `exhausted = True` on reserve-skipped repair in `cases/ocma2_routing/router.py:260`:** Restructure line 260 to `if triggers["should_repair"] and not aud.get("timed_out"):` with `if _rem() >= 0.05: ... else: exhausted = True` (matching lines 343–348), and add a unit test in `cases/ocma2_routing/test_ocma2_routing.py` verifying `budget_exhausted is True` when W8 triggers repair with `_rem() < 0.05`.
