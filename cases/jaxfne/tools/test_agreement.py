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


def test_load_enforces_scale(tmp_path):
    for bad in (2.0, -1.5, True, "bad", float("nan")):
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
