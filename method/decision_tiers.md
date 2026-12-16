# OCMA Decision Tiers (2026-12-04)

Maps candidate solutions `S1..Sn` (ranked by evaluation) onto model/thinking minimums and PREE+GDSS escalation so agents stay autonomous until a genuine `extra-risk` or Rule 1 hard stop.

1. **Low-risk** (cheap local undo; `S1` clearly dominates): any model/thinking; pick `S1`, state in one line, and act (e.g., next executable todo, routine local fix).
2. **Medium-risk** (reversible with moderate consistency work; `S1` justified): any `medium+` thinking model; verify call-site/doc consistency and act (e.g., planned analysis, `dev`/`_temp_*` commit & push, frontend/next-step work).
3. **High-risk** (cascading rework across dependent work if reversed; `S1` justified under trade-offs): frontier tier (high-capability reasoning models) at `medium+` thinking; compare `S1..Sn`, critique via PREE+GDSS if close, commit pick and record why.
4. **Extra-risk** (long-horizon XOR path commitment requiring remove-and-reimplement if reversed, and `S1` lacks decisive justification after PREE+GDSS or depends on owner-only facts/resources): a frontier-tier critic (`high` thinking) resolves if logically, contextually, and strategically sound; otherwise log ranked `S1..Sn` in `artifacts/open_stack.md` and continue independent work. Batch queued `extra-risk` items and escalate to the project owner only when all justified work is blocked, stacks are empty/saturated, or an owner-only hard limit applies (never mid-task, never yes-traps).
