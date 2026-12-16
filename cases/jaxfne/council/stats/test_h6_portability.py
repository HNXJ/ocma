"""Portability tests for h6_audit and h6_cite_git path resolution across Linux and Windows."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import h6_audit as H  # noqa: E402
import h6_cite_git as cg  # noqa: E402


def test_h6_audit_paths_are_repo_relative():
    assert H.COUNCIL == H.H6.parent
    assert H.TOOLS == H.H6.parents[1] / "tools"
    assert H.R2 == H.COUNCIL / "r2"
    assert (H.COUNCIL / "full").is_dir()
    assert (H.TOOLS / "agreement.py").is_file()


def test_h6_cite_git_resolves_ocma_repo_env_and_fallback(tmp_path, monkeypatch):
    custom = tmp_path / "jaxfne_env"
    assert cg.resolve_repo(env={"OCMA_REPO": str(custom)}) == str(custom)

    fallback = tmp_path / "jaxfne_fallback"
    fallback.mkdir()
    missing = tmp_path / "does_not_exist"
    monkeypatch.setattr(cg, "DEFAULT_REPOS", (str(missing), str(fallback)))
    assert cg.resolve_repo(env={}) == str(fallback)


def test_h6_cite_git_batch_resets_when_repo_changes(monkeypatch):
    class FakeProc:
        def __init__(self, repo):
            self.repo = repo
            self.terminated = False

        def poll(self):
            return None

        def terminate(self):
            self.terminated = True

        def wait(self, timeout=None):
            return 0

    spawned = []

    def fake_popen(cmd, **kwargs):
        p = FakeProc(cmd[2])
        spawned.append(p)
        return p

    monkeypatch.setattr(cg.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(cg, "_proc", None)
    monkeypatch.setattr(cg, "_proc_repo", None)
    monkeypatch.setattr(cg, "REPO", "/repo/one")
    first = cg._batch()
    assert first is cg._batch()
    monkeypatch.setattr(cg, "REPO", "/repo/two")
    second = cg._batch()
    assert second is not first
    assert first.terminated
    assert [p.repo for p in spawned] == ["/repo/one", "/repo/two"]


def test_h6_audit_prints_citation_source_without_mutating_log(monkeypatch, capsys):
    monkeypatch.setattr(H, "log", [])
    H.print_citation_source()
    out = capsys.readouterr().out
    assert "repo:" in out
    assert H.log == []
