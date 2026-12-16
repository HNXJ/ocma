"""summarize.py must enforce validate's uncited-null and scale rules before summarizing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize  # noqa: E402
import validate  # noqa: E402


def test_summarize_enforces_uncited_null_and_prints_repo(tmp_path, capsys):
    inv = json.loads((Path(__file__).resolve().parents[1] / "data" / "inventory.json").read_text(encoding="utf-8"))
    line = next(r["line"] for r in inv if not r["dashboard"])
    scores = {k: None for k in validate.KEYS}
    scores["Scored"] = 1.0  # uncited non-zero outside PAPER_OK -> must become None before summarizing
    f = tmp_path / "rA.json"
    f.write_text(json.dumps({"papers": [{"line": line, "scores": scores, "evidence": {"Scored": "no locator"}}]}),
                 encoding="utf-8")
    assert summarize.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert f"repo: {validate.ROOT} (HEAD " in out
    assert "H2   n/a" in out
    assert "H2 +1.00" not in out


def test_summarize_rejects_out_of_scale(tmp_path, capsys):
    scores = {k: None for k in validate.KEYS}
    scores["Scored"] = 2.0
    f = tmp_path / "bad.json"
    f.write_text(json.dumps({"papers": [{"line": 3, "scores": scores, "evidence": {}}]}), encoding="utf-8")
    assert summarize.main([str(f)]) == 2
    out = capsys.readouterr().out
    assert "unreadable" in out and "out of scale" in out
