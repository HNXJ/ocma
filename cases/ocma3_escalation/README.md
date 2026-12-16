# Case: OCMA-3 Evidence-Conditioned Escalation (`cases/ocma3_escalation`)

- **Status:** `Probe v6` (`80` trials), `Exp A/B` (`96` trials), and `Exp C` (`20` tasks, `0/20` repairs) completed; `Exp D` / `D96` and `Exp E-Oracle` remain `HELD / DO_NOT_EXECUTE` pending Owner Seal.
- **Specification:** `formations/ocma-evidence-escalation/README.md` and `formations/ocma-evidence-escalation/EVAL_PROTOCOL.md`.
- **Evidence:** `evidence/ocma3_escalation/` and `evidence/ocma23_programme/OCMA23_SCIENTIFIC_CONSOLIDATION_AND_THEORY_2026-12-09.md`.
- **Key finding:** `voi_vs_optimal_blind <= 0` when `r_blind == r_cond` across `Probe v6` (`p*_cond`) and `Exp A/B`; `Exp C` triggered `0/20` repairs because single-pass `A2` solved `20/20` tasks cleanly.
