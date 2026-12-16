# Round 1 result: first work-mode round on jnwb

Run 2026-11-14, workflow wf_28fa220b-4fa (shared with jaxfne round 5): 2 Haiku 5.5 workers, 3 W8 scorers each, 0
errors, from jnwb fc824e67. Full reports and scores: `results.json`. W = mean of non-null W8 factors; merge rule
W >= 0.6 and no factor at -1 (`method/work_ontology.md`).

| Task | Kind | Scorer W (1, 2, 3) | Keeper |
|---|---|---|---|
| jnwb-17-143 (tag push through the wrapper) | write | 0.53, 0.47 (one factor at -1), 0.65 | worker stopped on scope with no edit; nothing to merge |
| jnwb-17-98 (process vocabulary) | write | 0.53, 0.20, 0.49 | not merged: 2 tests fail after the edit (3814 passed), 56 of 132 grep hits remain; kept as WIP on `_temp_ocma_jn2` 03cffdbf |

- 17-143 stop reasons, both confirmed by scorers: `tests/test_jnwb_push.py` exists and was outside the packet's
  write set, and the item does not say how the tag's SHA is matched to a CI run (`scripts/ci_gate.py` reads the
  newest branch SHA only). One scorer saw the Accept file fail once in three runs on the unchanged tree (1 failed,
  35 passed): a flaky test to find before the packet is reissued.
- 17-98 packet defects found by scorers: the `jnwb/_backend.py:31` "harness" site does not exist at fc824e67, and
  the packet forbade comment edits inside pinned functions while asking to relabel "Important" there.
- Both items stay open on jnwb's todo stack; the packets need the corrections above before a rerun.
