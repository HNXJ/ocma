"""what_if.py on councils small enough to work out by hand, and its committed output against agreement.json's method."""
import json
from pathlib import Path

import pytest

from cases.jaxfne.council.stats import what_if as w

HERE = Path(__file__).resolve().parent


@pytest.mark.parametrize("scores, expected", [
    ([1.0, 0.6, 1.0], False),   # 0.4 apart is not more than 0.4
    ([0.6, 0.2, 0.2], False),   # neighbours on the scale
    ([0.6, 0.0, 0.6], True),
    ([-0.6, -1.0, -1.0], False),
    ([None, 0.0, 0.0], True),   # whether the factor applies at all
    ([None, None, None], False),
    ([0.2, 0.2, 0.2], False),
])
def test_contested_means_far_apart_or_split_on_null(scores, expected):
    assert w.contested(scores) is expected


def council(*raters):
    """One paper (line 7); each rater gives a dict of scores, every other factor is 0.2."""
    return [{7: {k: 0.2 for k in w.KEYS} | r} for r in raters]


def test_only_contested_cells_take_the_second_round():
    a, b = w.KEYS[0], w.KEYS[1]
    first = council({a: 1.0, b: 0.6}, {a: 0.0, b: 0.2}, {a: 1.0, b: 0.2})
    second = council({a: 1.0, b: 0.2}, {a: 1.0, b: 0.2}, {a: 1.0, b: 0.2})
    got = w.feedback_scope({"first": first, "second": second}, first, second, [7], {7: False})
    assert [got[k] for k in ("contested_cells", "other_cells", "contested_scores_changed", "other_scores_changed")] == [1, 23, 1, 1]
    kept = council({a: 1.0, b: 0.6}, {a: 1.0, b: 0.2}, {a: 1.0, b: 0.2})
    assert got["alpha_contested_only"] == w.results(kept, [7], {7: False})[0] != got["alpha_as_run"]


def test_a_failed_comparison_is_rescored_only_in_factor_12():
    f12, gap = w.FACTOR_12, w.KEYS[7]
    assert f12 == "Quantitative match"
    high = {k: 0.6 for k in w.KEYS} | {k: 1.0 for k in w.KEYS[8:12]}
    second = council(*[high | {f12: -1.0, gap: -1.0, w.KEYS[12]: 0.4}] * 3)
    got = w.failed_comparison(second, [7], {7: False})
    assert (got["scores"], got["papers"]) == (3, 1)
    # H2: (3 * 1.0 - 1.0 + 0.4 + 3 * 0.6) / 8 = 0.525 becomes 0.575; neither reaches 0.6
    assert got["actions_changed"] == {}
    second = council(*[high | {f12: -1.0}] * 3)
    # H2: (3 * 1.0 - 1.0 + 4 * 0.6) / 8 = 0.55 becomes 0.6
    assert w.failed_comparison(second, [7], {7: False})["actions_changed"] == {"7": ["core-check (build)", "core-check"]}


def test_the_committed_output_starts_from_the_published_agreement():
    full = json.loads((HERE / "what_if.json").read_text(encoding="utf-8"))["full"]
    assert full["papers"] == 88
    assert full["feedback_scope"]["alpha_as_run"] == {"H1": 0.939, "H2": 0.971, "H3": 0.941}  # cases/jaxfne/README.md
    assert full["feedback_scope"]["contested_cells"] + full["feedback_scope"]["other_cells"] == 88 * 24
