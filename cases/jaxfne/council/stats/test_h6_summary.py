"""h6_audit.main end to end (about 20 s per run): its SUMMARY must not report a failed stop check as a match.

Reads the council files at h6_audit's literal paths; round 2 is copied to tmp_path so family_arm.json can be
perturbed, and the outputs go to tmp_path, never to the tracked files beside the script.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h6_audit as H  # noqa: E402
import h6_cite_git as cg  # noqa: E402
import validate  # noqa: E402


@pytest.fixture(autouse=True)
def git_citations(monkeypatch):
    # per test: the round-2 hook switches the citation tree to 880bf114, so each run starts from bd37c52a again;
    # registering the originals with monkeypatch restores the file-based cite_ok after the test
    monkeypatch.setattr(H.ag, "cite_ok", H.ag.cite_ok)
    monkeypatch.setattr(validate, "cite_ok", validate.cite_ok)
    try:
        cg.install(H.ag, validate, "bd37c52a")
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("OCMA_REPO with jaxfne commits bd37c52a/880bf114 not available")
    monkeypatch.setattr(H, "R2_CITE_HOOK", lambda: "git %s, %d tree paths" % cg.use("880bf114"))


def _run(tmp_path, monkeypatch, capsys, bump):
    r2 = tmp_path / "r2"
    shutil.copytree(H.R2, r2)
    fam_file = r2 / "glm" / "family_arm.json"
    fam = json.loads(fam_file.read_text(encoding="utf-8"))
    group = sorted(fam["delta"])[0]
    fam["delta"][group] += bump
    fam_file.write_text(json.dumps(fam), encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(H, "R2", r2)
    monkeypatch.setattr(H, "H6", out)
    monkeypatch.setattr(H, "log", [])
    capsys.readouterr()
    status = H.main()
    stdout = capsys.readouterr().out
    summary = [s for s in stdout.splitlines() if s.startswith("SUMMARY")]
    assert len(summary) == 1, "fixture: one SUMMARY line"
    assert "uncited set null 46 (receipt 46)" in stdout, "fixture: the full council must run on the bd37c52a tree"
    return status, summary[0], stdout


def test_unperturbed_run_reports_the_delta_match(tmp_path, monkeypatch, capsys):
    status, summary, _ = _run(tmp_path, monkeypatch, capsys, 0.0)
    assert status == 0
    assert "delta matches family_arm.json" in summary


def test_delta_mismatch_is_not_reported_as_a_match(tmp_path, monkeypatch, capsys):
    status, summary, stdout = _run(tmp_path, monkeypatch, capsys, 1e-6)
    assert status == 3 and "STOP: r2 delta" in stdout, "fixture: the perturbed delta must fail the stop check"
    assert "delta matches family_arm.json" not in summary
    assert "delta does not match family_arm.json" in summary
