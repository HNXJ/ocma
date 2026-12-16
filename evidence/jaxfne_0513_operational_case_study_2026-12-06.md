# JaxFNE v0.5.13 Five-Block Operational Case Study (2026-12-06)

> **OPERATIONAL CASE STUDY ONLY — NOT COMPARATIVE VALIDATION.**
> This record retains the 5-block PREE+GDSS execution trace of `JaxFNE v0.5.13` as operational evidence (owner interventions, failed external dispatches, fallback review coverage, and verification costs). Comparative efficiency remains untested. `100/100` denotes reported release-checklist completion, not universal numerical or biological validity. No frozen OCMA-0, OCMA-1, OCMA-2, or J24.1 record is altered.

---

## 1. Execution & Publication Trace

- **Source trace:** `<external-trace:v0513_campaign/ocma_0513_execution_trace.json>` (`2026-12-05`).
- **Qualified RC & published release:** `RC_SHA = 64531e431037413531bc7a63cb2da4b482c87b4a` (`RC_TREE = 100790a85e92df83d63a1c7f47cfea51564e179c`), `main` merge `688268b6` (PR `#141`), annotated tag `v0.5.13` (`3ecdf83f`), `publish.yml` Run `47605799002` (re-disabled immediately after upload), PyPI `jaxfne==0.5.13` SHA-256 matched to `release_ci.yml` Run `47595404057` artifact `15966707943`, `dev` closure `ba73db5f`.

| Block | Score Progression | Scope Closed | Commit | Independent Reviews |
|---|---:|---|---|---|
| `B-2026-12-05-1` | `0 -> 15` | `A01` (+3), `B01` (+5), `D01` (+3), `E01` (+4) | `7a3c4366` | `Neon ACCEPT`, `research ACCEPT` |
| `B-2026-12-05-2` | `15 -> 45` | `C01` (+10), `C02` (+10), `A02` (+4), `E02` (+6) | `e6d24bff` | `Neon v2 ACCEPT` |
| `B-2026-12-05-3` | `45 -> 68` | `D03` (+5), `B02` (+15), `D04` (+3) | `3baad521` | `Sonnet ACCEPT` (4 nits), `research ACCEPT` (1 nit) |
| `B-2026-12-05-4` | `68 -> 90` | `D02` (+4), `A03` (+18), `Herrera: A` (`jomission ee5f9a78`) | `64531e43` | `Sonnet ACCEPT` (2 corrections fixed), `research ACCEPT` |
| `B-2026-12-05-5` | `90 -> 100` | `F01` (+10): `0.5.13` RC sync, `broad` + `examples` + smokes + hosted CI + final RC review | `64531e43` | `research ACCEPT`, `Pro ACCEPT` (Round 3) |
| **Gate 5** | `100/100` | `main` PR `#141`, tag `v0.5.13`, GitHub Release, PyPI `0.5.13`, `jomission` `4dd1d101`, `dev` `ba73db5f` | `ba73db5f` | Post-publish `research ACCEPT` (`dce9c6ed`) |

---

## 2. Owner Interventions & Failed External Dispatches

- **Owner interventions (`1` during `B1–B5`, plus Stage B GO):**
  - Checkpoint at `68/100`: `A03: A` (4-class AdEx `VIP` + explicit `L1`), `D02: A` (deprecate `pynwb_compat` in `0.5.13`), `Herrera: A` (transfer full-scale `N=66,552, 20 s` experiment to `jomission`); authorized autonomous continuation through `F01`.
  - Stage B exact-SHA GO at `100/100` (`RC_SHA = 64531e43`, `RC_TREE = 100790a8`).
- **Failed external dispatches (`4`, all logged):**
  1. `B-2026-12-05-3` — `opencode` (`opencode-go/muse-spark-1.3-contributor`): `exit=1 FAILURE_CLASS=error` (`0.5 s`, empty output).
  2. `B-2026-12-05-3` — `agy` (`gemini-4-neon-high`): `exit=1 FAILURE_CLASS=error` (`26 s`, headless `ReadFile` auto-denied on scratch packet).
  3. `B-2026-12-05-5` — `claude` (`sonnet`): `exit=1` 5-hour quota limit.
  4. `B-2026-12-05-5` — `cursor` (`glm-5p3-flash`): `exit=1` monthly Pro Student usage limit.

---

## 3. Verification Costs & Preserved Non-Claims

- **Observed verification scope:**
  - Local CPU `broad` (clean shared clone at `64531e43`): `9,509 passed, 67 skipped, 0 failed` (`8,971` `pytest_broad` + `538` across 9 `paper-lanes`).
  - Local `examples` gate: `PASS`.
  - Live RTX A4000 CUDA (`XLA_PYTHON_CLIENT_PREALLOCATE=false`): `124 passed, 0 skipped, 0 failed`; `132/132` `Regime HI` B05 cells; 5-seed `N=4,000, T=12.0 s` `P-056` matched-control sweep (`wall_s = 1840.81 s`).
  - Hosted `release_ci.yml` Run `47595404057`: `7/7 PASS` (`3.11` & `3.15`).
  - Token / API cost: `unknown`.
- **Preserved non-claims:**
  - Does **not** test comparative routing or formation efficiency (no randomized multi-arm control).
  - Preserves `67` CPU skips, bounded GPU coverage, `P-056` `BOUNDED — DEEP_POWER_PRESENT_NO_RHYTHMIC_PEAK` (without claiming deep rhythmic generation is impossible), and pending `Herrera` execution under the active `jomission` simulation hold (`4dd1d101`).
