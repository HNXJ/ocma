"""J24.2 rewords the scale and the citation rule of J24.1 and leaves its factors, groups and decision rule alone."""
import re
from pathlib import Path

from validate import KEYS, PAPER_OK

CASE = Path(__file__).resolve().parents[1]
FROZEN, NEW = ((CASE / name).read_text(encoding="utf-8") for name in ("glossary.md", "glossary_j24.2.md"))
FACTOR = re.compile(r"^\| (\d+) \| ([^|]+) \| .*$", re.M)


def section(text, start, end):
    return text[text.index(start):text.index(end)]


def test_factors_groups_and_decision_rule_are_the_same():
    assert [m[2] for m in FACTOR.finditer(NEW)] == KEYS
    assert section(NEW, "## H1 ", "## Versions") == section(FROZEN, "## H1 ", "## Versions")


def test_a_failed_comparison_has_one_score_in_glossary_and_prompt():
    row = {score: next(line for line in NEW.splitlines() if line.startswith(f"| {score} |")) for score in ("-0.6", "-1.0")}
    assert "fails the paper's claim" in row["-0.6"]
    assert "fail" not in row["-1.0"] and "refused or withdrawn" in row["-1.0"]
    prompt = (CASE / "prompt_j24.2.md").read_text(encoding="utf-8")
    rule = " ".join(section(prompt, "\n5. ", "\n6. ").split())
    assert "scores -0.6, and so does a scored result that fails the paper's claim (factor 12)." in rule
    assert rule.count("-1.0") == 1


def test_glossary_prompt_and_validator_name_the_same_paper_factors():
    assert sorted(KEYS.index(k) + 1 for k in PAPER_OK) == [17, 18, 19, 20, 21]
    assert "for factors 17-21 it may cite the paper's page and figure instead" in " ".join(NEW.split())
    assert "17-20" not in section(NEW, "# OCMA", "## Versions")
    prompt = (CASE / "prompt_j24.2.md").read_text(encoding="utf-8")
    assert "Factors 17-21 may cite the paper" in section(prompt, "\n3. ", "\n4. ")
