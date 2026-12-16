"""validate.py must refuse input it cannot validate instead of passing it with 0 records."""
import importlib.util
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validate  # noqa: E402


def _write(tmp_path, name, obj):
    f = tmp_path / name
    f.write_text(json.dumps(obj), encoding="utf-8")
    return str(f)


def _setup_repo(tmp_path):
    outside = tmp_path / "outside.py"
    outside.write_text("line 1\n", encoding="utf-8")
    root = tmp_path / "repo"
    (root / "sub").mkdir(parents=True)
    (root / "sub" / "File.py").write_text("ok\n", encoding="utf-8")
    return root, outside


def test_list_shaped_file_is_unreadable(tmp_path, capsys):
    assert validate.main([_write(tmp_path, "l.json", [{"line": 1}])]) == 2
    assert "unreadable" in capsys.readouterr().out


def test_file_without_papers_is_unreadable(tmp_path, capsys):
    assert validate.main([_write(tmp_path, "d.json", {"rows": []})]) == 2
    assert "unreadable" in capsys.readouterr().out


def test_empty_papers_list_is_unreadable(tmp_path):
    assert validate.main([_write(tmp_path, "e.json", {"papers": []})]) == 2


def test_null_scores_record_is_clean(tmp_path):
    rec = {"line": 3, "scores": {k: None for k in validate.KEYS}, "evidence": {}}
    assert validate.main([_write(tmp_path, "ok.json", {"papers": [rec]})]) == 0


def test_uncited_nonzero_score_is_a_problem(tmp_path):
    scores = {k: None for k in validate.KEYS}
    scores["Scored"] = 1
    rec = {"line": 3, "scores": scores, "evidence": {"Scored": "no locator"}}
    assert validate.main([_write(tmp_path, "bad.json", {"papers": [rec]})]) == 1


def test_cite_ok_rejects_parent_traversal_and_symlink_escape(tmp_path, monkeypatch):
    root, outside = _setup_repo(tmp_path)
    (root / "link.py").symlink_to(outside)
    monkeypatch.setattr(validate, "ROOT", root)
    assert validate.cite_ok("sub/File.py:1")
    assert not validate.cite_ok("../outside.py:1")
    assert not validate.cite_ok("sub/../../outside.py:1")
    assert not validate.cite_ok("link.py:1")


def test_cite_ok_requires_exact_case_component(tmp_path, monkeypatch):
    root, _ = _setup_repo(tmp_path)
    monkeypatch.setattr(validate, "ROOT", root)
    assert validate._exact_file(root, "sub/File.py") == root / "sub" / "File.py"
    assert validate._exact_file(root, "sub/file.py") is None
    assert not validate.cite_ok("sub/file.py:1")


def test_validate_rejects_bool_and_nonfinite_scores(tmp_path):
    for bad in (True, False, float("nan"), float("inf")):
        scores = {k: None for k in validate.KEYS}
        scores["Scored"] = bad
        rec = {"line": 3, "scores": scores, "evidence": {"Scored": "a.py:1"}}
        assert validate.main([_write(tmp_path, f"b_{bad}.json", {"papers": [rec]})]) == 1


def test_validate_prints_root_and_head(tmp_path, monkeypatch, capsys):
    root, _ = _setup_repo(tmp_path)
    monkeypatch.setattr(validate, "ROOT", root)
    rec = {"line": 3, "scores": {k: None for k in validate.KEYS}, "evidence": {}}
    assert validate.main([_write(tmp_path, "ok.json", {"papers": [rec]})]) == 0
    out = capsys.readouterr().out
    assert f"repo: {root} (HEAD " in out


def test_jnwb_validate_guards_traversal_case_and_prints_repo(tmp_path, monkeypatch, capsys):
    jnwb_path = pathlib.Path(__file__).resolve().parents[2] / "jnwb" / "tools" / "validate.py"
    spec = importlib.util.spec_from_file_location("jnwb_validate", jnwb_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    root, outside = _setup_repo(tmp_path)
    (root / "link.py").symlink_to(outside)
    monkeypatch.setattr(mod, "ROOT", root)
    assert mod.cite_ok("sub/File.py:1")
    assert not mod.cite_ok("../outside.py:1")
    assert not mod.cite_ok("link.py:1")
    assert mod._exact_file(root, "sub/file.py") is None
    rec = {"unit": "U1", "scores": {k: None for k in mod.KEYS}, "evidence": {}}
    f = _write(tmp_path, "jnwb.json", {"units": [rec]})
    assert mod.main([f]) == 0
    assert f"repo: {root} (HEAD " in capsys.readouterr().out


def test_resolve_root_prefers_env_and_avoids_cwd_prefix(tmp_path, monkeypatch):
    env_repo = tmp_path / "env_repo"
    env_repo.mkdir()
    assert validate.resolve_root({"OCMA_REPO": str(env_repo)}) == env_repo.resolve()
    fb = tmp_path / "fb_repo"
    fb.mkdir()
    monkeypatch.setattr(validate, "DEFAULT_REPOS", ("/nonexistent/jaxfne", str(fb)))
    assert validate.resolve_root({}) == fb.resolve()
    monkeypatch.setattr(validate, "DEFAULT_REPOS", ("/nonexistent/jaxfne",))
    assert validate.resolve_root({}) == pathlib.Path("/nonexistent/jaxfne")
