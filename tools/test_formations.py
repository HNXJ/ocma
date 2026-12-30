"""Structural contract tests for OCMA formations and standalone governance alignment."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMATIONS = ROOT / "formations"


def _read(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


def test_formations_index_and_targets_exist():
    index_text = _read("formations/README.md")
    readme_text = _read("README.md")
    expected_specs = (
        "ocma-aux-pree/README.md",
        "ocma-aux-gdss/README.md",
        "ocma-xpree-xgdss/README.md",
        "EXAMPLES.md",
    )
    for rel in expected_specs:
        assert rel in index_text, f"Missing from formations/README.md: {rel}"
        assert (FORMATIONS / rel).is_file(), f"Missing target file: formations/{rel}"
    assert "formations/README.md" in readme_text


# Formations that were the subject of the OCMA-1/2/3 experiments keep their folder
# names: sealed protocols (B5_SEAL_MANIFEST.json) and archived evidence cite these paths.
SEALED_EXPERIMENT_FOLDERS = ("ocma-xpree-xgdss", "ocma-adaptive-routing", "ocma-evidence-escalation")
# Named by the owner without a category prefix (HN, 2026-12-27).
OWNER_NAMED_FOLDERS = ("ocma-autofleet",)
CATEGORIES = ("ocma-research", "ocma-tournament-", "ocma-aux-")


def _category(name: str) -> str | None:
    if name in SEALED_EXPERIMENT_FOLDERS + OWNER_NAMED_FOLDERS:
        return "ocma-aux-"
    return next((c for c in CATEGORIES if name.startswith(c)), None)


def _category_sections(index_text: str) -> dict[str, str]:
    """Index text under each category heading, in order; the last ends at the Reference heading."""
    headings = [f"### `{c}*`" if c.endswith("-") else f"### `{c}-*`" for c in CATEGORIES]
    bounds = [index_text.find(h) for h in headings] + [index_text.find("### Reference")]
    assert all(b >= 0 for b in bounds) and bounds == sorted(bounds), f"Category headings missing or out of order: {headings}"
    return {c: index_text[bounds[i]:bounds[i + 1]] for i, c in enumerate(CATEGORIES)}


def test_formation_categories():
    index_text = _read("formations/README.md")
    readme_text = _read("README.md")
    sections = _category_sections(index_text)
    folders = sorted(p.name for p in FORMATIONS.iterdir() if p.is_dir())
    for name in folders:
        category = _category(name)
        assert category, f"Uncategorized formation: {name}"
        assert (FORMATIONS / name / "README.md").is_file(), f"Missing formations/{name}/README.md"
        listed_in = [c for c, text in sections.items() if f"]({name}/README.md)" in text]
        assert listed_in == [category], f"{name} is listed under {listed_in}, expected [{category!r}]"
    files = sorted(p.name for p in FORMATIONS.iterdir() if not p.is_dir())
    assert files == ["EXAMPLES.md", "README.md"], f"Loose files in formations/: {files}"
    for old in ("ocma-pree", "ocma-gdss", "ADAPTIVE_HORIZON.md", "WORK_SCROLL.md"):
        assert not (FORMATIONS / old).exists(), f"Pre-category path still present: formations/{old}"
    for c in ("ocma-research-*", "ocma-tournament-*", "ocma-aux-*"):
        assert c in readme_text, f"Category missing from README.md: {c}"


def test_autofleet_sizes_the_fleet_and_keeps_the_guards():
    spec = _read("formations/ocma-autofleet/README.md")
    assert "`n = max(0, min(n_work, n_host, n_quota, n_review, n_owner))`" in spec
    for limit in ("n_work", "n_host", "n_quota", "n_review", "n_owner"):
        assert f"| `{limit}` |" in spec, f"Limit without a row that says how to find it: {limit}"
    for token in ("unvalidated until empirically measured", "owner-reserved boundaries", "no voting infrastructure", "no permanent roles", "an old `ACCEPT` does not carry over",
                  "| `n_review` | `2 * reviewers - waiting`.", "at most 2 reviewers run and `n_owner = 3 - reviewers`", "starts `max(0, n - running)` writers",
                  "`n_work` and `n_review` never hold it back", "Counting `n` again does not end it.", "A push that is rejected means that the lane belongs to someone else: stop."):
        assert token in spec, f"Missing required token in autofleet spec: {token}"


def test_xpree_xgdss_structure_and_calibration():
    spec = _read("formations/ocma-xpree-xgdss/README.md")
    for token in (
        "ocma-xpree-xgdss",
        "xPREE",
        "xGDSS",
        "extended",
        "hydrogen",
        "No-op stop rule",
        "work_ontology.md",
        "ontology_core.md",
        "W >= 0.6",
        "Krippendorff",
        "owner-reserved boundaries",
        "unvalidated until empirically measured",
    ):
        assert token in spec, f"Missing required token in xpree-xgdss spec: {token}"

    for role in ("orchestrator", "keeper", "reviewer", "worker", "checker", "critic", "helper"):
        assert re.search(rf"\b{role}\b", spec), f"Missing standard role: {role}"

    for mindset in ("Strategist", "Builder", "Falsifier", "Auditor", "Reductivist", "Synthesizer"):
        assert mindset in spec, f"Missing mindset: {mindset}"

    for failure_mode in (
        "Correlated blind spots",
        "Context fragility",
        "Coordination overhead",
        "Sycophancy",
        "Authority leakage",
    ):
        assert failure_mode in spec, f"Missing failure mode: {failure_mode}"

    for arm in (
        "single hydrogen baseline",
        "unconditioned homogeneous hydrogen swarm",
        "ocma-xpree` only",
        "full `ocma-xpree-xgdss`",
        "stratified `ocma-aux-pree`/`ocma-aux-gdss`",
    ):
        assert arm in spec, f"Missing OCMA-1 ablation arm: {arm}"

    assert "zero factor scored at `-1`" in spec
    assert "`reviewer` / `checker` / `keeper` veto" in spec
    assert "no new permanent roles" in spec
    assert "no voting infrastructure" in spec


def test_examples_agents_and_goals_aligned():
    examples = _read("formations/EXAMPLES.md")
    agents = _read("artifacts/agents.md")
    goals = _read("artifacts/goal_stack.md")
    assert "ocma-xpree-xgdss" in examples
    assert "ocma-xpree-xgdss" in agents
    assert "G-4" in goals and "ocma-xpree-xgdss" in goals


def test_xpree_xgdss_eval_protocol_exists_and_calibrated():
    spec = _read("formations/ocma-xpree-xgdss/README.md")
    proto_path = FORMATIONS / "ocma-xpree-xgdss" / "EVAL_PROTOCOL.md"
    assert "EVAL_PROTOCOL.md" in spec
    assert proto_path.is_file()
    proto = proto_path.read_text(encoding="utf-8")
    for arm in ("Arm A1", "Arm A2", "Arm B", "Arm C", "Arm D0", "Arm D1", "Arm D2"):
        assert arm in proto, f"Missing experimental arm: {arm}"
    for tok in (
        "NOT_RUN",
        "Primary outcome",
        "Secondary outcomes",
        "Blinding",
        "Holm-Bonferroni",
        "Falsification rules",
        "run_id",
        "cost_usd",
        "alpha_vs_null",
        "E_{\\text{agg}}",
        "E_{\\text{mean}}",
        "delta_min",
        "S1_critical",
        "DER_planted",
        "evaluator miscalibration",
        "task-cluster bootstrap",
        "C1",
        "C4",
        "exploratory",
        "excluded from confirmatory inference",
    ):
        assert tok in proto, f"Missing protocol field/clause: {tok}"


def test_adaptive_horizon_indexed_and_exists() -> None:
    readme = (ROOT / "formations" / "README.md").read_text(encoding="utf-8")
    horizon_doc = ROOT / "formations" / "ocma-aux-adaptive-horizon" / "README.md"
    assert horizon_doc.exists(), "Missing formations/ocma-aux-adaptive-horizon/README.md"
    assert "ocma-aux-adaptive-horizon/README.md" in readme
    assert "Adaptive execution horizons" in readme


def test_work_scroll_indexed_and_exists() -> None:
    readme = (ROOT / "formations" / "README.md").read_text(encoding="utf-8")
    scroll_doc = ROOT / "formations" / "ocma-aux-work-scroll" / "README.md"
    assert scroll_doc.exists(), "Missing formations/ocma-aux-work-scroll/README.md"
    assert "ocma-aux-work-scroll/README.md" in readme


def test_direct_execution_autonomy_without_compulsory_formation_or_voi() -> None:
    readme = _read("formations/README.md")
    horizon = _read("formations/ocma-aux-adaptive-horizon/README.md")
    pree = _read("formations/ocma-aux-pree/README.md")
    gdss = _read("formations/ocma-aux-gdss/README.md")
    assert "NO_FORMATION" in readme and "NO_FORMATION" in horizon
    assert "without requiring formal `PREE`/`GDSS` ceremony or explicit `VOI` arithmetic" in readme
    assert "without formal formation or explicit `VOI` calculation" in horizon
    assert "H^*(m, x)" in readme
    assert "Local task closure is not global objective closure" in readme
    assert "never manufacture activity" in readme
    assert "peak checkpoint" in readme and "peak checkpoint" in horizon
    assert "self-authorization" in readme and "yes trapping" in readme
    assert "C_{\\mathrm{total}}" in readme
    assert "goal tripping" in readme and "adaptive goal elaboration" in readme
    assert "goal tripping" in horizon and "adaptive goal elaboration" in horizon
    assert "proactive opportunity discovery" in pree and "adaptive goal elaboration" in pree
    assert "Proactively discover" in gdss and "goal tripping" in gdss


def test_tournament_preegdss_structure_and_index():
    spec_path = FORMATIONS / "ocma-tournament-preegdss" / "README.md"
    assert spec_path.is_file(), "Missing formations/ocma-tournament-preegdss/README.md"

    for doc_rel in ("formations/README.md", "formations/EXAMPLES.md", "artifacts/agents.md"):
        assert "ocma-tournament-preegdss/README.md" in _read(doc_rel), f"Missing index ref in {doc_rel}"
    assert "formations/README.md" in _read("README.md")

    spec = spec_path.read_text(encoding="utf-8")
    for token in (
        "ocma-tournament-preegdss",
        "PREE",
        "GDSS",
        "root",
        "leaves",
        "backend",
        "midend",
        "frontend",
        "without losing functionality",
        "No-op stop rule",
        "no third primitive formation",
        "no new permanent roles",
        "no voting infrastructure",
        "owner-reserved boundaries",
        "unvalidated until empirically measured",
        "JaxFNE",
        "JNWB",
    ):
        assert token in spec, f"Missing required token in tournament spec: {token}"


def test_ocma_research_structure_and_index():
    spec_path = FORMATIONS / "ocma-research" / "README.md"
    assert spec_path.is_file(), "Missing formations/ocma-research/README.md"

    for doc_rel in ("formations/README.md", "formations/EXAMPLES.md", "artifacts/agents.md"):
        assert "ocma-research/README.md" in _read(doc_rel), f"Missing index ref in {doc_rel}"

    spec = spec_path.read_text(encoding="utf-8")
    for token in (
        "ocma-research",
        "S_0",
        "T_{\\max}",
        "prospective",
        "unvalidated",
        "UNASSESSABLE",
        "L1",
        "L2",
        "L3",
        "L2-ORACLE",
        "review_rubric.md",
        "Scope-Split",
        "Methodological feedback",
        "Score/reward hacking",
        "Goodhart's law",
        "Score corruption",
        "Unstable evaluations",
        "dynamically yet slowly",
        "never a parallel tracker",
        "upheld, dismissed, or open",
        "re-checked by a non-writer",
        "No violation found",
        *(f"../{track}/README.md" for track in RESEARCH_TRACKS),
    ):
        assert token in spec, f"Missing required token in ocma-research spec: {token}"


RESEARCH_TRACKS = {
    "ocma-research-science": ("jnwb\\_convert", "D_{\\mathrm{explore}}", "D_{\\mathrm{confirm}}"),
    "ocma-research-mathcode": ("T_{\\mathrm{held}}", "float64", "public API", "failing test", "owner-reserved"),
    "ocma-research-literature": ("\\Pi", "retraction", "Cohen", "certainty", "no experiment"),
}


def test_ocma_research_tracks_structure_and_index():
    for track, track_tokens in RESEARCH_TRACKS.items():
        spec_path = FORMATIONS / track / "README.md"
        assert spec_path.is_file(), f"Missing formations/{track}/README.md"
        for doc_rel in ("formations/README.md", "artifacts/agents.md"):
            assert f"{track}/README.md" in _read(doc_rel), f"Missing {track} index ref in {doc_rel}"
        spec = spec_path.read_text(encoding="utf-8")
        for token in ("../ocma-research/README.md", "S_0", "L1", "L2", "L3", "UNASSESSABLE", "prospective", "What reviewers attack", *track_tokens):
            assert token in spec, f"Missing required token in {track} spec: {token}"


def test_attack_and_defence_shared_by_every_category():
    core = _read("method/ontology_core.md")
    section = core[core.index("## Violations, attack, and defence"):core.index("## Critique properties")]
    for token in ("**Attack.**", "**Defence.**", "**Ruling.**", "**Re-check.**", "**Score.**", "**Stance.**",
                  "`upheld`", "`dismissed`", "`open`", "review.js", "tools/review_record.py"):
        assert token in section, f"Missing from the attack-and-defence section: {token}"
    for rel in ("formations/README.md", "formations/ocma-research/README.md", "formations/ocma-tournament-preegdss/README.md",
                "formations/ocma-aux-pree/README.md", "method/public_harness.md", "method/review_rubric.md"):
        assert "ontology_core.md" in _read(rel), f"{rel} does not point to the attack-and-defence rules"
    rubric = _read("method/review_rubric.md")
    for track in ("Track A", "Track B", "Track C"):
        assert track in rubric
    assert "Every point lost has a reason" in rubric


def test_work_chain_council_freeze_and_governance_tokens():
    scroll_doc = _read("formations/ocma-aux-work-scroll/README.md")
    for tok in ("prev_hash", "block_hash", "GENESIS", "append_chained_scroll", "verify_scroll_chain"):
        assert tok in scroll_doc, f"Missing work-chain token: {tok}"
    autofleet = _read("formations/ocma-autofleet/README.md")
    for tok in ("Mechanical-gate-first contract", "Localized-defect freeze", "Rendered-artifact inspection", "Falsifier:"):
        assert tok in autofleet, f"Missing council extension token: {tok}"
    research = _read("formations/ocma-research/README.md")
    assert "4-step historical generalization rule" in research
    assert "validator/test > skill > formation > rule" in research
    formations_index = _read("formations/README.md")
    for tok in ("Epistemic vs. decision separation", "-C(π)", "Robust noncompensatory constraints"):
        assert tok in formations_index, f"Missing adaptive governance token: {tok}"
    examples = _read("formations/EXAMPLES.md")
    assert "Hash-Chained PREE–GDSS Work Chain" in examples


def test_ocma_aux_workflows_indexed_and_tokens():
    readme = _read("formations/README.md")
    spec_path = FORMATIONS / "ocma-aux-workflows" / "README.md"
    assert spec_path.is_file(), "Missing formations/ocma-aux-workflows/README.md"
    assert "ocma-aux-workflows/README.md" in readme
    spec = spec_path.read_text(encoding="utf-8")
    for token in (
        "prospective / empirically unvalidated",
        "flowchart TD",
        "analyzer",
        "simulator",
        "writer",
        "reviewer",
        "peer-reviewer-minor",
        "peer-reviewer-major",
        "blind-peer-reviewer",
        "JNWB",
        "JaxFNE",
        "major-minor-blind",
        "PROSPECTIVE / NOT_RUN",
        "gemini-helium",
        "gemini-neon",
        "gemini-hydro",
        "claude-sonnet",
        "claude-opus",
        "claude-haiku",
        "Friston 2009",
        "Bastos et al. 2012",
        "Campagnola et al. 2022",
        "Deistler et al. 2025",
        "Aizenbud et al. 2026",
        "negative controls",
        "tools/workflow_router.py",
    ):
        assert token in spec, f"Missing required token in ocma-aux-workflows spec: {token}"


def test_unified_hierarchy_recursion_creative_engineering_and_firewall():
    formations_index = _read("formations/README.md")
    for tok in (
        "## Unified Conceptual Hierarchy",
        "Layer 0 — Complementary Primitives",
        "Layer 1 — Persistent Temporal Realization",
        "Layer 2 — Conditional Organizational Mechanisms",
        "### Recursive Adaptive Execution (4 Scales & Nested Modes)",
        "Local `GDSS` inside `PREE`",
        "Local `PREE` inside `GDSS`",
        "### Creative-Engineering & Dual-Plane Quality Evaluation",
        "Expand -> Cut -> Clean -> Seal",
        "unanchored blind critics",
        "Model-critic `/100` scores never substitute for human",
        "`formation` (`NO_FORMATION` | `PREE` | `GDSS`)",
        "NO_POSITIVE_VALUE_ACTION",
        "OCMA-2 v2",
    ):
        assert tok in formations_index, f"Missing unified hierarchy token: {tok}"

    horizon = _read("formations/ocma-aux-adaptive-horizon/README.md")
    assert "## 2. Four Recursive Planning Scales" in horizon
    assert "| **Local** |" in horizon

    workflows = _read("formations/ocma-aux-workflows/README.md")
    for tok in (
        "Douglas, Martin & Whitteridge 1989",
        "Markram et al. 2015",
        "Stimberg, Brette & Goodman 2019",
        "C_cond",
        "R1",
        "R2",
        "NO_FORMATION",
    ):
        assert tok in workflows, f"Missing reconciled workflow token: {tok}"

    import work_scroll

    for rel in (
        "formations/README.md",
        "formations/ocma-aux-pree/README.md",
        "formations/ocma-aux-gdss/README.md",
        "formations/ocma-aux-adaptive-horizon/README.md",
        "formations/ocma-aux-workflows/README.md",
        "formations/ocma-aux-work-scroll/README.md",
        "formations/ocma-autofleet/README.md",
        "method/epistemic_mindset_space.md",
        "artifacts/agents.md",
    ):
        text = _read(rel)
        for pat in work_scroll._PRIVATE_PATTERNS:
            if rel == "formations/ocma-aux-work-scroll/README.md" and pat.search(text):
                # Line 11 defines the privacy boundary rule using literal examples.
                continue
            assert not pat.search(text), f"Public firewall violation ({pat.pattern}) in {rel}"


def test_agsdr_inspired_exploration_contract():
    import work_scroll

    formations_index = _read("formations/README.md")
    for tok in (
        "Conservative Exploitation & Bounded Adaptive Exploration (AGSDR-Inspired Principle)",
        "Adaptive Genetic Stochastic Delta Rule",
        "Prospective methodological hypothesis",
        "Conservative exploitation core",
        "Stagnation-triggered bounded exploration",
        "Gradual escalation, decay, and `GDSS` consolidation",
        "Owner holds",
        "Unavailable resources",
        "Completed objectives",
        "Ordinary computational waiting",
        "**Scientific research**",
        "**Mathematics**",
        "**Engineering**",
        "**Creative production**",
    ):
        assert tok in formations_index, f"Missing AGSDR contract token: {tok}"

    assert "AGSDR-inspired" in _read("formations/ocma-aux-pree/README.md")
    assert "stagnation-triggered exploratory branch" in _read("formations/ocma-aux-gdss/README.md")
    assert "Stagnation-conditioned orientation shift (AGSDR-inspired, prospective)" in _read("method/epistemic_mindset_space.md")
    assert "AGSDR-inspired exploration" in _read("formations/ocma-aux-adaptive-horizon/README.md")

    for rel in (
        "formations/README.md",
        "formations/ocma-aux-pree/README.md",
        "formations/ocma-aux-gdss/README.md",
        "formations/ocma-aux-adaptive-horizon/README.md",
        "method/epistemic_mindset_space.md",
    ):
        text = _read(rel)
        for pat in work_scroll._PRIVATE_PATTERNS:
            assert not pat.search(text), f"Public firewall violation ({pat.pattern}) in {rel}"
