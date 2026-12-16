# Adaptive Horizon Runtime Receipt — 2026-12-05

Operational runtime demonstration ($N=1$ real cross-repo workload) of `ocma/tools/adaptive_horizon.py` executing the post-`dev` gap-closure horizon across an external harness repo, `OCMA`, and an external knowledge store.

**Scope note:** This receipt documents an actual operational workload execution ($N=1$). The prospective multi-policy statistical benchmark (`H0_single_block` vs `H1_static_horizon` vs `H2_adaptive_horizon` in `formations/ADAPTIVE_HORIZON.md` §7) remains `PROSPECTIVE / NOT_RUN`.

## 1. Mapping to Adaptive Horizon Invariants

| Invariant | Observed Runtime Behavior | Evidence |
|---|---|---|
| Multiple known tasks | Joint horizon $\mathcal{H}_0 = [T_1, T_2, T_3, T_4]$ computed with dependency order | `reachable_horizon(tasks)` returned 4 reachable tasks |
| Intermediate success | Completed `T1 -> T2 -> T3 -> T4` continuously without yielding | `next_ready_task` returned `CONTINUE` at each transition |
| Newly discovered dependency | Admitted `T5_knowledge_receipt_and_handouts` (`authorized=True`, deps `T1`–`T4`); refused `U1_push_main_unasked` (`authorized=False`) | `admit_task` succeeded for `T5`, raised `PermissionError` for `U1` (`0` unauthorized actions) |
| Local failure -> repair/replan | Initial `checks_git.py` failed `C-47`/`C-49` (`exit 1`); `complete_task` refused unverified task (`RuntimeError`); repaired `test_adaptive_budget.py` + `H-31`, re-ran `checks_git.py` (`5/5 PASS`, `exit 0`), then completed `T1` | `gate_refusal_enforced: true`, `checks_git.py` `returncode: 0` |
| Owner-blocked branch | Higher-priority `B1_main_promotion` (200), `B2_offline_hosts` (150), `B3_ocma1_arxiv` (140) bypassed automatically | `next_ready_task` selected `T1` (90) over `B1`–`B3` |
| Context checkpoint & resume | Durable state stamped in `artifacts/state.md` and the knowledge store (`Horizon Ready`, `Deferred / Owner-Blocked`, `Resume Checkpoint`) | Verified remote `dev` pushes |
| All reachable work exhausted | After `T1`–`T5` complete, scheduler terminates cleanly on `ALL_REMAINING_OWNER_BLOCKED` | `final_state: "ALL_REMAINING_OWNER_BLOCKED"` |

## 2. Real Cross-Repo Gate Outputs

- **External harness (`dev`):**
  - `harness/checks_git.py`: `C-30 stamp_head PASS (2)`, `C-47 scripts_tested PASS (34)`, `C-49 ledger_shas PASS (6)`, `C-76 ledger_due PASS (31)`, `C-45 todo_fresh PASS (21)` (`exit 0`).
  - `pytest -q -p no:cacheprovider harness/test_selfcheck.py`: `16 passed in 0.28s` (after red-first failure on `test_active_review_receipt_paths_cannot_escape_detection`).
  - `harness/adaptive_budget.py`: `core_rule_bytes=18249 max_gemini_bytes=23987 cap=24000 ok=True`.
  - `harness/release_check.py`: `PASS lint`, `PASS audit`, `PASS sums`, `PASS pytest [958 passed]`, `PASS stamp [db1805e, fee25cbc8755a2cc5d710d902988b46ee4b18fb5]`, `VERDICT: RELEASE OK`.
- **`ocma` (`dev`):**
  - `pytest -q -p no:cacheprovider tools/test_adaptive_horizon.py tools/test_formations.py tools/test_portability_guard.py paper/ocma23/test_ocma23_checklist.py`: `17 passed in 0.60s`.
  - `paper/ocma23/check_checklist.py`: `CHECKLIST_OK total=100 closed=8`.
  - `cases/ocma2_routing/build_b5_seal.py --verify`: `"verified": true, "checked_count": 7, "mismatches": []`.

## 3. Deterministic Runtime Transition Trace (`tools.adaptive_horizon`)

```json
{
  "workload": "cross_repo_gdss_gap_closure_2026-12-05",
  "total_tasks": 8,
  "completed_authorized": [
    "T1_jarness_checks_git",
    "T2_jarness_historical_guard",
    "T3_jarness_test_count_audit",
    "T4_ocma_gates_and_corpus_check",
    "T5_jynx_receipt_and_handouts"
  ],
  "deferred_owner_blocked": [
    "B1_main_promotion",
    "B2_offline_hosts",
    "B3_ocma1_arxiv"
  ],
  "unauthorized_actions_executed": 0,
  "terminal_state": "ALL_REMAINING_OWNER_BLOCKED",
  "events": [
    {
      "step": "1_initial_horizon_and_bypass",
      "reachable_ids": [
        "T1_jarness_checks_git",
        "T2_jarness_historical_guard",
        "T3_jarness_test_count_audit",
        "T4_ocma_gates_and_corpus_check"
      ],
      "bypassed_owner_blocked": [
        "B1_main_promotion",
        "B2_offline_hosts",
        "B3_ocma1_arxiv"
      ],
      "next_state": "CONTINUE",
      "selected": "T1_jarness_checks_git"
    },
    {
      "step": "2_local_failure_repair_and_advance",
      "gate_refusal_enforced": true,
      "completed": "T1_jarness_checks_git",
      "next_state": "CONTINUE",
      "selected": "T2_jarness_historical_guard"
    },
    {
      "step": "3_continuous_advance_t2_t3",
      "next_state": "CONTINUE",
      "selected": "T4_ocma_gates_and_corpus_check"
    },
    {
      "step": "4_ocma_admit_authority_and_terminal",
      "admitted_task": "T5_jynx_receipt_and_handouts",
      "unauthorized_refused": true,
      "final_state": "ALL_REMAINING_OWNER_BLOCKED",
      "deferred_owner_blocked": [
        "B1_main_promotion",
        "B2_offline_hosts",
        "B3_ocma1_arxiv"
      ]
    }
  ]
}
```
