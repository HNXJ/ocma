"""validate.py must refuse input it cannot validate instead of passing it with 0 records."""
import importlib.util
import json
import os
import pathlib
import runpy
import subprocess
import sys

import pytest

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


NULLS = {"line": 3, "scores": dict.fromkeys(validate.KEYS), "evidence": {}}


@pytest.mark.parametrize("papers", [["x"], [1], [{**NULLS, "scores": None}], [{**NULLS, "evidence": ["README.md:1"]}],
                                    [{**NULLS, "evidence": {"Scored": ["README.md:1"]}}], [{**NULLS, "line": None}],
                                    [{**NULLS, "line": "3"}], [NULLS, NULLS]])
def test_a_record_that_cannot_be_judged_is_unreadable_not_a_traceback(tmp_path, capsys, papers):
    assert validate.main([_write(tmp_path, "r.json", {"papers": papers})]) == 2
    assert "unreadable" in capsys.readouterr().out


def test_only_the_values_of_the_scale_are_scores():
    assert all(validate.valid_score(v) for v in (None, -1, -1.0, -0.6, 0, 0.2, 0.6, 1, 1.0))
    assert not any(validate.valid_score(v) for v in (0.37, 0.5, -0.2, 2, True, "1", float("nan")))


@pytest.mark.parametrize("factor", sorted(validate.PAPER_OK))
@pytest.mark.parametrize("text, problems", [(None, 1), (" ", 1), ("Sec. 2", 0)])
def test_a_new_council_gives_evidence_for_a_paper_factor(tmp_path, capsys, factor, text, problems):
    """HN's ruling of 2026-12-22 (P-8): the paper may be the evidence, nothing may not."""
    import agreement
    import summarize
    f = _write(tmp_path, "rA.json", {"papers": [{**NULLS, "scores": {**NULLS["scores"], factor: 1}, "evidence": {factor: text}}]})
    assert validate.main([f]) == problems
    got = capsys.readouterr()
    assert (f"{factor!r}=1 without any evidence" in got.out) == bool(problems) and not got.err
    scores, nulled = agreement.load(f)
    assert (scores[3][factor], nulled) == ((None, 1) if problems else (1, 0))
    assert summarize.main([f]) == 0
    assert f"uncited scores set null: {problems}" in capsys.readouterr().out


def test_only_the_two_archived_files_keep_their_bare_paper_scores(tmp_path, capsys):
    import agreement
    council = pathlib.Path(__file__).resolve().parents[1] / "council"
    files = [f for f in council.rglob("r?*.json") if f.name.startswith(("rA", "rB", "rC", "rG"))]
    assert len(files) >= 19
    assert sorted(str(f.relative_to(council)) for f in files if validate.bare_paper_ok(f)) == ["full/rA.json", "full/rB.json"]
    for name, bare in (("rA.json", 3), ("rB.json", 4)):
        f = council / "full" / name
        validate.main([str(f)])
        got = capsys.readouterr()
        assert f"{bare} score(s)" in got.err and "without any evidence" not in got.out
        kept = agreement.load(f)[0]
        data = json.loads(f.read_text(encoding="utf-8"))
        assert all(kept[p["line"]][k] == p["scores"][k] for p in data["papers"] for k in validate.PAPER_OK)
        edited = tmp_path / name
        edited.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))  # a checkout with other line ends is the same file
        assert validate.bare_paper_ok(edited)
        edited.write_bytes(f.read_bytes() + b"\n")
        validate.main([str(edited)])
        assert capsys.readouterr().out.count("without any evidence") == bare


def test_a_cited_file_needs_no_extension(tmp_path, monkeypatch):
    (tmp_path / "LICENSE").write_text("one\n", encoding="utf-8")
    monkeypatch.setattr(validate, "ROOT", tmp_path)
    assert validate.cite_ok("LICENSE:1") and not validate.cite_ok("LICENSE:2") and not validate.cite_ok("LICENCE:1")
    assert not validate.cite_ok("LICENSE:" + "1" * 5000)


