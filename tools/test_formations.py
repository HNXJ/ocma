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
        "ocma-pree/README.md",
        "ocma-gdss/README.md",
        "ocma-xpree-xgdss/README.md",
        "EXAMPLES.md",
    )
    for rel in expected_specs:
        assert rel in index_text, f"Missing from formations/README.md: {rel}"
        assert (FORMATIONS / rel).is_file(), f"Missing target file: formations/{rel}"
    assert "formations/README.md" in readme_text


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
        "stratified `ocma-pree`/`ocma-gdss`",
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
    horizon_doc = ROOT / "formations" / "ADAPTIVE_HORIZON.md"
    assert horizon_doc.exists(), "Missing formations/ADAPTIVE_HORIZON.md"
    assert "ADAPTIVE_HORIZON.md" in readme
    assert "Adaptive execution horizons" in readme


def test_work_scroll_indexed_and_exists() -> None:
    readme = (ROOT / "formations" / "README.md").read_text(encoding="utf-8")
    scroll_doc = ROOT / "formations" / "WORK_SCROLL.md"
    assert scroll_doc.exists(), "Missing formations/WORK_SCROLL.md"
    assert "WORK_SCROLL.md" in readme


def test_direct_execution_autonomy_without_compulsory_formation_or_voi() -> None:
    readme = _read("formations/README.md")
    horizon = _read("formations/ADAPTIVE_HORIZON.md")
    pree = _read("formations/ocma-pree/README.md")
    gdss = _read("formations/ocma-gdss/README.md")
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
        for token in ("../ocma-research/README.md", "S_0", "L1", "L2", "L3", "UNASSESSABLE", "prospective", *track_tokens):
            assert token in spec, f"Missing required token in {track} spec: {token}"

