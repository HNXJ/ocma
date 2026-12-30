# Epistemic Mindset Space (EMS) — Methodological Specification

- **Status:** Canonical methodological specification, v1 (benefits treated as **prospective hypotheses**, evaluated through productive work before initiating dedicated benchmarks).
- **Scope:** Task-conditioned epistemic orientation for single-agent or multi-agent scientific and engineering work.

## 1. Coordinates and Nine Anchors

EMS is a two-dimensional coordinate space `(stance, substrate)` with:
- **Stance (`x`):** Applied (`−1`), Empirical / Integrative (`0`), Theoretical / Formal (`+1`).
- **Substrate (`y`):** Mathematics (`−1`), Systems (`0`), Physics (`+1`).

Mathematics and Systems are distinct substrates and must not be collapsed; the nine anchor labels are fixed:

| Coordinates `(stance, substrate)` | Anchor | Primary Exemplars | Primary Epistemic Objective |
|---|---|---|---|
| `(+1, −1)` | **Pure Mathematics** | Algebra, Number Theory | Prove invariants, axioms, existence, and formal consistency |
| `(0, −1)` | **Computational Mathematics** | Numerical Analysis, Statistics | Quantify approximation error, convergence, uncertainty, and identifiability |
| `(−1, −1)` | **Applied Mathematics** | Optimization, Operations Research | Formulate and solve constrained objective and resource-allocation problems |
| `(+1, 0)` | **Information Theory** | Computability, Complexity | Bound representational capacity, complexity, decidability, and information flow |
| `(0, 0)` | **Systems** | Planning, Modeling | Compose interacting components, interfaces, feedback loops, and state transitions |
| `(−1, 0)` | **Applied Systems** | Software Engineering, System Administration | Build, verify, harden, and operate maintainable, fail-closed implementations |
| `(+1, +1)` | **Theoretical Physics** | GR, QT | Derive fundamental physical principles, symmetries, and mechanistic laws |
| `(0, +1)` | **Empirical Physics** | Electronics, Biochemistry | Characterize, measure, control, and reproduce physical phenomena |
| `(−1, +1)` | **Applied Physics** | Medicine, Manufacturing | Realize reliable, constrained physical outcomes under real-world tolerances |

## 2. Orthogonality and Operational Conditioning

EMS is **orthogonal** to:
- **Workflow role** (`orchestrator`, `keeper`, `reviewer`, `worker`, `checker`, `critic`, `helper`),
- **Model family and tier**,
- **Reasoning effort**, and
- **Formation** (`NO_FORMATION`, `PREE`, `GDSS`, `xPREE–xGDSS`, `Tournament`, `ocma-research`, `ocma-autofleet`, `ocma-aux-workflows`).

An EMS orientation conditions **constructive discovery, solution-space exploration, hypothesis generation, criticism, evidence selection, and falsification** on equal footing: it guides which candidate mechanisms, decompositions, algorithms, and design choices an agent proposes just as explicitly as how it critiques and falsifies them. It is **not** persona roleplay: agents do not adopt fictional identities or stylistic theater; they apply the anchor's constructive heuristics, epistemic criteria, failure modes, and falsification standards to the active task.

## 3. Discrete Anchors, Mixtures, Distributions, and Transitions

1. **Nine discrete anchors and optional convex mixtures:** A task or worker packet may specify a single anchor `(x, y)` or a sparse convex mixture $\sum_i w_i \, e_i$ with $w_i \ge 0$, $\sum_i w_i = 1$ (for example, `0.6 (−1, 0) + 0.4 (0, −1)` for fail-closed numerical software).
2. **Broad disciplines as distributions:** Fields such as neuroscience, biology, chemistry, and engineering are **distributions over EMS**, not single points (for example, neuroscience spans theoretical biophysics `(+1, +1)`, systems modeling `(0, 0)`, electrophysiology `(0, +1)`, and clinical intervention `(−1, +1)`).
3. **Cross-block orientation transitions:** A single agent or fleet may change orientation between bounded blocks as the active bottleneck shifts (for example, from `(0, −1)` statistical falsification to `(−1, 0)` implementation hardening).
4. **No mandatory multi-agent formation:** EMS applies equally to a single agent in `NO_FORMATION` and to multi-agent formations; using EMS never requires spawning additional agents.
5. **Stagnation-conditioned orientation shift (AGSDR-inspired, prospective):** Preserve the active productive EMS orientation during exploitation. On evidenced genuine stagnation (stalled verified progress, repeated failed repairs, or structural/identifiability limits — never on owner holds, unavailable resources, completed objectives, or ordinary computational waiting), allocate a small reversible probe under an orthogonal EMS anchor to break local blind spots, then decay back to the productive orientation once verified progress resumes while retaining informative nulls. This is a prospective methodological hypothesis, not an established superiority claim.

## 4. Epistemic Status and Evaluation Discipline

All expected gains from EMS conditioning (broader solution-space exploration, reduced correlated blind spots, sharper falsifiers, cleaner separation of mathematical, systems, and empirical defects) are **prospective hypotheses**. Evaluate EMS naturally through productive scientific and engineering work with task-dependent orientation transitions and no additional mandatory ceremony; record substantive complementary discoveries and failures through existing portfolio learning mechanisms before initiating any dedicated benchmark campaign.
