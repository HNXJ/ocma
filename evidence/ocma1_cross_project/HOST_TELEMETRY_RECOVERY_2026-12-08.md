# Host Telemetry Recovery (`workstation`, Firewall-Compliant)

- **Generated UTC:** `2026-12-08T22:40:23Z`
- **Consolidation Deploy Cutoff (observational, non-causal):** `2026-12-08T16:46:00Z`
- **Privacy Firewall:** `numeric_and_structural_only_zero_text_emitted` (zero prompt, assistant, or empirical `Omission` text emitted)

## 1. Claude Code (`cost-state` USD + Deduplicated `message.id` Tokens + Filtered Human Interventions)

| Repo | Top Sess | Sub Files | `cost-state` USD | API Dur (s) | Active Wall (s) | Dedup Msgs | Input + CacheWrite + CacheRead | Output | Human Int. (Pre / Post) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `jarness` | 1 | 8 | $22.36 | 2561.1 | 6569.6 | 574 | 95,456,161 | 316,063 | 34 (34 / 0) |
| `jaxfne` | 7 | 123 | $355.96 | 43843.6 | 68421.6 | 6,944 | 1,250,458,532 | 6,482,170 | 75 (75 / 0) |
| `jnwb` | 2 | 223 | $167.19 | 45857.4 | 115811.7 | 9,072 | 1,683,995,563 | 10,940,059 | 137 (137 / 0) |
| `jomission` | 7 | 1530 | $549.14 | 239388.2 | 397991.9 | 36,476 | 5,897,127,802 | 62,210,772 | 341 (341 / 0) |
| `ocma` | 2 | 2 | $0.00 | 0.0 | 1693.6 | 150 | 19,667,790 | 74,321 | 12 (12 / 0) |
| `omission` | 15 | 367 | $1653.77 | 210134.0 | 514739.8 | 42,280 | 7,773,744,160 | 36,164,780 | 772 (761 / 11) |
| `other_or_scratch` | 28 | 11 | $25.41 | 5105.6 | 15936.2 | 1,220 | 198,095,808 | 918,030 | 123 (122 / 1) |

## 2. Antigravity (`PLANNER_RESPONSE` + `CHECKPOINT` Tokens + `USER_INPUT` Interventions; USD `NOT_RECORDED`)

| Repo | Roots | Subagents | USD Cost | Active Wall (s) | Planner Turns | Fresh Input | Cache Read | Output | Checkpoint In/Out | Human Int. (Pre / Post) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `jaxfne` | 1 | 114 | `NOT_RECORDED` | 110704.0 | 6,673 | 149,455,821 | 1,431,360,911 | 7,381,579 | 5,855,538 / 528,868 | 71 (69 / 2) |
| `jnwb` | 1 | 125 | `NOT_RECORDED` | 98968.0 | 6,336 | 110,636,571 | 1,185,189,243 | 5,283,327 | 2,955,213 / 148,294 | 24 (23 / 1) |
| `jomission` | 1 | 81 | `NOT_RECORDED` | 54467.0 | 3,455 | 72,237,872 | 758,599,350 | 5,233,270 | 4,140,337 / 173,525 | 54 (46 / 8) |
| `ocma` | 1 | 119 | `NOT_RECORDED` | 115142.0 | 5,805 | 122,324,214 | 1,183,108,018 | 7,283,160 | 4,578,423 / 159,387 | 158 (147 / 11) |
| `workstation` (`host_setup`) | 1 | 23 | `NOT_RECORDED` | 13443.0 | 793 | 13,605,524 | 123,103,460 | 843,529 | 5,628 / 9,082 | 43 (43 / 0) |
