# OCMA Calibrated Scientific Review Rubric (`/100`)

Standard `20-20-20-20-20` scoring rubric for independent scientific manuscript review (used in Step 6 of [formations/ocma-research/README.md](../formations/ocma-research/README.md) and standalone reviews).

## Strict Isolation (Blinded PDF-Only Panels)
- Evaluate strictly on the manuscript provided; do not use web search, citation counts, journal prestige, or post-publication history.

## Core-Claim Survival Principle
1. State the paper's central claim or contribution in one sentence before scoring.
2. Classify every finding into one of three tiers:
   - **Core-invalidating defect (`0–11/20` on affected axes):** Overturns a central claim (circular analysis / double-dipping on primary results, uncalibrated causal claims presented as measured fact, missing essential controls, invalid math/statistics, hidden counterevidence, or misleading primary figures).
   - **Material non-fatal limitation (`15–17/20` if unacknowledged or unmitigated; `18/20` if transparently disclosed and offset by independent evidence):** Constrains generality or precision while the central claim survives on independent evidence (analytical proof, cross-lab replication, ground-truth validation, or open reproducible benchmarks).
   - **Peripheral or hygiene issue (capped at `-1` per axis, never stacked):** Affects only secondary/illustrative demos, minor reporting polish, or stylistic taste.

## Genre-Calibrated Standards
- **Empirical studies:** Flag circular feature/channel selection, wrong inferential unit, missing negative/shuffle controls, missing multiplicity correction, and causal overreach from correlational data. Credit independent replication, ground-truth validation, and transparent boundary-condition disclosure.
- **Theory / mathematical modeling:** Flag inconsistent derivations, unstated assumptions, or mechanisms unsupported by equations/simulations. Evaluate analytic tractability, mechanistic clarity, and agreement across reduced and biophysical models rather than penalizing absent empirical sample sizes or shuffle tests where inapplicable.
- **Methods / software tools:** Core claims are accuracy, speed, scalability, and usability. Weaknesses confined to secondary illustrative demos are minor unless they contradict a headline claim.
- **Track B (Review / Perspective / Synthesis):** A clear generative theoretical stance is expected. Flag selection bias that hides or misstates counterevidence, unfalsifiable claims, or unhedged causal assertions presented as measured fact—not explicitly framed hypotheses or focused synthesis within a declared scope.

## Per-Axis Anchors (`0–20` per axis; `100` total)
- **`19–20`:** Standout or field-defining excellence (`20` = rare textbook perfection; `19` = exceptional clarity, rigor, or contribution).
- **`18` (Landmark Parity):** Top-tier landmark quality; central claim stands firmly on strong evidence or derivation with any non-fatal limitations transparently disclosed.
- **`15–17`:** Solid, publishable work with noticeable methodological, evidential, or clarity gaps (`75–85/100`).
- **`12–14`:** Major revision required (`60–74/100`).
- **`0–11`:** Severe or fatal defect (`< 60/100`, `REVISE`).

## Rubrics (`20-20-20-20-20`)

| Axis (`/20`) | Track A — Research / Methods / Modeling | Track B — Review / Perspective / Synthesis |
|---|---|---|
| 1 | Quality of Introduction & Literature Review | Quality of Introduction & Literature Review |
| 2 | Quality of Methods | Quality of Selected Studies & Arguments |
| 3 | Quality of Results | Quality of Meta-Study or Synthesis/Analysis |
| 4 | Quality of Text (clarity, tone, vocabulary, figures, message density) | Quality of Text (clarity, tone, vocabulary, figures, message density) |
| 5 | Quality of Work's Contribution to Science | Quality of Work's Contribution to Science |

## Empirical PDF-Only Calibration Thresholds
Calibrated across `n = 63` strict PDF-only high-effort reviews on 6 published neuroscience landmarks (`Deistler 2025`, `Kriegeskorte 2009`, `Mendoza-Halliday 2024`, `Kopell 2000`, `Miller 2018`, `Bastos 2012`; Round 3 mean `87.5`, range `83–91`, `0/18 > 95`) plus 1 planted-defect negative control (`12–16/100`):
- **`>= 90 / 100`:** Airtight methodology parity (e.g., `Kriegeskorte 2009`: `91 / 90 / 91`).
- **`86–90 / 100`:** Landmark parity under strict PDF-only review.
- **`< 75 / 100`:** Material revision or flawed work (negative control: `16 / 12 / 14`).
