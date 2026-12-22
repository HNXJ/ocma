"""Known cases for agreement.alpha and load() integrity rules.

Run: python -m pytest cases/jaxfne/tools/test_agreement.py
"""
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agreement as ag  # noqa: E402
from agreement import alpha  # noqa: E402
import validate  # noqa: E402


def naive(matrix):
    units = [[v for v in u if v is not None] for u in matrix]
    units = [u for u in units if len(u) >= 2]
    n = sum(len(u) for u in units)
    do = sum(sum((a - b) ** 2 for i, a in enumerate(u) for j, b in enumerate(u) if i != j) / (len(u) - 1)
             for u in units) / n
    vals = [v for u in units for v in u]
    de = sum((a - b) ** 2 for i, a in enumerate(vals) for j, b in enumerate(vals) if i != j) / (n * (n - 1))
    return 1 - do / de


def test_perfect():
    assert alpha([[1, 1, 1], [0, 0, None], [-1, -1, -1]]) == 1


def test_matches_pairwise_definition():
    rng = random.Random(3)
    m = [[rng.choice([-1, 0, 0.2, 0.6, 1, None]) for _ in range(3)] for _ in range(40)]
    assert abs(alpha(m) - naive(m)) < 1e-12


@pytest.mark.parametrize("value", [-1, -0.6, 0, 0.2, 0.6, 1])
def test_equal_scores_leave_alpha_undefined_whatever_the_value_and_count(value):
    for n in range(1, 60):
        assert alpha([[value] * 3] * n) is None, n


def test_random_near_zero():
    rng = random.Random(5)
    m = [[rng.choice([-1, 0, 0.2, 0.6, 1]) for _ in range(3)] for _ in range(3000)]
    assert abs(alpha(m)) < 0.05


def test_load_sets_uncited_nonzero_to_none_and_counts_dropped(tmp_path, monkeypatch):
    monkeypatch.setattr(ag, "cite_ok", lambda ev: ev == "ok.py:1")
    p1_scores = {k: None for k in validate.KEYS}
    p1_scores["Scored"] = 1
    p1_scores["Core gap"] = 1
    p1_scores["Named target"] = 1
    p1_scores["Publishable"] = 0
    p2_scores = {k: None for k in validate.KEYS}
    p2_scores["Scored"] = 1
    f = tmp_path / "rA.json"
    f.write_text(json.dumps({"papers": [
        {"line": 1, "scores": p1_scores, "evidence": {"Scored": "missing", "Core gap": "ok.py:1", "Named target": "Sec. 2"}},
        {"line": 2, "scores": p2_scores, "evidence": {"Scored": "missing"}},
    ]}), encoding="utf-8")

    out, dropped = ag.load(f, keep={1})
    assert dropped == 1
    assert set(out) == {1}
    assert out[1]["Scored"] is None
    assert out[1]["Core gap"] == 1
    assert out[1]["Named target"] == 1
    assert out[1]["Publishable"] == 0


LINES = [r["line"] for r in json.loads((Path(ag.__file__).parents[1] / "data" / "inventory.json").read_text(encoding="utf-8"))]


def _council(tmp_path, papers, names=("rA.json", "rB.json", "rA.rev.json", "rB.rev.json")):
    d = tmp_path / "council"
    d.mkdir(exist_ok=True)
    for name in names:
        (d / name).write_text(papers if isinstance(papers, str) else json.dumps({"papers": papers}), encoding="utf-8")
    return d


def _main(monkeypatch, tmp_path, d, *extra):
    monkeypatch.setattr(ag, "cite_ok", lambda text: True)
    monkeypatch.setattr(sys, "argv", ["agreement.py", str(d), "--draws", "2", "--out", str(tmp_path / "out"), *extra])
    return ag.main()


def _paper(line, value, **change):
    return {"line": line, "scores": {**dict.fromkeys(validate.KEYS, value), **change}, "evidence": {}}


def test_an_undefined_alpha_is_printed_and_written_not_a_crash(tmp_path, monkeypatch, capsys):
    assert _main(monkeypatch, tmp_path, _council(tmp_path, [_paper(LINES[0], 1), _paper(LINES[1], 1)])) == 0
    assert "alpha n/a" in capsys.readouterr().out
    assert json.loads((tmp_path / "out/agreement.json").read_text())["rounds"]["round1"]["H1"]["alpha"] is None


@pytest.mark.parametrize("papers", ["{", {"3": 1}, ["x"], [{"line": 3, "scores": None}], [{"scores": {}}],
                                    [{"line": 3, "scores": {"Scored": 1}}], [{"line": 10**6}]])
