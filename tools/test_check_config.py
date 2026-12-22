"""Tests for check_config.py: the real configs pass, each planted defect is caught."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_config  # noqa: E402

CONFIGS = sorted((check_config.ROOT / "configs").glob("ocma-*.json"))


def test_every_committed_config_is_clean():
    assert CONFIGS, "fixture must find at least one config"
    for p in CONFIGS:
        assert check_config.problems(p) == [], p


def _planted(tmp_path, edit):
    c = json.loads(CONFIGS[0].read_text(encoding="utf-8"))
    edit(c)
    p = tmp_path / f"{c['id']}.json"
    p.write_text(json.dumps(c), encoding="utf-8")
    return check_config.problems(p)


def test_round_size_outside_8_to_16_is_caught(tmp_path):
    def e(c):
        c["round"]["agents_max"] = 17
    assert any("round.agents_max" in x for x in _planted(tmp_path, e))
    assert any("round.agents_max" in x for x in _planted(tmp_path, lambda c: c["round"].update(agents_max=7)))


def test_a_round_needs_no_minimum_because_no_script_reads_one(tmp_path):
    assert _planted(tmp_path, lambda c: c["round"].pop("agents_min", None)) == []
    assert "agents_min" not in json.loads((check_config.ROOT / "configs/ocma-jnwb.json").read_text(encoding="utf-8"))["round"]


def test_unresolved_glossary_is_caught(tmp_path):
    def e(c):
        c["ontology"]["glossary"] = "cases/none/glossary.md"
    assert any("ontology.glossary" in x for x in _planted(tmp_path, e))


def test_frozen_without_validator_is_caught(tmp_path):
    def e(c):
        c["ontology"]["frozen"], c["validator"] = True, None
    assert any("frozen" in x for x in _planted(tmp_path, e))


RUNNER = next((p for p in CONFIGS if "runner" in json.loads(p.read_text(encoding="utf-8"))), None)


def _planted_runner(tmp_path, edit):
    assert RUNNER, "fixture must find a config with a runner block"
    c = json.loads(RUNNER.read_text(encoding="utf-8"))
    edit(c["runner"])
    p = tmp_path / f"{c['id']}.json"
    p.write_text(json.dumps(c), encoding="utf-8")
    return check_config.problems(p)


def test_runner_group_gap_is_caught(tmp_path):
    def e(r):
        r["groups"]["H3"] = [18, 24]
    assert any("runner.groups" in x for x in _planted_runner(tmp_path, e))


def test_runner_paper_ok_outside_keys_is_caught(tmp_path):
    def e(r):
        r["paper_ok"] = r["paper_ok"] + ["Not a key"]
    assert any("runner.paper_ok" in x for x in _planted_runner(tmp_path, e))


def test_runner_raters_above_round_max_is_caught(tmp_path):
    def e(r):
        r["raters_per_unit"] = 17
    assert any("runner.raters_per_unit" in x for x in _planted_runner(tmp_path, e))


def test_tooling_inside_rated_tree_is_caught(tmp_path):
    def e(c):
        c["tooling_outside_rated_tree"] = False
    assert any("tooling" in x for x in _planted(tmp_path, e))


def _base():
    return json.loads(CONFIGS[0].read_text(encoding="utf-8"))


def _run(tmp_path, cfg):
    p = tmp_path / f"{CONFIGS[0].stem}.json"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    return check_config.problems(p)


def _set(c, path, value):
    *head, last = path
    d = c
    for k in head:
        d = d[k]
    d[last] = value
    return c


# Malformed values of schema fields: each must come back as a finding naming the field, never an exception.
# The duplicate-keys row is a control: the code already reports it, so it passes on the unmodified code.
MALFORMED = [
    (("round",), None, "round"),
    (("ontology",), [], "ontology"),
    (("ontology", "core"), 5, "ontology.core"),
    (("case",), 5, "case"),
    (("prompt",), 5, "prompt"),
    (("validator",), 5, "validator"),
    (("prompt",), "  ", "prompt"),
    (("agreement",), [], "agreement"),
    (("agreement", "shuffles"), "1000", "agreement.shuffles"),
    (("modes",), None, "modes"),
    (("runner",), "x", "runner"),
    (("runner", "keys"), 5, "runner.keys"),
    (("runner", "keys"), [["A"]], "runner.keys"),
    (("runner", "keys"), ["A", "A"], "runner.keys"),
    (("runner", "groups"), [[1, 8]], "runner.groups"),
    (("runner", "groups", "H1"), 5, "runner.groups"),
    (("runner", "groups", "H1"), [1], "runner.groups"),
    (("runner", "paper_ok"), None, "runner.paper_ok"),
    (("agreement", "feedback_spread"), None, "agreement.feedback_spread"),
    (("agreement", "feedback_spread"), float("nan"), "agreement.feedback_spread"),
    (("ontology", "version"), None, "ontology.version"),
    (("round", "effort"), None, "round.effort"),
    (("round", "model"), "claude-", "round model"),
    (("round", "model"), "claude-latest", "round model"),
    (("round", "model"), "claude-instant-1.2", "round model"),
    (("modes", "rate"), None, "modes.rate"),
    (("modes", "work"), None, "modes.work"),
    (("modes", "work", "peer_scorers"), None, "modes.work.peer_scorers"),
    (("modes", "work", "peer_scorers"), 17, "modes.work.peer_scorers"),
    (("case",), "", "case"),
    (("case",), "../..", "case"),
    (("case",), "/tmp", "case"),
    (("case",), "a\0b", "case"),
    (("ontology", "core"), "/etc/hostname", "ontology.core"),
    (("prompt",), "/etc/hostname", "prompt"),
]


@pytest.mark.parametrize("path, value, field", MALFORMED)
def test_malformed_field_is_a_finding_not_an_exception(tmp_path, path, value, field):
    res = _run(tmp_path, _set(_base(), path, value))
    assert any(field in x for x in res), res


def test_top_level_not_an_object_is_a_finding(tmp_path):
    res = _run(tmp_path, 5)
    assert any("object" in x for x in res), res


def test_a_number_too_large_for_a_float_is_still_compared(tmp_path):
    assert _run(tmp_path, _set(_base(), ("agreement", "shuffles"), 10**400)) == []


def test_huge_group_range_is_rejected_without_being_built():
    assert any("cover factors" in p for p in check_config.runner_problems({"keys": ["k"], "groups": {"g": [1, 10**15]}}, 1))


@pytest.mark.parametrize("value", ["contsted", "", None, True])
def test_feedback_scope_other_than_contested_is_a_finding(tmp_path, value):
    res = _run(tmp_path, _set(_base(), ("agreement", "feedback_scope"), value))
    assert any("agreement.feedback_scope" in x for x in res), res


def test_feedback_scope_is_taken_by_jnwb_and_not_by_the_frozen_jaxfne():
    scope = {p.stem: json.loads(p.read_text(encoding="utf-8"))["agreement"].get("feedback_scope", "absent") for p in CONFIGS}
    assert (scope["ocma-jnwb"], scope["ocma-jaxfne"]) == ("contested", "absent")
