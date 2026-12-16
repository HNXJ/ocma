# B5 Pre-Seal Package Audit

## 1. Frozen-file hashes
All 7 SHA-256 hashes in `frozen_files` match the files on disk exactly:
- `w8_canonical.py`
- `complexity.py`
- `router.py`
- `stats_audit.py`
- `tasks_c5_confirmatory.json`
- `EVAL_PROTOCOL.md`
- `README.md`

**Caveat on `stats_audit.py`:** it shows as modified in the working tree (` M`). The frozen hash matches the on-disk version, not `HEAD`. The seal is therefore only reproducible if that file is committed before sealing. `EVAL_PROTOCOL.md`, `README.md` and `test_ocma2_routing.py` are also uncommitted. The new bank, builder and qualification scripts are untracked too.

## 2. Parameter consistency
The manifest carries K=108, S=2, m=1 (via `option_b_safeguards.design`), `R_comp vs D2*`, `delta_p=0.08` and `delta_s1=0.03`. It also has the 35% audit fraction, seed 20261204 and `expected_cost_usd` 31.66.

I checked the protocol, README and seal package by grep, not by reading them in full. I confirmed each contains the seed `20261204`, `31.66`, `49.35`, `0.08`, `0.03` and `35%`. The K/S/m/primary-contrast wording is consistent in all three: K=108 × S=2 = 216 pairs per arm, and m=1 with `R_comp vs D2*`.

- The protocol states the 0.03 margin is relative NI vs `D2*`, not absolute safety. The seal package states the same.
- The 15-strata contingency table in the manifest (594 bundles, $31.66 up to $49.35) matches the protocol and seal package.
- `option_b_safeguards` in the manifest is byte-identical to the one in `c6_option1_joint_power_audit.json`.

## 3. C5 qualification receipts
- **Deterministic:** `passed_count` is 108 and `failed_count` is 0. The 3×3 grid has 12 tasks per cell. There are 108 each of S1, S2 and S3 defects, and IDs and prompts are disjoint from prior tasks. The router inventory is `R_comp` 42/52/14 and `R_ast` 47/32/29, matching the docs.
- **Sonnet oracle:** the model is `claude-sonnet-5-5`, with 108 evaluated, 0 missing and 0 flagged. The recorded re-qualification cost of $0.109176 matches the seal package. The docs also report an initial sweep of $0.781550 that flagged 14/108, all repaired. I did not check that sweep against a receipt file.

## 4. Router and complexity untouched
`git diff c954c60..HEAD` for `complexity.py` and `router.py` is empty. The unstaged diff is also empty, and `git status` is clean for both files.

## 5. Defects and notes
1. **Ambiguous hash label (minor).** The manifest's `tasks_sha256` (`7fdf9aa2…`) is not the SHA-256 of the task file bytes. It is `_canonical_sha256(tasks)`, a canonical hash of the task list. The byte hash (`74e4a2cf…`) is the `frozen_files` entry, and it matches `bank_file_sha256` in the deterministic receipt. Both hashes are valid, but the manifest should say that `tasks_sha256` is a canonical content hash, so a verifier doesn't read it as a mismatch.
2. **Uncommitted frozen artifacts.** The files above are frozen by hash but not committed. Commit them, or record the commit SHA in the manifest, before the Owner Seal.

Neither item is a numerical or consistency error.

VERDICT: ACCEPT (conditional on committing the frozen files, and ideally clarifying the `tasks_sha256` label, before the Owner Seal)