def test_input_that_cannot_be_read_exits_2_and_writes_nothing(tmp_path, monkeypatch, papers):
    if isinstance(papers, list) and papers[0] == {"line": 10**6}:
        papers = [_paper(10**6, 1)]  # a line the inventory does not have
    assert _main(monkeypatch, tmp_path, _council(tmp_path, papers)) == 2
    assert not (tmp_path / "out").exists()


def test_family_arm_prints_an_undefined_alpha(tmp_path, monkeypatch, capsys):
    import family_arm
    f = str(_council(tmp_path, [_paper(LINES[0], 1), _paper(LINES[1], 1)], ["rA.json"]) / "rA.json")
    (tmp_path / "lines.json").write_text(json.dumps(LINES[:2]), encoding="utf-8")
    monkeypatch.setattr(ag, "cite_ok", lambda text: True)
    monkeypatch.setattr(sys, "argv", ["family_arm.py", "--ref", f, f, "--arm", f, f, "--lines", str(tmp_path / "lines.json"), "--draws", "2"])
    assert family_arm.main() == 0
    assert "arm n/a" in capsys.readouterr().out


@pytest.mark.parametrize("papers, lines", [
    ("{", LINES[:1]), ([{**_paper(LINES[0], 1), "evidence": ["README.md:1"]}], LINES[:1]), ([1], LINES[:1]), ([{"scores": {}}], LINES[:1]),
    ([_paper(LINES[0], 1)] * 2, LINES[:1]), ([_paper(LINES[0], 0.37)], LINES[:1]), ([_paper(LINES[0], 1)], 5), ([_paper(LINES[0], 1)], [])])
def test_family_arm_exits_2_on_input_that_cannot_be_read(tmp_path, monkeypatch, papers, lines):
    import family_arm
    f = str(_council(tmp_path, papers, ["rA.json"]) / "rA.json")
    (tmp_path / "lines.json").write_text(json.dumps(lines), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["family_arm.py", "--ref", f, f, "--arm", f, f, "--lines", str(tmp_path / "lines.json"), "--draws", "2"])
    assert family_arm.main() == 2


def test_a_selection_that_matches_no_row_exits_2(tmp_path, monkeypatch):
    (tmp_path / "lines.json").write_text(json.dumps([str(LINES[0])]), encoding="utf-8")
    assert _main(monkeypatch, tmp_path, _council(tmp_path, [_paper(LINES[0], 1)]), "--lines", str(tmp_path / "lines.json")) == 2


def test_load_refuses_a_line_scored_twice_and_a_missing_factor(tmp_path):
    d = _council(tmp_path, [_paper(3, 1), _paper(3, 0)], ["rA.json"])
    with pytest.raises(ValueError, match="line 3 is scored twice"):
        ag.load(d / "rA.json")
    paper = _paper(3, 0)
    del paper["scores"]["Scored"]
    with pytest.raises(ValueError, match="'Scored' is missing"):
        ag.load(_council(tmp_path, [paper], ["rA.json"]) / "rA.json")


def test_load_enforces_scale(tmp_path):
    for bad in (2.0, -1.5, 0.37, True, "bad", float("nan")):
        scores = {k: None for k in validate.KEYS}
        scores["Scored"] = bad
        f = tmp_path / f"bad_{bad}.json"
        f.write_text(json.dumps({"papers": [{"line": 1, "scores": scores, "evidence": {"Scored": "ok.py:1"}}]}),
                     encoding="utf-8")
        with pytest.raises(ValueError, match="out of scale"):
            ag.load(f)


def test_agreement_main_prints_root_and_head(tmp_path, monkeypatch, capsys):
    data_dir = Path(__file__).resolve().parents[1] / "data"
    inv = json.loads((data_dir / "inventory.json").read_text(encoding="utf-8"))
    l1, l2 = inv[0]["line"], inv[1]["line"]
    # vary scores within every group so de != 0 and group_alpha returns finite floats
    s1 = {k: 1 for k in validate.KEYS}
    s2 = {k: -1 for k in validate.KEYS}
    for k in ("Emitter class", "Value pinned", "Named target"):
        s2[k] = 0
    s1["Core gap"] = 0
    ev = {k: "ok.py:1" for k in validate.KEYS}
    monkeypatch.setattr(ag, "cite_ok", lambda text: "ok.py:1" in (text or ""))
    payload = {"papers": [
        {"line": l1, "scores": s1, "evidence": ev},
        {"line": l2, "scores": s2, "evidence": ev},
    ]}
    cdir = tmp_path / "council"
    cdir.mkdir()
    for fname in ("rA.json", "rB.json", "rA.rev.json", "rB.rev.json"):
        (cdir / fname).write_text(json.dumps(payload), encoding="utf-8")
    out_dir = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["agreement.py", str(cdir), "--draws", "2", "--out", str(out_dir)])
    assert ag.main() == 0
    assert f"repo: {ag.ROOT} (HEAD " in capsys.readouterr().out