def test_a_cited_file_is_read_once(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("x\n" * 9, encoding="utf-8")
    monkeypatch.setattr(validate, "ROOT", tmp_path)
    opened, real = [], pathlib.Path.open
    monkeypatch.setattr(pathlib.Path, "open", lambda self, *a, **k: (opened.append(self.name), real(self, *a, **k))[1])
    assert all(validate.cite_ok(f"a.py:{i}") for i in range(1, 10))
    assert opened == ["a.py"]


@pytest.mark.parametrize("tool", ["validate", "summarize", "agreement"])
def test_the_commands_refuse_to_guess_the_rated_repository(tmp_path, tool):
    here = pathlib.Path(__file__).resolve().parent
    line = json.loads((here.parent / "data" / "inventory.json").read_text(encoding="utf-8"))[0]["line"]
    for name in ("rA.json", "rA.rev.json"):
        _write(tmp_path, name, {"papers": [{**NULLS, "line": line}]})
    target = [str(tmp_path), "--draws", "1", "--out", str(tmp_path / "o")] if tool == "agreement" else [str(tmp_path / "rA.json")]
    env = {k: v for k, v in os.environ.items() if k != "OCMA_REPO"}
    for repo, code in ((None, 2), (str(tmp_path / "none"), 2), (str(tmp_path), 0)):
        done = subprocess.run([sys.executable, "-B", str(here / f"{tool}.py"), *target], cwd=tmp_path, text=True,
                              env={**env, **({"OCMA_REPO": repo} if repo else {})}, capture_output=True)
        assert done.returncode == code, (repo, done.stdout, done.stderr)
        assert code == 0 or "OCMA_REPO" in done.stderr


def test_the_jnwb_validator_refuses_to_guess_the_rated_repository(tmp_path):
    """Run from a folder that happens to hold a README.md, a citation to it must not pass for one to jnwb."""
    here = pathlib.Path(__file__).resolve().parents[2] / "jnwb" / "tools" / "validate.py"
    keys = runpy.run_path(str(here))["KEYS"]
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    rec = {"unit": "U1", "scores": {k: 1 for k in keys}, "evidence": {k: "README.md:1" for k in keys}}
    target = _write(tmp_path, "jnwb.json", {"units": [rec]})
    env = {k: v for k, v in os.environ.items() if k != "OCMA_REPO"}
    jnwb = tmp_path / "rated"
    (jnwb / "jnwb").mkdir(parents=True)
    (jnwb / "jnwb" / "__init__.py").write_text("", encoding="utf-8")
    (jnwb / "README.md").write_text("x\n", encoding="utf-8")
    # tmp_path is a folder with a README.md but no jnwb package, as a checkout of another rated repository would be
    for repo, code in ((None, 2), (str(tmp_path / "none"), 2), (str(tmp_path / "README.md"), 2), (str(tmp_path), 2), (str(jnwb), 0)):
        done = subprocess.run([sys.executable, "-B", str(here), str(target)], cwd=tmp_path, text=True,
                              env={**env, **({"OCMA_REPO": repo} if repo else {})}, capture_output=True)
        assert done.returncode == code, (repo, done.stdout, done.stderr)
        assert code == 0 or "OCMA_REPO" in done.stderr


def _rater(key="papers", line=3):
    return {key: [{"line": line, "unit": line, "scores": {}, "evidence": {}}]}


@pytest.mark.parametrize("result, code", [
    ({"first": [_rater()], "second": [_rater()]}, 0),
    ({"result": {"batches": [{"first": [_rater()], "second": [_rater()]}]}}, 0),
    ({"batches": [None, {"first": [_rater()], "second": [_rater()]}]}, 1),
    ({"batches": [{"first": [_rater(), None], "second": [_rater(), _rater()]}]}, 1),
    ({"first": [_rater(), None], "second": []}, 1),
    ({"first": [_rater()]}, 1),
    ({"batches": [{"first": [_rater()]}]}, 1),
    ({"batches": [{"first": [_rater()] * 2, "second": [_rater()] * 2}, {"first": [_rater()], "second": [_rater()]}]}, 1),
    ({"first": [], "second": []}, 2),
    ({"batches": [None]}, 2),
    ({"batches": []}, 2),
    ({"batches": ["x"]}, 2),
    ({"first": [_rater()], "second": 5}, 2),
    ({"batches": [{"first": [_rater("units")], "second": []}]}, 2),
    ({"first": [_rater("units")], "second": []}, 2),
    ({"result": "text"}, 2),
    ({"result": None}, 2),
    ([], 2),
])
def test_split_council_writes_what_it_read_or_says_what_is_missing(tmp_path, capsys, result, code):
    import split_council
    assert split_council.main(_write(tmp_path, "w.json", result), tmp_path / "out") == code
    assert code != 2 or not (tmp_path / "out").exists()
    if "units" in json.dumps(result) and code == 2:
        assert "collect_round.py" in capsys.readouterr().out


def test_split_council_reports_a_missing_file(tmp_path):
    import split_council
    assert split_council.main(tmp_path / "none.json", tmp_path / "out") == 2


def test_collect_round_counts_a_packet_council_js_lost(tmp_path):
    """method/council.js returns null for a packet whose agents failed."""
    import collect_round
    good = {"units": [3], "first": [_rater("units")], "second": [_rater("units")]}
    src = _write(tmp_path, "w.json", {"mode": "rate", "batches": [None, good]})
    assert collect_round.main(src, tmp_path / "out") == 1
    assert len(json.loads((tmp_path / "out/rA.json").read_text())["papers"]) == 1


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
    assert not mod.valid_score(0.37) and mod.valid_score(-0.6)
    for units in ([], ["x"], [{**rec, "scores": None}], [{**rec, "unit": None}], [rec, rec], [{**rec, "evidence": {"Scored": [1]}}]):
        assert mod.main([_write(tmp_path, "bad.json", {"units": units})]) == 2, units
    assert mod.main([_write(tmp_path, "list.json", [rec])]) == 2
    capsys.readouterr()
    for text, code in ((None, 1), (" ", 1), ("inventory row 3", 0)):  # a paper factor may cite the row, not nothing
        cited = {**rec, "scores": {**rec["scores"], "Named target": 1}, "evidence": {**rec["evidence"], "Named target": text}}
        assert mod.main([_write(tmp_path, "named.json", {"units": [cited]})]) == code, text
        assert ("'Named target'=1 without any evidence" in capsys.readouterr().out) == bool(code)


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
