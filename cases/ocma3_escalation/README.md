# Case: OCMA-3 Evidence-Conditioned Escalation (`cases/ocma3_escalation`)

- **Status:** `Probe v6` (`80` trials), `Exp A/B` (`96` trials), and `Exp C` (`60` trials: `10` eligible tasks × `3` arms × `2` seeds) completed; `Exp D` / `D96` and `Exp E-Oracle` remain `HELD / DO_NOT_EXECUTE` pending Owner Seal.
- **Specification:** `formations/ocma-evidence-escalation/README.md` and `formations/ocma-evidence-escalation/EVAL_PROTOCOL.md`.
- **Evidence:** `evidence/ocma3_escalation/` and `evidence/ocma23_programme/OCMA23_SCIENTIFIC_CONSOLIDATION_AND_THEORY_2026-12-09.md`.
- **Key finding:** `voi_vs_optimal_blind <= 0` when `r_blind == r_cond` across `Probe v6` (`p*_cond`) and `Exp A/B`. In `Exp C`, `E_cond_v2` repaired nothing (`0/20` trials): `16` trials already passed, and the falsifier caught none of the other `4` (`2` invalid tests, `2` counterexamples that the historical fix also fails). It passed `16/20`, as did single-pass `A2`, at `1.97×` the cost (`evidence/ocma3_escalation/exp_c_historical_report_2026-12-07.md` §2–§3).
