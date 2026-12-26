# Human–Agent Audit Certification Table (Template)

Reusable template separating human-owned scientific governance and derivations from mechanized execution, and recording per-claim verification depth.

## Usage

Fill one row per headline claim before release, submission, or review freeze. Never mark a claim `dual-rater` or `human-verified` without a resolvable locator (`path:line`, commit SHA, or receipt path). Keep negative, null, and unverified rows verbatim.

## Evidence & Verification Columns

- **Evidence class (`method/ontology_core.md`):** `L0` doc without receipt · `L1` executed check with receipt · `L2` independent re-execution with separate code · `L3` council/reviewer assessment.
- **Verification depth:** `unverified` · `single-pass` (writer or single automated check) · `dual-rater` (independent non-writer check or separate-code reproduction).

## Template

| Claim ID | Claim Summary | Human-Executed Work | Agent-Executed Work | Evidence Class | Verification Depth | Falsifier / Receipt Locator | Status |
|---|---|---|---|---|---|---|---|
| `C-01` | `<concise quantitative claim>` | `<question, estimand, manual derivation, or decision>` | `<code, sweep, proof, or table generation>` | `L1` / `L2` / `L3` | `single-pass` / `dual-rater` | `<repo@sha:path:line or receipt>` | `VERIFIED` / `NULL` / `OPEN` |
| `C-02` | `<negative or null result>` | `<threshold, stopping rule, or ruling>` | `<null/shuffle control execution>` | `L1` | `dual-rater` | `<repo@sha:path:line or receipt>` | `NULL` |

## Rules

1. Do not leave human-executed cells blank when claiming authorship of a scientific result; distinguish delegated execution from scientific ownership.
2. Any claim resting only on `L0` or `single-pass` must be flagged explicitly before external circulation.
3. Preserve pre-repair failures and retired controls alongside passing rows.
