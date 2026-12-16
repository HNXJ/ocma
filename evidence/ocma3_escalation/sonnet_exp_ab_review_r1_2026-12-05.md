I'm done with all four audit areas and am writing the verdict.

# Sonnet CP10 review: GDSS Block 3

I changed no repository files. The only things I wrote were temp files under `/tmp`, which I removed afterwards, and `/tmp/lt` and the two `/tmp/remap_check*.md` outputs are left behind. Pytest on the checklist and harness tests passes (13 passed, using `~/.venvs/b3`).

## 1. Experiments A & B: verified

I recomputed everything from the 96 rows of `exp_ab_mechanism_receipts.jsonl`.

- **Validity and cost:**
  - All 96 rows are valid: 0 `api_error`, 0 `budget_exhausted`, 0 `timed_out`.
  - There are 48 instances, all on `claude-haiku-5-5`.
  - Total cost is $0.74286862, and it matches the per-row `cost_ledger` for every row.
- **Experiment A:**
  - TPR is 42/48 and causal TPR is 39/48.
  - r_cond is 41/42 and r_uncond is 41/48.
  - S1 elimination is 35/36.
  - Single-defect valid counterexamples are 20/26, and module localization is 43/48.
  - The 3 non-causal escalations are all `incidental_tp`.
- **Experiment B:** specificity is 39/48, FPR is 9/48, h_cond is 0/9, and h_uncond is 0/48.
- **Clopper-Pearson CIs:** I re-derived all of them with my own bisection and every one matches the report to 4 decimal places, for example [0.7475, 0.9527] for 42/48.
- **Costs:** mean falsifier cost is $0.005094 and mean repair cost over the 51 escalations is $0.004977, which round to $0.0051 and $0.0050.
- **Decision theory:** p*_cond is 0 / 0.0735 / 0.196 / 0.4412 for λ = 0 / 10 / 25 / 50. All 24 VOI grid rows match my recompute within 2e-6.
- **Disposition:** the report keeps confirmatory OCMA-3 `BLOCKED`, which is honest.

Two minor, non-blocking points:
- `exp_ab_mechanism_report_2026-12-05.md:66` cites p0 = 0.2 as having positive VOI. That is true in the JSON (+0.003), but the printed table has 12 of the 24 rows and omits p0 = 0.10 and 0.20.
- The 9 false escalations in Experiment B were not reverted. All 9 have `reverted_regression=False` and a repaired patch that still passed hidden tests. That matters for defect 1 below.

## 2. `paper/ocma23`: one blocking defect

- **Checklist:** the checker passes (`CHECKLIST_OK total=100 closed=7`), with category counts of 5, 8, 16, 8, 16, 6, 10, 8, 6, 5, 7, 5.
  - Status counts are 7 CLOSED, 2 IN_PROGRESS, 88 OPEN and 3 BLOCKED_OWNER, matching the header at `CHECKLIST_100.md:4`.
  - Every CLOSED item's evidence path exists on disk.
- **Author rule:** it is respected. `main.tex` uses `HN` with `#001`, and affiliations, funding and CRediT are `[MISSING]`.
- **Bootstrap log:** `BOOTSTRAP_LOG.md:3` explicitly separates it from controlled causal evidence.
- **Placeholders:** the Experiment C and F8 items (RE-08, DI-04, IN-06) are explicit placeholders with no numbers.
- **Cited numbers:** the OCMA-2, W8, Probe v6 and OCMA-1 numbers match their source reports, including 0.8519, 0.8426, 369.14, 74.78, 4.94×, 0.1481–0.1713, ROC-AUC 0.5932, specificity 0.0104 and 7/63. The 7/63 comes from TP=7 plus FN=56.
- **Build:** `main.tex` compiles to 4 pages with no errors.
- **Abstract length:** the abstract in `main.md` is 178 words, under the 250 limit.
- **Defect:** `sections/results.tex:14` (RE-06) says the "closure gate reverted all 9 false escalations". The receipts contradict this: `reverted_regression=0/9`, and all 9 repairs were accepted.
  - The paper puts an observed result in the Results section that the data do not support.
  - The report and the analysis JSON correctly give `revert_rate_cond` 0/9.
  - The fix is a one-clause correction, for example "all 9 repaired patches still passed hidden acceptance, none reverted".

Non-blocking: `sections/discussion.tex:8` (DI-03) says Experiments A and B "establish" why `E_cond_v2` is non-beneficial below p0 = 0.196. It also lumps together Probe v6's 1/16 and OCMA-2's 0.1481, which are different priors, and the estimate comes from a plug-in with n = 48. That is too strong, so soften it to "suggest" before Stage 5 or later.

## 3. Experiment C corpus: meets the spec, with design caveats

- All 11 commits C01–C11 exist, and each fix commit's parent equals the stated parent SHA. I checked this with `git rev-parse` across `jarness`, `ocma`, `jaxfne` and `jnwb`, and the two `jomission` commits in a local `jomission` checkout.
- The splits are disjoint. By repository, dev is {jarness, ocma} and held_out is {jaxfne, jnwb, jomission}. By defect family, the 3 dev families and 5 held-out families do not overlap.

Non-blocking design caveats:
- **C07:** the fix `101555a7` contains no test, so the listed "unit refusal precedence test" has to be authored. The design's "hunks added in the fix SHA" control cannot apply to it.
- **C09:** the fix touches only `tests/test_notebooks.py`, which is both the "source" and the hidden test. That is circular for the red-to-green gate.
- **C04:** its fix touches only a task JSON and a protocol markdown file, not code.
- The pre-flight gate in section 4 of the design should reject or redesign these.

## 4. OCMA-1 stack reconciliation: aligned, with one caveat

- `open_stack.md:9` (P-1) and `todo_stack.md:9` (T-21) both target an arXiv preprint awaiting the project owner's manual upload.
- That matches `README.md:12` ("in preparation: arXiv preprint") and `goal_stack.md:7` (G-2).
- The stale OpenReview and 2026-11-23 deadline text is gone.
- The `main.pdf` sha256 `c6b2645c…` and the 15 pages match `paper/ocma1/main.pdf`.
- I reproduced `claim_remap` 492/576 with 84 NEW tokens at `e76664b`.
- I could not reproduce "NEW 84 checked, UNVERIFIED 0". With the default claim-checks file and `--extra`, I got `checked 0, UNVERIFIED 307`. The `e76664b` commit message cites a different gate (548/548).
- Non-blocking: cite the exact invocation or gate that produced the `UNVERIFIED 0` result, or reword P-1.

## Blocking defects

1. `paper/ocma23/sections/results.tex:14` (RE-06) states that the closure gate reverted all 9 false escalations. The receipts show 0 of 9 were reverted and all 9 repairs were accepted.

The numerical content of A and B, the Experiment C SHAs and splits, and the stack alignment are all sound. Once the RE-06 sentence is corrected, I would accept.

RESULT: REJECT
