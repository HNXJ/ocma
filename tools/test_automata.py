"""Unit and adversarial tests for ocma-automata."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

AUTOMATA_DIR = Path(__file__).resolve().parent
if str(AUTOMATA_DIR) not in sys.path:
    sys.path.insert(0, str(AUTOMATA_DIR))

import automata as au  # noqa: E402
import pytest  # noqa: E402

au.configure_owner_aliases(("pi", "lead", "owner"))


@pytest.fixture(autouse=True)
def _default_test_owner_aliases(monkeypatch):
    monkeypatch.setenv("OCMA_OWNER_ALIASES", "pi,lead,owner")
    au.configure_owner_aliases(("pi", "lead", "owner"))
    yield
    au.configure_owner_aliases()


def test_vote_selects_highest_non_vetoed_score() -> None:
    opts = [
        au.Option("A", "Small reversible fix", reversible=True, estimated_cost=1.0),
        au.Option("B", "Rewrite everything", reversible=True, estimated_cost=5.0),
    ]
    ballots = [
        au.Ballot("planner", "A", 86, "Smallest passing change"),
        au.Ballot("critic", "A", 82, "Zero regressions identified"),
        au.Ballot("verifier", "A", 88, "Easy to test"),
        au.Ballot("planner", "B", 70, "High scope"),
        au.Ballot("critic", "B", 55, "Unjustified churn"),
        au.Ballot("verifier", "B", 60, "Harder to verify"),
    ]
    res = au.vote_options(opts, ballots)
    assert res["outcome"] == "SELECTED"
    assert res["winner"] == "A"
    assert res["standings"][0]["mean_score"] == 85.3333


def test_hard_veto_and_owner_reserved_cannot_be_outvoted() -> None:
    opts = [
        au.Option("A", "Push main unasked", owner_reserved=True),
        au.Option("B", "Stage on dev with gate"),
    ]
    ballots = [
        au.Ballot("planner", "A", 100, "Fastest path"),
        au.Ballot("critic", "A", 100, "Wait — owner reserved", veto=True, veto_reason="main push requires PI"),
        au.Ballot("planner", "B", 84, "Follows rules"),
        au.Ballot("critic", "B", 88, "Safe and reversible"),
    ]
    res = au.vote_options(opts, ballots)
    assert res["outcome"] == "SELECTED"
    assert res["winner"] == "B"
    vetoed_a = [r for r in res["standings"] if r["option_id"] == "A"][0]
    assert vetoed_a["vetoed"] is True and len(vetoed_a["vetoes"]) == 2


def test_tie_break_prefers_higher_min_then_reversible_then_cost() -> None:
    opts = [
        au.Option("A", "Wide variance", reversible=True, estimated_cost=1.0),
        au.Option("B", "Steady consensus", reversible=True, estimated_cost=2.0),
    ]
    ballots = [
        au.Ballot("v1", "A", 100, "Great"),
        au.Ballot("v2", "A", 60, "Risky"),
        au.Ballot("v1", "B", 80, "Solid"),
        au.Ballot("v2", "B", 80, "Solid"),
    ]
    res = au.vote_options(opts, ballots)
    assert res["winner"] == "B"

    opts2 = [
        au.Option("X", "Irreversible", reversible=False, estimated_cost=0.5),
        au.Option("Y", "Reversible", reversible=True, estimated_cost=2.0),
    ]
    ballots2 = [
        au.Ballot("v1", "X", 85, "Good"),
        au.Ballot("v1", "Y", 85, "Good"),
    ]
    assert au.vote_options(opts2, ballots2)["winner"] == "Y"


def test_malformed_and_incomplete_ballots_fail_closed() -> None:
    opts = [au.Option("A", "One"), au.Option("B", "Two")]
    for bad in (
        {"voter": "v1", "option_id": "A", "score": 105, "rationale": "too high"},
        {"voter": "v1", "option_id": "A", "score": -1, "rationale": "negative"},
        {"voter": "v1", "option_id": "A", "score": 80, "rationale": ""},
        {"voter": "v1", "option_id": "A", "score": True, "rationale": "bool"},
        {"voter": "v1", "option_id": "A", "score": 80, "rationale": "bad veto", "veto": True},
    ):
        try:
            au.Ballot.from_dict(bad)
            raise AssertionError(f"Should have failed: {bad}")
        except au.AutomataError:
            pass

    # Incomplete coverage
    try:
        au.vote_options(
            opts,
            [au.Ballot("v1", "A", 80, "ok"), au.Ballot("v1", "B", 70, "ok"), au.Ballot("v2", "A", 75, "ok")],
        )
        raise AssertionError("Should reject incomplete ballot coverage")
    except au.AutomataError:
        pass


def test_state_machine_seal_and_creative_inspection() -> None:
    # Empty actionable stacks -> CHECKPOINT_SEAL (NOT idle!)
    st = au.AutomataState(grand_goal="Best ocma-automata", state="SYNC_STACKS")
    nxt, _ = au.next_transition(st)
    assert nxt == "CHECKPOINT_SEAL"

    # Seal requires checkpoint_sha
    st.state = "CHECKPOINT_SEAL"
    try:
        au.next_transition(st)
        raise AssertionError("Expected AutomataError without checkpoint_sha")
    except au.AutomataError:
        pass

    nxt, _ = au.next_transition(st, checkpoint_sha="abc12345def")
    assert nxt == "CREATIVE_INSPECT"

    # Admitted creative proposal loops back to SYNC_STACKS
    st.state = "CREATIVE_INSPECT"
    nxt, _ = au.next_transition(st, creative_proposals_admitted=[{"option_id": "C1", "lens": "style"}])
    assert nxt == "SYNC_STACKS"

    # No admitted proposal + no owner-blocked -> COMPLETE
    nxt, _ = au.next_transition(st, creative_proposals_admitted=[])
    assert nxt == "COMPLETE"

    # Owner-blocked items remain -> ALL_REMAINING_OWNER_BLOCKED
    st.open_owner_blocked = ["P-1"]
    nxt, _ = au.next_transition(st, creative_proposals_admitted=[])
    assert nxt == "ALL_REMAINING_OWNER_BLOCKED"

    # Max creative cycles guard stops infinite busywork
    st.state = "CHECKPOINT_SEAL"
    st.creative_cycles = st.max_creative_cycles
    st.open_owner_blocked = []
    nxt, _ = au.next_transition(st, checkpoint_sha="abc12345def")
    assert nxt == "COMPLETE"

    # Budget exhaustion stops immediately
    st.budget_remaining = 0.0
    assert au.next_transition(st)[0] == "RESOURCES_EXHAUSTED"


def test_parse_jstack_and_ledger() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        art = root / "artifacts"
        art.mkdir()
        (art / "open_stack.md").write_text(
            "| ID | Sev | Symptom | Evidence | Fix |\n"
            "|---|---|---|---|---|\n"
            "| P-1 | blocker | Needs owner ruling | e | t1 |\n"
            "| P-2 | major | Broken helper test | e | t2 |\n",
            encoding="utf-8",
        )
        (art / "todo_stack.md").write_text(
            "# todo\n"
            "- task-fix Fix helper test\n"
            "## Waiting on PI\n"
            "- task-signoff Approve release\n",
            encoding="utf-8",
        )
        parsed = au.parse_jstack(root)
        assert parsed["open_actionable"] == ["P-2"]
        assert parsed["open_owner_blocked"] == ["P-1"]
        assert parsed["todo_actionable"] == ["task-fix Fix helper test"]
        assert parsed["todo_owner_blocked"] == ["task-signoff Approve release"]

        ledger = root / "automata_log.jsonl"
        au.append_ledger(ledger, {"event": "test", "ok": True})
        au.append_ledger(ledger, {"event": "test2", "ok": True})
        lines = ledger.read_text(encoding="utf-8").splitlines()
        assert len(lines) == 2 and json.loads(lines[0])["event"] == "test"


def test_rounding_floor_consistency_and_nested_waiting() -> None:
    # Unrounded mean 59.99996 rounds to 60.0 but must NOT pass floor 60.0
    opts = [au.Option("A", "Borderline")]
    bals = [au.Ballot("v1", "A", 59.99996, "Just below floor")]
    res = au.vote_options(opts, bals, accept_floor=60.0)
    assert res["standings"][0]["meets_floor"] is False
    assert res["outcome"] == "BELOW_FLOOR" and res["winner"] is None

    # NaN floor must fail closed
    try:
        au.vote_options(opts, bals, accept_floor=float("nan"))
        raise AssertionError("Expected AutomataError for NaN floor")
    except au.AutomataError:
        pass

    # VOTE_DECISION requires vote_result
    st = au.AutomataState(grand_goal="g", state="VOTE_DECISION")
    try:
        au.next_transition(st)
        raise AssertionError("Expected AutomataError without vote_result")
    except au.AutomataError:
        pass

    # Nested subheading under Waiting on PI stays owner-blocked; [x] items are skipped
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        art = root / "artifacts"
        art.mkdir()
        (art / "todo_stack.md").write_text(
            "## Waiting on PI\n"
            "### Release\n"
            "- task-release Tag v1\n"
            "- [x] task-done Already finished\n"
            "## Ready\n"
            "- task-code Build feature\n",
            encoding="utf-8",
        )
        parsed = au.parse_jstack(root)
        assert parsed["todo_owner_blocked"] == ["task-release Tag v1"]
        assert parsed["todo_actionable"] == ["task-code Build feature"]

        # open_stack row linked to a Waiting-on-PI fix item is owner-blocked too
        (art / "open_stack.md").write_text(
            "| ID | Sev | Symptom | Evidence | Fix item |\n"
            "|---|---|---|---|---|\n"
            "| P-2 | major | Needs final sign-off | e | task-release |\n"
            "| P-3 | minor | Real bug | e | task-code |\n",
            encoding="utf-8",
        )
        parsed2 = au.parse_jstack(root)
        assert parsed2["open_owner_blocked"] == ["P-2"]
        assert parsed2["open_actionable"] == ["P-3"]


def test_rows_blocked_by_others_wait_and_are_not_actionable() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        art = root / "artifacts"
        art.mkdir()
        (art / "todo_stack.md").write_text(
            "## Items\n"
            "- task-notes Index the notes. Closes when: scan is clean. Blocked by: the `jaxfne` keeper on `host-a`.\n"
            "- task-chain Retire clones. Blocked by: task-notes.\n"
            "- task-rule Pick a name. Blocked by: Lead.\n"
            "- task-own Declare authors. Blocked by: project owner (declarations).\n"
            "- task-tag Tag it. Blocked by: `PI`.\n"
            "- task-bold Merge it. **Blocked by**: Lead.\n"
            "- task-last Was blocked by: none, then moved. Blocked by: Lead.\n"
            "- [ ] task-box Sync the box. Blocked by: the keeper.\n"
            "- task-free Fix the parser. Blocked by: none.\n"
            "- task-tick Fix the lexer. Blocked by: `none`.\n"
            "- task-dash Fix the linter. Blocked by: —\n"
            "- task-na Fix the docs. Blocked by: n/a.\n"
            "- task-nil Fix the names. Blocked by: nothing.\n"
            "- task-prose It was blocked by a lock, now gone.\n"
            "- task-quote The parser prints `Blocked by: <ids>` wrong.\n"
            "## Checklist\n"
            "- [ ] C-1 task-notes: closing check in task-notes.\n"
            "- [ ] C-2 task-rule: closing check in task-rule.\n"
            "- [ ] C-3 task-free: closing check in task-free.\n"
            "- [ ] C-4 task-box: closing check in task-box.\n",
            encoding="utf-8",
        )
        (art / "open_stack.md").write_text(
            "| ID | Sev | Symptom | Evidence | Fix item |\n"
            "|---|---|---|---|---|\n"
            "| P-1 | major | Notes unindexed | e | task-notes |\n"
            "| P-2 | major | Name undecided | e | task-rule |\n"
            "| P-3 | minor | Parser bug | e | task-free |\n",
            encoding="utf-8",
        )
        parsed = au.parse_jstack(root)

        def ids(key: str) -> list[str]:
            return [t.split(" Blocked")[0].split(":")[0].replace("[ ] ", "").split()[0] for t in parsed[key]]

        assert ids("todo_waiting") == ["task-notes", "task-chain", "task-box", "C-1", "C-4"], parsed["todo_waiting"]
        assert ids("todo_owner_blocked") == [
            "task-rule", "task-own", "task-tag", "task-bold", "task-last", "C-2",
        ], parsed["todo_owner_blocked"]
        assert ids("todo_actionable") == [
            "task-free", "task-tick", "task-dash", "task-na", "task-nil", "task-prose", "task-quote", "C-3",
        ], parsed["todo_actionable"]
        assert parsed["open_waiting"] == ["P-1"]
        assert parsed["open_owner_blocked"] == ["P-2"]
        assert parsed["open_actionable"] == ["P-3"]

    # Waiting items do not hold the loop open, are named in the reason, and never end as COMPLETE
    st = au.AutomataState(grand_goal="g", todo_waiting=["task-notes"])
    nxt, why = au.next_transition(st)
    assert nxt == "CHECKPOINT_SEAL" and "1 waiting" in why
    st.state = "CREATIVE_INSPECT"
    assert au.next_transition(st)[0] == "WAITING"
    st.state, st.creative_cycles = "CHECKPOINT_SEAL", st.max_creative_cycles
    assert au.next_transition(st, checkpoint_sha="abc12345def")[0] == "WAITING"
    st.todo_waiting, st.open_waiting = [], ["P-1"]
    assert au.next_transition(st, checkpoint_sha="abc12345def")[0] == "WAITING"
    st.open_owner_blocked = ["P-2"]
    assert au.next_transition(st, checkpoint_sha="abc12345def")[0] == "ALL_REMAINING_OWNER_BLOCKED"


def _cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = au.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


def _stacks(root: Path, todo: str | None = None, open_: str | None = None) -> Path:
    art = root / "artifacts"
    art.mkdir(exist_ok=True)
    for name, text in (("todo_stack.md", todo), ("open_stack.md", open_)):
        if text is not None:
            (art / name).write_text(text, encoding="utf-8")
    return root


def _kinds(parsed: dict[str, list[str]], stack: str = "todo") -> dict[str, str]:
    """item id -> kind, for one stack."""
    return {
        t.replace("*", "").replace("`", "").replace("[ ] ", "").split()[0]: kind
        for kind in ("actionable", "read_first", "owner_blocked", "waiting")
        for t in parsed.get(f"{stack}_{kind}", [])
    }


def test_status_without_stacks_is_an_error() -> None:  # L2
    with tempfile.TemporaryDirectory() as td:
        rc, out, err = _cli("status", "--repo", str(Path(td) / "typo"))
        assert rc != 0 and "CHECKPOINT_SEAL" not in out
        assert "open_stack.md" in err and "todo_stack.md" in err

        rc, out, err = _cli("status", "--repo", str(_stacks(Path(td), todo="# todo\n")))
        assert rc == 0
        assert any("open_stack.md" in w for w in json.loads(out)["warnings"]) and "open_stack.md" in err


def test_continuation_lines_and_owner_wording_fail_closed() -> None:  # L3
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="- task-cont send it.\n  Blocked by: PI.\n"
            "- task-sub send it. Blocked by: PI.\n  - draft the note\n"
            "- [x] task-done shipped\n  - step-of-done one\n\n    more on it\n"
            "- task-nocolon send it. Blocked by PI\n"
            "- task-on send it. Blocked on: PI\n"
            "- task-onbare send it, blocked on the keeper\n"
            "- task-nonefor x. Blocked by: none for code; PI for the push.\n"
            "- task-child x.\n  - send it. Blocked by: PI.\n"
            "- task-childfree x. Blocked by: the keeper.\n  - draft. Blocked by: none.\n"
            "- task-split x.\n  Blocked by:\n  - PI\n"
            "- task-wrap x. Blocked by:\n  PI.\n"
            "- task-twice x. Blocked by: PI.\n  Blocked by: none.\n"
            "- task-lazy send it.\nBlocked by: PI.\n"
            "- task-loose send it.\n\n  Blocked by: PI.\n"
            "- task-empty x. Blocked by:\n"
            "- task-was Was blocked by Lead, now lifted. Blocked by: none.\n"
            "- task-field It was blocked by: the keeper.\n"
            "- task-free x.\n  - step-of-free one\n  Blocked by: none.\n",
            open_="| ID | Sev | Symptom | Evidence | Fix item |\n|---|---|---|---|---|\n"
            "| P-1 | major | unsent | e | task-cont |\n",
        )
        parsed = au.parse_jstack(root)
        expected = dict.fromkeys(
            ["task-cont", "task-sub", "task-nocolon", "task-on", "task-nonefor", "task-child",
             "task-split", "task-wrap", "task-twice", "task-lazy", "task-loose", "task-was"], "owner_blocked",
        )
        expected.update(dict.fromkeys(["task-childfree", "task-empty", "task-field"], "waiting"))
        expected.update(dict.fromkeys(["task-onbare", "task-free"], "actionable"))  # no colon, no owner: prose
        assert _kinds(parsed) == expected, _kinds(parsed)
        assert parsed["open_owner_blocked"] == ["P-1"]


def test_links_to_a_nested_task_keep_its_block() -> None:  # L3: merging sub-bullets must not lose their ids
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="- Release group\n  - task-nested tag it. Blocked by: PI.\n"
            "- Closing checks\n  - [ ] C-1 task-nested: tag exists.\n",
            open_="| ID | Sev | Symptom | Evidence | Fix item |\n|---|---|---|---|---|\n"
            "| P-1 | major | untagged | e | task-nested |\n",
        )
        parsed = au.parse_jstack(root)
        assert parsed["open_owner_blocked"] == ["P-1"], parsed
        assert parsed["todo_owner_blocked"] == ["Release group", "Closing checks"], parsed


_ROWS = "| ID | Sev | Symptom | Evidence | Fix item |\n|---|---|---|---|---|\n"


def _parse(todo: str | None = None, rows: str | None = None) -> dict[str, list[str]]:
    with tempfile.TemporaryDirectory() as td:
        return au.parse_jstack(_stacks(Path(td), todo=todo, open_=None if rows is None else _ROWS + rows))


def test_owner_keywords_win_over_a_clause() -> None:  # review 1 and 7
    parsed = _parse(
        "- t-none Publish release. Owner-reserved. Blocked by: none\n"
        "- t-ci Publish, awaits owner sign-off. Blocked by: CI runner\n"
        "- t-colon Publish. Blocked: PI\n"
        "- t-waits Publish. Waits on PI.\n"
        "- t-needs Publish. Needs PI approval.\n"
        "- t-paren Publish. Blocked (PI)\n"
        "- t-pending Publish. Blocked pending PI\n"
        "- t-until Publish. Blocked until the owner rules\n"
        "- t-hyphen Publish. Blocked-by: PI\n"
        "- t-blockers Publish. Blockers: PI\n",
        "| P-1 | major | main push is owner-reserved | blocked by nothing | t-a |\n",
    )
    assert set(_kinds(parsed).values()) == {"owner_blocked"}, _kinds(parsed)
    assert parsed["open_owner_blocked"] == ["P-1"], parsed


def test_struck_text_is_not_a_fence() -> None:
    parsed = _parse("~~~old note~~~\n- t-a push main. Blocked by: PI.\n~~~\n- t-b in a fence\n~~~\n")
    assert _kinds(parsed) == {"t-a": "owner_blocked"}, parsed


def test_an_indented_heading_still_opens_its_section() -> None:  # review 2
    kinds = _kinds(_parse("- t-a ok\n ## Waiting on PI\n- t-b push main\n"))
    assert kinds == {"t-a": "actionable", "t-b": "owner_blocked"}, kinds
    assert _parse("- t-a ok\nand more\n")["todo_actionable"] == ["t-a ok"]  # an item is shown by its first line
    kinds = _kinds(_parse("- t-a ok\n ## Notes\n  Blocked by: PI.\n"))
    assert kinds == {"t-a": "owner_blocked"}, kinds


def test_an_owner_listed_after_another_blocker_is_kept() -> None:  # review 3
    kinds = _kinds(_parse(
        "- t-empty Push\n  Blocked by:\n  - CI runner\n  - PI\n"
        "- t-comma Push\n  Blocked by: Alice,\n  - PI\n"
    ))
    assert kinds == {"t-empty": "owner_blocked", "t-comma": "owner_blocked"}, kinds


def test_colonless_prose_without_an_owner_is_not_a_block() -> None:  # review 4
    parsed = _parse(
        "- t-ui Fix the UI thread blocked by synchronous IO.\n",
        "| P-2 | major | the event loop is blocked on a sync call | x.py | t-x |\n",
    )
    assert _kinds(parsed) == {"t-ui": "actionable"} and parsed["open_actionable"] == ["P-2"], parsed


def test_a_none_clause_does_not_reach_later_fields() -> None:  # review 5
    kinds = _kinds(_parse(
        "- t-closes Fix typo. Blocked by: none. Closes when: PI accepts.\n"
        "- t-gloss Fix typo. Blocked by: nothing (PI ruled 2026-12-22).\n"
        "- t-split Fix typo. Blocked by: none for code. PI for the push.\n"
        "- t-later Fix typo. Blocked by: none for code (PI for the push).\n"
        "- t-paren Fix typo. Blocked by: none (PI for the push).\n"
    ))
    assert kinds == {
        "t-closes": "read_first", "t-gloss": "read_first", "t-split": "owner_blocked", "t-later": "owner_blocked",
        "t-paren": "owner_blocked",
    }, kinds


def test_a_prose_fix_cell_does_not_inherit_a_block() -> None:  # review 6
    parsed = _parse("- Fix the paper. Blocked by: Alice\n", "| P-3 | major | parser bug | x | Fix the parser |\n")
    assert parsed["open_actionable"] == ["P-3"], parsed
    parsed = _parse("- paper Fix it. Blocked by: PI\n", "| P-4 | major | parser bug | x | `paper` |\n")
    assert parsed["open_owner_blocked"] == ["P-4"], parsed


def test_unknown_keys_and_non_boolean_vetoes_are_rejected() -> None:  # L4
    option = {"option_id": "A", "title": "t"}
    ballot = {"voter": "v1", "option_id": "A", "score": 90, "rationale": "r"}
    bad = [
        (au.Option, {**option, "ownerReserved": True}),
        (au.Option, {**option, "owner-reserved": True}),
        (au.Option, {**option, "reversible": "false"}),
        (au.Option, {**option, "owner_reserved": "no"}),
        (au.Option, {**option, "owner_reserved": 1}),
        (au.Ballot, {**ballot, "vetoed": True, "veto_reason": "main push"}),
        (au.Ballot, {**ballot, "veto": "false"}),
        (au.Ballot, {**ballot, "veto": 0}),
        (au.Ballot, {**ballot, "veto_reason": "main push is owner-reserved"}),
        (au.Ballot, {**ballot, "veto": False, "veto_reason": "main push"}),
    ]
    accepted = []
    for cls, d in bad:
        try:
            cls.from_dict(d)
            accepted.append(d)
        except au.AutomataError:
            pass
    assert not accepted, accepted
    assert au.Option.from_dict({**option, "reversible": False, "owner_reserved": True, "lens": "style"}).owner_reserved
    assert au.Ballot.from_dict({**ballot, "veto": True, "veto_reason": "x"}).veto


def test_vote_creative_uses_the_creative_floor() -> None:  # L5
    with tempfile.TemporaryDirectory() as td:
        opts, bals = Path(td) / "o.json", Path(td) / "b.json"
        opts.write_text(json.dumps([{"option_id": "A", "title": "t", "lens": "style"}]), encoding="utf-8")
        bals.write_text(
            json.dumps([{"voter": "v1", "option_id": "A", "score": 70, "rationale": "r"}]), encoding="utf-8"
        )
        args = ("vote", "--options", str(opts), "--ballots", str(bals))
        assert json.loads(_cli(*args)[1])["outcome"] == "SELECTED"
        try:
            res = json.loads(_cli(*args, "--creative")[1])
        except SystemExit:
            raise AssertionError("vote has no --creative option") from None
        assert res["accept_floor"] == au.DEFAULT_CREATIVE_FLOOR == 75.0 and res["outcome"] == "BELOW_FLOOR"


def test_keywords_fences_and_linked_ids() -> None:  # L12, classification
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="- task-ruled Apply the list. Blocked by: none.\n"
            "- task-ruledwrap Apply the other list.\n  Blocked by: none.\n"
            "- task-kw Needs owner ruling.\n"
            "- **task-bold** send. Blocked by: PI.\n"
            "- `task-tick` send. Blocked by: PI.\n"
            "## Waiting on PI\n"
            "```sh\n# not a heading\n- not an item\n```\n"
            "- task-after send it\n",
            open_="| ID | Sev | Symptom | Evidence | Fix item |\n|---|---|---|---|---|\n"
            "| P-1 | major | bold | e | task-bold |\n"
            "| P-2 | major | two | e | task-ruled, task-tick |\n"
            "| P-3 | minor | plain wording. Blocked by: none. | e | task-ruled |\n",
        )
        parsed = au.parse_jstack(root)
        assert _kinds(parsed) == {
            "task-ruled": "actionable", "task-ruledwrap": "actionable", "task-kw": "owner_blocked",
            "task-bold": "owner_blocked", "task-tick": "owner_blocked", "task-after": "owner_blocked",
        }, _kinds(parsed)
        assert parsed["open_owner_blocked"] == ["P-1", "P-2"] and parsed["open_actionable"] == ["P-3"], parsed


def test_unparsed_lines_are_warned_not_silent() -> None:  # L12, warnings
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="# todo\n\nProse is fine, as is `a | b`.\n\n"
            "1. task-num do it. Blocked by: PI.\n   - child of a numbered item\n"
            "* task-star do it\n"
            "| task-row | do it |\n"
            "- task-ok do it\n  * a starred sub-bullet belongs to task-ok\n"
            "```\n1. fenced, ignored\n```\n",
            open_="| ID | Sev | Symptom | Evidence | Fix item |\n|---|---|---|---|---|\n"
            "| **P-1** | major | a | e | t |\n"
            "| P2 | major | b | e | t |\n"
            "P-3 | major | c | e | t\n"
            "- P-4 a list line\n",
        )
        rc, out, err = _cli("status", "--repo", str(root))
        status = json.loads(out)
        warned = "\n".join(status.get("warnings", []))
        assert rc == 0 and status["items"]["todo_actionable"] == ["task-ok do it"], status["items"]
        for lost in ("task-num", "child of a numbered", "task-star", "task-row", "**P-1**", "| P2 |", "P-3 |", "P-4 a list"):
            assert lost in warned and lost in err, (lost, warned)
        assert len(status["warnings"]) == 8, warned


def test_below_floor_goes_on_to_the_next_item() -> None:  # L13
    below = {"outcome": "BELOW_FLOOR", "winner": None}
    st = au.AutomataState(grand_goal="g", state="VOTE_DECISION", open_actionable=["P-1"], todo_actionable=["task-b"])
    nxt, why = au.next_transition(st, vote_result=below)
    assert nxt == "SYNC_STACKS" and "leave the voted item open" in why
    st.open_actionable = []  # the caller leaves the item out; the last one has nothing to go on to
    assert au.next_transition(st, vote_result=below)[0] == "ALL_REMAINING_OWNER_BLOCKED"
    vetoed = {"outcome": "NO_ELIGIBLE_OPTION", "winner": None}
    assert au.next_transition(st, vote_result=vetoed)[0] == "ALL_REMAINING_OWNER_BLOCKED"
    two = au.AutomataState(grand_goal="g", state="VOTE_DECISION", open_actionable=["P-1"], todo_actionable=["task-a"])
    nxt, why = au.next_transition(two, vote_result=vetoed)
    assert nxt == "SYNC_STACKS" and "leave the voted item open" in why, (nxt, why)  # an all-vetoed item does not stop the others
    for bad in ({}, {"outcome": "GARBAGE"}, {"outcome": "SELECTED", "winner": None}):
        try:
            au.next_transition(two, vote_result=bad)
        except au.AutomataError:
            continue
        raise AssertionError(f"unknown vote result accepted: {bad}")


def test_section_metadata_blocks_bullet_below_it() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="### 30-06 Manuscript assembly\n"
            "Release: deferred-0.3.6.\n"
            "Role: jnwb-developer. AUTONOMY: none. Skill: none. Blocked by: none.\n"
            "- 30-06 Align manuscript and await approval.\n"
            "### 30-07 External dependency\n"
            "Blocked by: external lab dataset.\n"
            "- 30-07 Import dataset when received.\n"
            "### 30-08 Actionable task\n"
            "AUTONOMY: max. Blocked by: none.\n"
            "- 30-08 Fix typo in docs.\n",
        )
        parsed = au.parse_jstack(root)
        assert _kinds(parsed) == {
            "30-06": "owner_blocked",
            "30-07": "waiting",
            "30-08": "actionable",
        }, _kinds(parsed)


def test_section_metadata_wording_and_scope() -> None:
    cases = {
        "### X\nWaits on PI.\n- t1 a\n": "owner_blocked",  # the owner wording that an item line is read with
        "### X\nNeeds PI sign-off.\n- t1 a\n": "owner_blocked",
        "### X\nBlockers: PI\n- t1 a\n": "owner_blocked",
        "### X\nBlocked by: the dataset,\nPI.\n- t1 a\n": "owner_blocked",  # wrapped
        "### X\nRole: dev. AUTONOMY:\nnone.\n- t1 a\n": "owner_blocked",
        "# todo\nRows that need an owner ruling go to open_stack.md.\n## A\n- t1 a\n": "read_first",  # preamble
        "# todo\nEach row ends with Blocked by: a name, or none.\n- t1 a\n": "read_first",
        "AUTONOMY: none.\n- t1 a\n": "read_first",
    }
    for todo, want in cases.items():
        with tempfile.TemporaryDirectory() as td:
            warnings: list[str] = []
            parsed = au.parse_jstack(_stacks(Path(td), todo=todo), warnings)
            assert _kinds(parsed) == {"t1": want}, (todo, _kinds(parsed))
            assert any("outside a section" in w for w in warnings) == (want == "read_first"), (todo, warnings)


def test_an_item_that_names_the_owner_is_read_first() -> None:
    # wording of real rows: no phrase list catches them all, so naming the owner is enough to be read before work
    kinds = _kinds(_parse(
        "- t-field Design the comparison. Owner: Lead. Closes when: a file exists.\n"
        "- t-wait Send it. Waiting on Lead.\n"
        "- t-await Send it. Awaiting PI.\n"
        "- t-pend Send it. Pending PI ruling.\n"
        "- t-held Send it. Held for PI.\n"
        "- t-req Send it. Requires PI approval.\n"
        "- t-dec Send it. PI decides.\n"
        "- t-pick Main proposes a palette, Lead picks.\n"
        "- t-prov Fix the axis (Lead 2026-10-28).\n"
        "- t-sub Fix it.\n  - ask the owner which\n"
        "- t-free Fix the HNXJ link.\n"
        "## Ideas from Lead\n- t-head Fix it.\n"
        "## Notes\nLead reads these.\n- t-line Fix it.\n"
        "## Code\n- t-free2 Fix it.\n"
    ))
    assert kinds == {
        "t-field": "owner_blocked", "t-wait": "owner_blocked",
        "t-free": "actionable", "t-free2": "actionable",
        **dict.fromkeys(["t-await", "t-pend", "t-held", "t-req", "t-dec", "t-pick", "t-prov", "t-sub", "t-head",
                         "t-line"], "read_first"),
    }, kinds


def test_open_rows_that_name_the_owner() -> None:
    parsed = _parse("- t-x Fix it, then Lead picks.\n", (
        "| O-9 | low | codes unsent | e | owner: which to add |\n"
        "| P-25 | held | store | e | Owner release authorization |\n"
        "| P-1 | major | a palette | Lead 2026-10-28 | t-y |\n"
        "| P-2 | major | linked | e | t-x |\n"
        "| P-3 | major | a bug | e | t-y |\n"
    ))
    assert _kinds(parsed, "open") == {
        "O-9": "owner_blocked", "P-25": "read_first", "P-1": "read_first", "P-2": "read_first", "P-3": "actionable",
    }, parsed
    for before in ("Every row waits for an owner ruling.\n\n", "## Waiting on PI\n\n"):
        with tempfile.TemporaryDirectory() as td:
            root = _stacks(Path(td), open_="# open\n\n" + before + _ROWS + "| P-3 | major | a bug | e | t-y |\n")
            assert _kinds(au.parse_jstack(root), "open") == {"P-3": "read_first"}, before


def test_a_not_actionable_section_is_left_out_and_reported() -> None:
    warnings: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        parsed = au.parse_jstack(_stacks(Path(td), todo=(
            "## Not actionable — do not re-add\n- t-a old idea\n### Older\n- t-b older idea\n## Next\n- t-c Fix it.\n"
        )), warnings)
    assert _kinds(parsed) == {"t-c": "actionable"}, parsed
    assert sum("not actionable" in w for w in warnings) == 2, warnings


def test_a_left_out_item_still_blocks_what_names_it() -> None:
    warnings: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        parsed = au.parse_jstack(_stacks(Path(td), todo=(
            "- C-1 task-8: closing check.\n"
            "## Retired (do not re-add as todo)\n- task-9 release. Blocked by: PI\n- task-8 port. Blocked by: the keeper\n"
        ), open_=_ROWS + "| P-1 | major | s | e | task-9 |\n| P-2 | major | s | e | task-8 |\n"), warnings)
    assert _kinds(parsed, "open") == {"P-1": "owner_blocked", "P-2": "waiting"}, parsed
    assert _kinds(parsed) == {"C-1": "waiting", "task-9": "owner_blocked"}, parsed  # the owner's items stay listed
    assert sum("left out" in w for w in warnings) == 1, warnings


def test_what_counts_as_a_not_actionable_section() -> None:
    for heading, line, want in (
        ("# Todo: do not re-add finished items", "x", "actionable"),  # a title describes the file
        ("## Not actionable - do not re-add", "x", None),
        ("## Not actionable - do not re-add", "deferred by Lead", "read_first"),
        ("## Not actionable - do not re-add", "Lead asked. Blocked by: the keeper", "waiting"),
        ("## Not actionable - do not re-add", "Blocked by: the keeper", None),
        ("## Not actionable - do not re-add", "external send", "owner_blocked"),
        ("## Not actionable - do not re-add (Lead ruled)", "Blocked by: the keeper", "waiting"),
        ("## Not actionable until PI rules", "x", "read_first"),
        ("## Not actionable until the runner is back", "Blocked by: the keeper", "waiting"),
        ("## Not actionable until the runner is back", "x", "read_first"),
        ("## Do not re-add without new evidence", "x", "read_first"),
        ("## Not actionable unless reopened", "x", "read_first"),
        ("## Not actionable - do not re-add\n### Older", "x", None),
        ("Waits on PI.\n## Not actionable", "x", None),  # the preamble does not bring a retired item back
    ):
        for stack, body in (("todo", f"- P-1 {line}\n"), ("open", _ROWS + f"| P-1 | low | {line} | e | f |\n")):
            warnings: list[str] = []
            with tempfile.TemporaryDirectory() as td:
                name = {"todo": "todo", "open": "open_"}[stack]
                root = _stacks(Path(td), **{name: f"{heading}\n\n{body}"})
                kinds = _kinds(au.parse_jstack(root, warnings), stack)
            assert kinds == ({} if want is None else {"P-1": want}), (heading, line, stack, kinds)
            assert any("left out" in w for w in warnings) == (want is None), (heading, line, stack, warnings)


def test_a_blocking_preamble_is_reported_for_both_stacks() -> None:
    with tempfile.TemporaryDirectory() as td:
        warnings: list[str] = []
        text = "# s\n\nProblems and decisions waiting on PI.\n\n"
        au.parse_jstack(_stacks(Path(td), todo=text + "- t-a x\n", open_=text + _ROWS + "| P-1 | l | s | e | f |\n"),
                        warnings)
    assert [w.split(":")[0] for w in warnings if "outside a section" in w] == ["open_stack.md", "todo_stack.md"] or (
        [w.split(":")[0] for w in warnings if "outside a section" in w] == ["todo_stack.md", "open_stack.md"]), warnings


def test_underscore_emphasis_does_not_hide_a_name() -> None:
    parsed = _parse(
        "- t-a tag v1, approval: __Lead__\n- t-b send it. Waits on _Lead_.\n- t-c send it. _Blocked by:_ _PI_\n"
        "- t-d read owner_decisions.md and _init_\n- _t-e_ send it. Blocked by: PI\n"
        "## _Not actionable_\n- t-f x\n",
        "| P-1 | l | s | e | _owner:_ which |\n| P-2 | l | s | e | _t-e_ |\n| P-3 | l | s | e | __Lead__ picks |\n",
    )
    assert _kinds(parsed) == {
        "t-a": "read_first", "t-b": "owner_blocked", "t-c": "owner_blocked", "t-d": "actionable", "_t-e_": "owner_blocked",
    }, parsed
    assert _kinds(parsed, "open") == {"P-1": "owner_blocked", "P-2": "owner_blocked", "P-3": "read_first"}, parsed


def test_ids_stay_apart_and_a_repeated_id_keeps_its_strictest_block() -> None:
    row = "| P-1 | l | s | e | {} |\n"
    for todo, fix in (
        ("- task_ab release. Blocked by: PI\n- taska_b other. Blocked by: task-3\n", "task_ab"),
        ("- task__ab release. Blocked by: PI\n- task_ab other. Blocked by: task-3\n", "task__ab"),
        ("- task-1 release. Blocked by: PI\n- task-1 other half. Blocked by: task-3\n", "task-1"),
    ):
        parsed = _parse(todo, row.format(fix))
        assert parsed["open_owner_blocked"] == ["P-1"], (todo, parsed)
    parsed = _parse("- task_ab x. Blocked by: task-3\n- taska_b y. Blocked by: PI\n", row.format("task_ab"))
    assert parsed["open_waiting"] == ["P-1"], parsed  # another id's block does not spread


def test_read_first_items_count_below_the_floor_and_in_checklists() -> None:
    st = au.AutomataState(grand_goal="g", state="VOTE_DECISION", todo_actionable=["t-a"], todo_read_first=["t-b"])
    nxt, why = au.next_transition(st, vote_result={"outcome": "BELOW_FLOOR", "winner": None})
    assert nxt == "SYNC_STACKS", (nxt, why)
    kinds = _kinds(_parse("- task-x send. Blocked by: PI\n- C-1 task-x: check that Lead saw it\n"))
    assert kinds == {"task-x": "owner_blocked", "C-1": "owner_blocked"}, kinds


def test_read_first_items_keep_the_run_open() -> None:
    st = au.AutomataState(grand_goal="g", todo_read_first=["t-a"])
    nxt, why = au.next_transition(st)
    assert nxt == "PREE_GDSS_LOOP" and "1 to read first" in why, (nxt, why)
    st.state = "CREATIVE_INSPECT"
    assert au.next_transition(st)[0] == "ALL_REMAINING_OWNER_BLOCKED"  # never COMPLETE


def _vote_files(td: str, fam_b: str = "x") -> tuple[str, ...]:
    opts, bals = Path(td) / "o.json", Path(td) / "b.json"
    opts.write_text(json.dumps([{"option_id": "A", "title": "change nothing"}, {"option_id": "B", "title": "b"}]))
    bals.write_text(json.dumps([
        {"voter": v, "option_id": o, "score": s, "rationale": "r", "model_family": f}
        for v, f in (("v1", "x"), ("v2", fam_b)) for o, s in (("A", 70), ("B", 75))
    ]))
    return ("vote", "--options", str(opts), "--ballots", str(bals))


def test_every_vote_flag_reaches_the_vote() -> None:
    with tempfile.TemporaryDirectory() as td:
        args = _vote_files(td)
        assert json.loads(_cli(*args)[1])["winner"] == "B"
        assert json.loads(_cli(*args, "--baseline", "A")[1])["margin_vs_baseline"] == 5.0
        res = json.loads(_cli(*args, "--baseline", "A", "--min-margin", "10")[1])
        assert res["outcome"] == "BELOW_MARGIN" and res["min_margin"] == 10.0
        res = json.loads(_cli(*args, "--baseline", "A", "--require-verified")[1])
        assert res["winner"] == "A" and res["require_verified"] is True
        rc, _, err = _cli(*args, "--min-families", "2")
        assert rc == 2 and "model_family" in err, (rc, err)
        res = json.loads(_cli(*_vote_files(td, "y"), "--min-families", "2")[1])
        assert res["outcome"] == "SELECTED" and res["min_families"] == 2


def test_vote_ledger_baseline_and_bad_input() -> None:
    with tempfile.TemporaryDirectory() as td:
        args, ledger = _vote_files(td), Path(td) / "l.jsonl"
        out = _cli(*args, "--ledger", str(ledger))[1]
        record = json.loads(ledger.read_text(encoding="utf-8"))
        assert record["event"] == "vote_decision" and record["result"] == json.loads(out)
        rc, out, err = _cli(*args, "--baseline", "Z")
        assert rc == 2 and not out and "Z" in err, (rc, err)
        res = json.loads(_cli(*args, "--baseline", "B", "--min-margin", "10")[1])  # the baseline needs no margin
        assert res["outcome"] == "SELECTED" and res["winner"] == "B", res
        opts = Path(td) / "o.json"
        for bad in (b"{", b"\xff", b"3", b"[3]", b'{"option_id": "A"}',
                    b'[{"option_id": "A", "title": "t", "estimated_cost": "cheap"}]',
                    b'[{"option_id": "A", "title": "t", "estimated_cost": []}]',
                    b'[{"option_id": "A", "title": "t", "estimated_cost": 1' + b"0" * 400 + b"}]", b"[" * 100_000):
            opts.write_bytes(bad)
            rc, out, err = _cli(*args)
            assert rc == 2 and not out and err.startswith("ERROR"), (bad, rc, err)


def test_a_ledger_write_waits_for_the_lock() -> None:
    if au.fcntl is None:
        return
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "l.jsonl"
        with ledger.open("ab") as held:
            au.fcntl.flock(held, au.fcntl.LOCK_EX)
            writer = threading.Thread(target=au.append_ledger, args=(ledger, {"event": "x"}), daemon=True)
            writer.start()
            writer.join(0.3)
            assert writer.is_alive() and ledger.read_bytes() == b""
        writer.join(30)
        assert not writer.is_alive() and json.loads(ledger.read_text(encoding="utf-8"))["event"] == "x"


def test_ledger_survives_a_cut_line_and_reports_path_errors() -> None:
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "l.jsonl"
        ledger.write_text('{"event": "cut', encoding="utf-8")
        args = ("record", "--event", "experiment", "--summary", "s", "--ledger")
        assert _cli(*args, str(ledger))[0] == 0 and _cli(*args, str(ledger))[0] == 0
        lines = ledger.read_text(encoding="utf-8").split("\n")
        assert lines[0] == '{"event": "cut' and lines[3:] == [""], lines
        assert [json.loads(x)["summary"] for x in lines[1:3]] == ["s", "s"]
        rc, out, err = _cli(*args, td)  # a folder
        assert rc == 2 and not out and err.startswith("ERROR"), (rc, out, err)
        rc, _, err = _cli("record", "--event", "experiment", "--summary", "  ", "--ledger", str(ledger))
        assert rc == 2 and "summary" in err


def test_exact_margin_is_enough() -> None:
    opts = [au.Option("A", "a"), au.Option("B", "b")]
    for a, b in ((6.4, 16.4), (75.1, 85.1), (7.4, 17.4)):  # 16.4 - 6.4 is just below 10 in binary
        res = au.vote_options(opts, [au.Ballot("v", "A", a, "r"), au.Ballot("v", "B", b, "r")],
                              accept_floor=0.0, baseline_id="A", min_margin=10.0)
        assert res["outcome"] == "SELECTED", (a, b, res["outcome"])


def test_scientific_lenses_accepted() -> None:
    for lens in ("controls", "identifiability", "reproducibility", "falsification"):
        opt = au.Option.from_dict({"option_id": "X", "title": f"Test {lens}", "lens": lens})
        assert opt.lens == lens


def test_baseline_margin_gate() -> None:
    opts = [
        au.Option(option_id="A", title="Baseline"),
        au.Option(option_id="B", title="Candidate"),
    ]
    close_ballots = [
        au.Ballot(voter="v1", option_id="A", score=75, rationale="ok"),
        au.Ballot(voter="v1", option_id="B", score=80, rationale="slightly better"),
    ]
    res_close = au.vote_options(opts, close_ballots, accept_floor=75.0, baseline_id="A", min_margin=10.0)
    assert res_close["outcome"] == "BELOW_MARGIN" and res_close["winner"] is None
    assert res_close["margin_vs_baseline"] == 5.0

    clear_ballots = [
        au.Ballot(voter="v1", option_id="A", score=75, rationale="ok"),
        au.Ballot(voter="v1", option_id="B", score=86, rationale="clearly better"),
    ]
    res_clear = au.vote_options(opts, clear_ballots, accept_floor=75.0, baseline_id="A", min_margin=10.0)
    assert res_clear["outcome"] == "SELECTED" and res_clear["winner"] == "B"
    assert res_clear["margin_vs_baseline"] == 11.0


def test_falsifier_and_require_verified_veto() -> None:
    opt_bad = {"option_id": "X", "title": "Bad status", "evidence_status": "maybe"}
    try:
        au.Option.from_dict(opt_bad)
    except au.AutomataError:
        pass
    else:
        raise AssertionError("Unknown evidence_status must raise AutomataError")

    opts = [
        au.Option(option_id="A", title="Baseline", evidence_status="untested"),
        au.Option(option_id="B", title="Unverified", falsifier="pytest -q", evidence_status="untested"),
        au.Option(option_id="C", title="Verified", falsifier="pytest -q", evidence_status="verified"),
    ]
    ballots = [
        au.Ballot(voter="v1", option_id="A", score=60, rationale="base"),
        au.Ballot(voter="v1", option_id="B", score=95, rationale="high but unverified"),
        au.Ballot(voter="v1", option_id="C", score=82, rationale="verified"),
    ]
    res = au.vote_options(opts, ballots, accept_floor=75.0, baseline_id="A", require_verified=True)
    assert res["winner"] == "C" and res["outcome"] == "SELECTED"
    b_row = next(r for r in res["standings"] if r["option_id"] == "B")
    assert b_row["vetoed"] and any(v["reason"] == "UNVERIFIED_OPTION" for v in b_row["vetoes"])


def test_model_family_independence() -> None:
    opts = [au.Option(option_id="A", title="Base"), au.Option(option_id="B", title="Opt")]
    same_family = [
        au.Ballot(voter="opus", option_id="A", score=60, rationale="a", model_family="anthropic"),
        au.Ballot(voter="opus", option_id="B", score=85, rationale="b", model_family="anthropic"),
        au.Ballot(voter="sonnet", option_id="A", score=62, rationale="a", model_family="anthropic"),
        au.Ballot(voter="sonnet", option_id="B", score=83, rationale="b", model_family="anthropic"),
    ]
    res_warn = au.vote_options(opts, same_family)
    assert res_warn["n_families"] == 1 and res_warn["single_family_warning"] is True
    try:
        au.vote_options(opts, same_family, min_families=2)
    except au.AutomataError:
        pass
    else:
        raise AssertionError("min_families=2 must reject single-family ballots")

    cross_family = [
        au.Ballot(voter="opus", option_id="A", score=60, rationale="a", model_family="anthropic"),
        au.Ballot(voter="opus", option_id="B", score=85, rationale="b", model_family="anthropic"),
        au.Ballot(voter="neon", option_id="A", score=65, rationale="a", model_family="google"),
        au.Ballot(voter="neon", option_id="B", score=90, rationale="b", model_family="google"),
    ]
    res_ok = au.vote_options(opts, cross_family, min_families=2)
    assert res_ok["n_families"] == 2 and res_ok["single_family_warning"] is False


def test_record_cli_appends_scientific_ledger() -> None:
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "sci.jsonl"
        rc, out, err = _cli(
            "record",
            "--event", "negative_result",
            "--ledger", str(ledger),
            "--summary", "Pooled contrast null across 5 adjudication rules",
            "--sha", "abcdef12",
            "--estimand", "mean_diff",
            "--command", "pytest tests/test_stats.py",
            "--outcome", "null",
            "--notes", "Holm p=1.0",
        )
        assert rc == 0, err
        rec = json.loads(ledger.read_text(encoding="utf-8").strip())
        assert rec["event"] == "negative_result" and rec["outcome"] == "null"
        assert rec["sha"] == "abcdef12" and rec["estimand"] == "mean_diff"
        try:
            rc_bad, _, _ = _cli(
                "record", "--event", "invalid_event", "--ledger", str(ledger), "--summary", "x"
            )
        except SystemExit as exc:
            rc_bad = exc.code
        assert rc_bad != 0
        ledger_before = ledger.read_text(encoding="utf-8")
        rc_empty, _, err_empty = _cli(
            "record", "--event", "checkpoint", "--ledger", str(ledger), "--summary", "   ", "--sha", "abcdef12"
        )
        assert rc_empty == 2 and "summary" in err_empty
        assert ledger.read_text(encoding="utf-8") == ledger_before
        rc_nosha, _, _ = _cli(
            "record", "--event", "checkpoint", "--ledger", str(ledger), "--summary", "ok", "--outcome", "pass"
        )
        assert rc_nosha == 2
        assert ledger.read_text(encoding="utf-8") == ledger_before
        fresh_ledger = Path(td) / "fresh.jsonl"
        rc_fresh, _, _ = _cli(
            "record", "--event", "checkpoint", "--ledger", str(fresh_ledger), "--summary", "ok", "--outcome", "pass"
        )
        assert rc_fresh == 2 and not fresh_ledger.exists()


def test_review_p1_regressions() -> None:
    # P1 #1 & #2: wrapped bullets must NOT merge into section_meta; metadata applies to ALL bullets under heading
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="### X\n"
            "AUTONOMY: max. Blocked by: none.\n"
            "- t1 Publish v1 after the owner\n"
            "  ruling.\n"
            "- t2 Fix typo reported\n"
            "  by PI.\n"
            "### Y\n"
            "AUTONOMY: `none`.\n"
            "- t3 First item under Y\n"
            "#### Sub\n"
            "- t4 Second item under subheading\n",
        )
        parsed = au.parse_jstack(root)
        assert _kinds(parsed) == {
            "t1": "owner_blocked",
            "t2": "read_first",
            "t3": "owner_blocked",
            "t4": "owner_blocked",
        }, _kinds(parsed)

    # P1 #3: min_margin without baseline raises AutomataError
    opts = [au.Option("A", "a"), au.Option("B", "b")]
    bals = [au.Ballot("v1", "A", 70, "ok"), au.Ballot("v1", "B", 80, "ok")]
    try:
        au.vote_options(opts, bals, min_margin=10.0)
    except au.AutomataError:
        pass
    else:
        raise AssertionError("min_margin > 0 without baseline_id must raise AutomataError")

    # P1 #4: one voter cannot claim two different model_family values
    spoof = [
        au.Ballot("v1", "A", 70, "a", model_family="anthropic"),
        au.Ballot("v1", "B", 90, "b", model_family="google"),
    ]
    try:
        au.vote_options(opts, spoof, min_families=2)
    except au.AutomataError:
        pass
    else:
        raise AssertionError("Conflicting model_family for one voter must raise AutomataError")

    # P1 #5: next_transition handles BELOW_MARGIN
    bm = {"outcome": "BELOW_MARGIN", "winner": None}
    st = au.AutomataState(grand_goal="g", state="VOTE_DECISION", open_actionable=["P-1"], todo_actionable=["t2"])
    nxt, why = au.next_transition(st, vote_result=bm)
    assert nxt == "SYNC_STACKS" and "margin" in why, (nxt, why)
    st.open_actionable = []
    nxt2, why2 = au.next_transition(st, vote_result=bm)
    assert nxt2 == "ALL_REMAINING_OWNER_BLOCKED" and "margin" in why2, (nxt2, why2)

    # P2 #1, #2, #3, #5: unrounded margin, min_families=1, missing family warning, empty falsifier veto
    b_unrounded = [
        au.Ballot("v1", "A", 75.00004, "a"),
        au.Ballot("v1", "B", 85.0, "b"),
    ]
    assert au.vote_options(opts, b_unrounded, accept_floor=75.0, baseline_id="A", min_margin=10.0)["outcome"] == "BELOW_MARGIN"
    try:
        au.vote_options(opts, bals, min_families=1)
    except au.AutomataError:
        pass
    else:
        raise AssertionError("min_families=1 must fail when no family declared")
    multi_nofam = [
        au.Ballot("v1", "A", 70, "a"), au.Ballot("v1", "B", 80, "b"),
        au.Ballot("v2", "A", 70, "a"), au.Ballot("v2", "B", 80, "b"),
    ]
    assert au.vote_options(opts, multi_nofam)["single_family_warning"] is True
    nofals = [au.Option("A", "base"), au.Option("B", "verified no falsifier", evidence_status="verified")]
    res_nf = au.vote_options(nofals, bals, baseline_id="A", require_verified=True)
    assert next(r for r in res_nf["standings"] if r["option_id"] == "B")["vetoed"] is True


def test_review_p2_regressions() -> None:
    # P2 #1: exact rational margin of 10.0 survives float representation error (60, 60, 61 vs 70, 70, 71)
    opts = [au.Option("A", "base"), au.Option("B", "challenger")]
    bals_exact = [
        au.Ballot("v1", "A", 60, "a"), au.Ballot("v1", "B", 70, "b"),
        au.Ballot("v2", "A", 60, "a"), au.Ballot("v2", "B", 70, "b"),
        au.Ballot("v3", "A", 61, "a"), au.Ballot("v3", "B", 71, "b"),
    ]
    res_exact = au.vote_options(opts, bals_exact, accept_floor=60.0, baseline_id="A", min_margin=10.0)
    assert res_exact["outcome"] == "SELECTED" and res_exact["winner"] == "B", res_exact

    # P2 #2: _OWNER_ASKS in section metadata, wrapped Blocked by:, and warning before first heading
    with tempfile.TemporaryDirectory() as td:
        root = _stacks(
            Path(td),
            todo="AUTONOMY: none.\n"
            "- t0 before heading\n"
            "### Needs Section\n"
            "Needs PI approval.\n"
            "- t1 inherits needs PI\n"
            "### Wrapped Block\n"
            "Blocked by:\n"
            "  PI ruling.\n"
            "- t2 inherits wrapped owner block\n",
        )
        warnings: list[str] = []
        parsed = au.parse_jstack(root, warnings=warnings)
        assert _kinds(parsed) == {
            "t0": "read_first",
            "t1": "owner_blocked",
            "t2": "owner_blocked",
        }, _kinds(parsed)
        assert any("outside a section" in w for w in warnings), warnings

    # P2 #3: null / non-string required and typed text fields rejected
    for bad_opt in (
        {"option_id": None, "title": "t"},
        {"option_id": "A", "title": None},
        {"option_id": "A", "title": "t", "falsifier": 123},
        {"option_id": "A", "title": "t", "evidence_status": 42},
        {"option_id": "A", "title": "t", "grand_goal_link": 99},
    ):
        try:
            au.Option.from_dict(bad_opt)
        except au.AutomataError:
            pass
        else:
            raise AssertionError(f"Expected AutomataError for option {bad_opt!r}")
    for bad_bal in (
        {"voter": None, "option_id": "A", "score": 50, "rationale": "ok"},
        {"voter": "v1", "option_id": None, "score": 50, "rationale": "ok"},
        {"voter": "v1", "option_id": "A", "score": 50, "rationale": None},
        {"voter": "v1", "option_id": "A", "score": 50, "rationale": "ok", "model_family": 7},
        {"voter": "v1", "option_id": "A", "score": 50, "rationale": "ok", "veto": True, "veto_reason": 7},
    ):
        try:
            au.Ballot.from_dict(bad_bal)
        except au.AutomataError:
            pass
        else:
            raise AssertionError(f"Expected AutomataError for ballot {bad_bal!r}")

    # P2 #4: CLI vote exits 2 cleanly with ERROR: on stderr instead of traceback
    with tempfile.TemporaryDirectory() as td:
        op = Path(td) / "opts.json"
        bp = Path(td) / "bals.json"
        op.write_text(json.dumps([{"option_id": "A", "title": "a"}, {"option_id": "B", "title": "b"}]), encoding="utf-8")
        bp.write_text(json.dumps([
            {"voter": "v1", "option_id": "A", "score": 70, "rationale": "ok"},
            {"voter": "v1", "option_id": "B", "score": 80, "rationale": "ok"},
        ]), encoding="utf-8")
        rc, _, err = _cli("vote", "--options", str(op), "--ballots", str(bp), "--min-margin", "10")
        assert rc == 2 and err.startswith("ERROR:"), (rc, err)


def test_v2_hash_chain_tamper_and_legacy_bridge() -> None:
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / "chain.jsonl"
        r0 = au.append_ledger(led, {"event": "checkpoint", "summary": "first", "sha": "aaa111"})
        r1 = au.append_ledger(led, {"event": "experiment", "summary": "second"})
        r2 = au.append_ledger(led, {"event": "falsifier", "summary": "third"})
        assert r0["seq"] == 0 and r0["prev_hash"] == au.GENESIS_HASH
        assert r1["seq"] == 1 and r1["prev_hash"] == r0["block_hash"]
        assert r2["seq"] == 2 and r2["prev_hash"] == r1["block_hash"]

        rc, out, _ = _cli("verify-ledger", "--ledger", str(led))
        report = json.loads(out)
        assert rc == 0 and report["ok"] is True and report["chained_records"] == 3 and report["head_hash"] == r2["block_hash"]

        # Tamper single field
        lines = led.read_text(encoding="utf-8").splitlines()
        obj = json.loads(lines[1])
        obj["summary"] = "tampered"
        bad = Path(td) / "tampered.jsonl"
        bad.write_text("\n".join([lines[0], json.dumps(obj, sort_keys=True), lines[2]]) + "\n", encoding="utf-8")
        rc_b, out_b, _ = _cli("verify-ledger", "--ledger", str(bad))
        assert rc_b == 1 and json.loads(out_b)["ok"] is False

        # Delete middle line
        dropped = Path(td) / "dropped.jsonl"
        dropped.write_text("\n".join([lines[0], lines[2]]) + "\n", encoding="utf-8")
        rc_d, out_d, _ = _cli("verify-ledger", "--ledger", str(dropped))
        assert rc_d == 1 and json.loads(out_d)["ok"] is False

        # Swap lines
        swapped = Path(td) / "swapped.jsonl"
        swapped.write_text("\n".join([lines[1], lines[0], lines[2]]) + "\n", encoding="utf-8")
        rc_s, out_s, _ = _cli("verify-ledger", "--ledger", str(swapped))
        assert rc_s == 1 and json.loads(out_s)["ok"] is False

        # Legacy unchained prefix bridged into chained suffix
        leg = Path(td) / "legacy.jsonl"
        au.append_ledger(leg, {"event": "checkpoint", "summary": "old unchained"}, chain=False)
        au.append_ledger(leg, {"event": "transition", "summary": "new chained"}, chain=True)
        rep_l = au.verify_ledger_chain(leg)
        assert rep_l["ok"] is True and rep_l["legacy_records"] == 1 and rep_l["chained_records"] == 1


def test_v2_complexity_weight_and_robust_voter_floor() -> None:
    opts = [
        au.Option("HEAVY", "Elaborate formation", reversible=True, estimated_cost=10.0),
        au.Option("LEAN", "Direct verified pass", reversible=True, estimated_cost=1.0),
        au.Option("BASE", "Status quo", reversible=True, estimated_cost=0.0),
    ]
    ballots = [
        au.Ballot("v1", "HEAVY", 88, "thorough"),
        au.Ballot("v2", "HEAVY", 88, "thorough"),
        au.Ballot("v1", "LEAN", 82, "simple"),
        au.Ballot("v2", "LEAN", 82, "simple"),
        au.Ballot("v1", "BASE", 65, "keep"),
        au.Ballot("v2", "BASE", 65, "keep"),
    ]
    # Without complexity penalty HEAVY wins; with weight 1.0 LEAN wins (81.0 vs 78.0)
    assert au.vote_options(opts, ballots, complexity_weight=0.0)["winner"] == "HEAVY"
    res_pen = au.vote_options(opts, ballots, complexity_weight=1.0)
    assert res_pen["winner"] == "LEAN"
    by_id = {r["option_id"]: r for r in res_pen["standings"]}
    assert by_id["HEAVY"]["net_score"] == 78.0 and by_id["LEAN"]["net_score"] == 81.0

    # Robust floor vetoes polarized option while keeping baseline exempt
    opts_r = [au.Option("POLAR", "Polarized"), au.Option("BAL", "Balanced"), au.Option("BASE", "Keep")]
    bals_r = [
        au.Ballot("v1", "POLAR", 95, "love"),
        au.Ballot("v2", "POLAR", 95, "love"),
        au.Ballot("v3", "POLAR", 30, "severe risk"),
        au.Ballot("v1", "BAL", 80, "ok"),
        au.Ballot("v2", "BAL", 80, "ok"),
        au.Ballot("v3", "BAL", 75, "ok"),
        au.Ballot("v1", "BASE", 40, "old"),
        au.Ballot("v2", "BASE", 40, "old"),
        au.Ballot("v3", "BASE", 40, "old"),
    ]
    res_r = au.vote_options(opts_r, bals_r, baseline_id="BASE", min_voter_floor=50.0)
    assert res_r["winner"] == "BAL"
    r_map = {r["option_id"]: r for r in res_r["standings"]}
    assert r_map["POLAR"]["vetoed"] is True and any("BELOW_ROBUST_FLOOR" in v["reason"] for v in r_map["POLAR"]["vetoes"])
    assert r_map["BASE"]["vetoed"] is False


def test_v2_posture_localized_freeze_and_git_siblings() -> None:
    st_frozen = au.AutomataState(grand_goal="G-1", state="SYNC_STACKS", posture="frozen", todo_actionable=["task-1"])
    assert au.next_transition(st_frozen)[0] == "ALL_REMAINING_OWNER_BLOCKED"

    st_maint = au.AutomataState(grand_goal="G-1", state="CHECKPOINT_SEAL", posture="maintenance_only")
    assert au.next_transition(st_maint, checkpoint_sha="deadbeef")[0] == "COMPLETE"

    st_freeze = au.AutomataState(grand_goal="G-1", state="CHECKPOINT_SEAL", posture="active", localized_freeze=True)
    assert au.next_transition(st_freeze, checkpoint_sha="deadbeef")[0] == "COMPLETE"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        art = root / "artifacts"
        art.mkdir()
        (art / "state.md").write_text("posture: maintenance_only\n", encoding="utf-8")
        (art / "goal_stack.md").write_text("- **G-1**: Verify automata context\n", encoding="utf-8")
        (art / "open_stack.md").write_text("| ID | Status |\n|---|---|\n", encoding="utf-8")
        (art / "todo_stack.md").write_text("- [x] done\n", encoding="utf-8")

        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "t@example.com"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(root), "checkout", "-q", "-b", "dev"], check=True)
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "init"], check=True)
        subprocess.run(["git", "-C", str(root), "branch", "_temp_sibling_work"], check=True)

        rc, out, _ = _cli("status", "--repo", str(root))
        assert rc == 0
        payload = json.loads(out)
        assert payload["context"]["posture"] == "maintenance_only"
        assert payload["context"]["grand_goal"].startswith("G-1:")
        assert payload["context"]["git"]["available"] is True
        assert payload["context"]["git"]["branch"] == "dev"
        assert "_temp_sibling_work" in payload["context"]["git"]["sibling_temp_branches"]


def test_v2_lesson_fail_closed_and_promotion_candidates() -> None:
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / "lessons.jsonl"
        # Missing required lesson fields -> exit 2
        rc_bad, _, err_bad = _cli("record", "--event", "lesson", "--ledger", str(led), "--summary", "vague note")
        assert rc_bad == 2 and "lesson record requires" in err_bad

        for ref in ("case:1", "case:2"):
            rc_ok, _, _ = _cli(
                "record",
                "--event",
                "lesson",
                "--ledger",
                str(led),
                "--summary",
                "Recurring syntax mangling",
                "--case-ref",
                ref,
                "--mechanism",
                "pre-parser string transform corrupts downstream syntax",
                "--target-layer",
                "skill",
                "--falsifier",
                "0 catches in 3 blocks",
            )
            assert rc_ok == 0

        rc_l, out_l, _ = _cli("lessons", "--ledger", str(led))
        assert rc_l == 0
        summary = json.loads(out_l)
        assert summary["total_lessons"] == 2
        assert summary["by_layer"] == {"skill": 2}
        assert len(summary["promotion_candidates"]) == 1
        assert summary["promotion_candidates"][0]["recommended_target"] == "validator/test"
        assert summary["malformed_lines"] == 0

        # Malformed JSON line must be counted rather than silently dropped
        with led.open("a", encoding="utf-8") as fh:
            fh.write("{not valid json\n")
        summary_bad = au.summarize_lessons(led)
        assert summary_bad["total_lessons"] == 2
        assert summary_bad["malformed_lines"] == 1


def test_v2_export_work_scroll_firewall_and_interop() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        clean_led = root / "clean.jsonl"
        assert _cli(
            "record", "--event", "experiment", "--ledger", str(clean_led),
            "--outcome", "pass", "--sha", "abc12345",
            "--summary", "Verified baseline invariant",
        )[0] == 0
        assert _cli(
            "record", "--event", "checkpoint", "--ledger", str(clean_led),
            "--outcome", "pass", "--sha", "def67890",
            "--summary", "Sealed passing checkpoint",
        )[0] == 0
        assert _cli(
            "record", "--event", "negative_result", "--ledger", str(clean_led),
            "--outcome", "null", "--sha", "def67890",
            "--summary", "Null contrast across controls",
        )[0] == 0
        # Non-exportable event should be skipped
        assert _cli(
            "record", "--event", "transition", "--ledger", str(clean_led),
            "--outcome", "info", "--summary", "Internal transition",
        )[0] == 0

        out_pub = root / "exported_public.jsonl"
        rc, _, err = _cli(
            "export-scroll", "--ledger", str(clean_led),
            "--project", "demo-proj", "--visibility", "public",
            "--out", str(out_pub),
        )
        assert rc == 0, err
        rows = [json.loads(ln) for ln in out_pub.read_text(encoding="utf-8").splitlines() if ln.strip()]
        assert len(rows) == 3
        assert rows[0]["prev_hash"] == au.GENESIS_HASH
        assert rows[1]["prev_hash"] == rows[0]["block_hash"]
        assert rows[2]["prev_hash"] == rows[1]["block_hash"]
        assert [r["phase"] for r in rows] == ["execute", "seal", "verify"]
        assert [r["outcome"] for r in rows] == ["accepted", "accepted", "completed"]

        # Cross-repo interoperability with ocma/tools/work_scroll.py verify (portable lookup)
        import os

        ws_candidates = []
        env_ws = os.environ.get("OCMA_WORK_SCROLL_PY")
        if env_ws:
            ws_candidates.append(Path(env_ws))
        ws_candidates.append(Path(__file__).resolve().parent / "work_scroll.py")
        ws_tool = next((p for p in ws_candidates if p.is_file()), None)
        if ws_tool is not None:
            proc = subprocess.run(
                [sys.executable, str(ws_tool), "verify", str(out_pub)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert proc.returncode == 0, f"work_scroll verify failed: {proc.stdout}\n{proc.stderr}"
            rep = json.loads(proc.stdout)
            assert rep["ok"] is True and rep["count"] == 3, rep

        # Planted privacy firewall checks (RED): OCMA-G1, local path, relative traversal, private repo
        for idx, leak in enumerate((
            "Grant OCMA-G1 draft",
            "Path /home/alice/x failed",
            "See ../mnt/f/secret trace",
            "Read ../../home/alice/x key",
            "See HNXJ/ocma-private notes",
        )):
            dirty_led = root / f"dirty_{idx}.jsonl"
            assert _cli(
                "record", "--event", "experiment", "--ledger", str(dirty_led),
                "--outcome", "info", "--sha", "11122233", "--summary", leak,
            )[0] == 0
            blocked_out = root / f"blocked_{idx}.jsonl"
            rc_blk, _, err_blk = _cli(
                "export-scroll", "--ledger", str(dirty_led),
                "--project", "demo-proj", "--visibility", "public",
                "--out", str(blocked_out),
            )
            assert rc_blk == 2 and "privacy firewall" in err_blk.lower(), (leak, rc_blk, err_blk)
            assert not blocked_out.exists(), f"Should not write blocked export for {leak!r}"


def test_v3_continuous_adaptive_pree_gdss_and_recovery() -> None:
    """Verify multi-goal parsing, checklist, localized_freeze, stamp drift, ledger recovery, adaptive transitions, and export checks."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="ocma_automata_v3_") as tmp:
        repo = Path(tmp) / "repo"
        art = repo / "artifacts"
        art.mkdir(parents=True)
        (art / "goal_stack.md").write_text(
            "| ID | Goal | Closing Check |\n"
            "|---|---|---|\n"
            "| G-1 | Primary empirical objective | Tests pass |\n"
            "| G-2 | Secondary proposed objective (proposed) | Review green |\n",
            encoding="utf-8",
        )
        (art / "state.md").write_text(
            "# State\nposture: active\nlocalized_freeze: false\nStamp: `dev@deadbee`\n",
            encoding="utf-8",
        )
        (art / "checklist-score.md").write_text("- [x] C-1 done\n- [ ] C-2 open\n", encoding="utf-8")
        (art / "open_stack.md").write_text("# Open\n", encoding="utf-8")
        (art / "todo_stack.md").write_text("# Todo\n", encoding="utf-8")

        # Empty todo/open with active posture and unchecked checklist -> goal_elaboration_needed + PREE
        rc, out, _ = _cli("status", "--repo", str(repo))
        assert rc == 0
        payload = json.loads(out)
        ctx = payload["context"]
        assert len(ctx["goals"]) == 2
        assert ctx["grand_goal"] == "G-1: Primary empirical objective"
        assert ctx["checklist"] == {"path": "artifacts/checklist-score.md", "checked": 1, "unchecked": 1}
        assert ctx["localized_freeze"] is False
        assert ctx["state_stamp_sha"] == "deadbee"
        rec = payload["recommendation"]
        assert rec["mode"] == "PREE" and rec["goal_elaboration_needed"] is True and rec["canonical_stop"] == "CONTINUE"

        # Single bounded todo item -> NO_FORMATION
        (art / "todo_stack.md").write_text("# Todo\n- task-one: simple doc fix\n", encoding="utf-8")
        rc, out, _ = _cli("status", "--repo", str(repo))
        assert rc == 0
        assert json.loads(out)["recommendation"]["mode"] == "NO_FORMATION"

        # Budget exhausted -> RESOURCES_EXHAUSTED
        rc, out, _ = _cli("status", "--repo", str(repo), "--budget", "0")
        assert rc == 0
        rec_b = json.loads(out)["recommendation"]
        assert rec_b["mode"] == "STOP" and rec_b["canonical_stop"] == "RESOURCES_EXHAUSTED"

        # Ledger recovery: 2 consecutive failures -> GDSS recommendation
        led = Path(tmp) / "v3_led.jsonl"
        assert _cli("record", "--event", "experiment", "--ledger", str(led), "--outcome", "fail", "--sha", "aaaa1111", "--summary", "Try 1 failed")[0] == 0
        assert _cli("record", "--event", "experiment", "--ledger", str(led), "--outcome", "fail", "--sha", "bbbb2222", "--summary", "Try 2 failed")[0] == 0
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        d_rec = json.loads(out)
        assert d_rec["resume"]["consecutive_failures"] == 2
        assert d_rec["resume"]["in_flight"] is True
        assert d_rec["recommendation"]["mode"] == "GDSS"

        # Optional record metadata -> exported into WorkScroll fields
        assert _cli(
            "record", "--event", "checkpoint", "--ledger", str(led), "--outcome", "pass",
            "--sha", "cccc3333", "--baseline-sha", "bbbb2222", "--mode", "GDSS",
            "--scope-class", "S_code", "--reviewer", "indep-rev", "--phase", "verify",
            "--cost", "0.25", "--goal-id", "G-1", "--summary", "Repaired checkpoint",
        )[0] == 0
        out_scroll = Path(tmp) / "v3_scroll.jsonl"
        rc_exp, _, err_exp = _cli("export-scroll", "--ledger", str(led), "--project", "demo", "--visibility", "private", "--out", str(out_scroll))
        assert rc_exp == 0, err_exp
        rows = [json.loads(ln) for ln in out_scroll.read_text(encoding="utf-8").splitlines() if ln.strip()]
        cp = rows[-1]
        assert cp["baseline_rev"] == "bbbb2222" and cp["result_rev"] == "cccc3333"
        assert cp["formation"] == "GDSS" and cp["phase"] == "verify"
        assert cp["costs"] == {"cost": 0.25}

        # Tampered ledger -> export-scroll fails closed
        tampered = Path(tmp) / "tampered.jsonl"
        lines = led.read_text(encoding="utf-8").splitlines()
        obj = json.loads(lines[0])
        obj["summary"] = "TAMPERED"
        lines[0] = json.dumps(obj, sort_keys=True)
        tampered.write_text("\n".join(lines) + "\n", encoding="utf-8")
        rc_t, _, err_t = _cli("export-scroll", "--ledger", str(tampered), "--project", "demo", "--visibility", "private")
        assert rc_t == 2 and "tampered" in err_t.lower()

        # Adaptive next_transition kwargs (backward-compatible)
        st_act = au.AutomataState(grand_goal="G-1", state="SYNC_STACKS", todo_actionable=["task-a"])
        assert au.next_transition(st_act, direct_execution=True)[0] == "EXECUTE_VERIFY"
        st_ev = au.AutomataState(grand_goal="G-1", state="EXECUTE_VERIFY")
        assert au.next_transition(st_ev, verify_outcome="fail")[0] == "PREE_GDSS_LOOP"
        st_vd = au.AutomataState(grand_goal="G-1", state="VOTE_DECISION", todo_actionable=["task-a"])
        assert au.next_transition(st_vd, vote_result={"outcome": "BELOW_FLOOR"}, vote_owner_reserved=False)[0] == "PREE_GDSS_LOOP"
        st_ci = au.AutomataState(grand_goal="G-1", state="CREATIVE_INSPECT")
        st_name, st_why = au.next_transition(st_ci, creative_proposals_admitted=[], goals_complete=False)
        assert st_name == "NO_POSITIVE_VALUE_ACTION" and "goals remain incomplete" in st_why


def test_v3_agsdr_exploration_and_non_stagnation_guards() -> None:
    """Verify conservative exploit, gradual explore_low/moderate, decay on recovery, and 4 non-stagnation exclusions."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="ocma_automata_agsdr_") as tmp:
        repo = Path(tmp) / "repo"
        art = repo / "artifacts"
        art.mkdir(parents=True)
        (art / "goal_stack.md").write_text("| G-1 | Core goal | Tests pass |\n", encoding="utf-8")
        (art / "state.md").write_text("# State\nposture: active\n", encoding="utf-8")
        (art / "open_stack.md").write_text("# Open\n", encoding="utf-8")
        (art / "todo_stack.md").write_text("# Todo\n- task-a: keep advancing\n", encoding="utf-8")

        led = Path(tmp) / "agsdr.jsonl"
        # 1. No failures -> exploit
        assert _cli("record", "--event", "experiment", "--ledger", str(led), "--outcome", "pass", "--sha", "aaaa0001", "--summary", "Pass 1")[0] == 0
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        exp0 = json.loads(out)["recommendation"]["exploration"]
        assert exp0["state"] == "exploit" and exp0["genuine_stagnation"] is False and exp0["non_stagnation_cause"] is None

        # 2. Streak == 2 -> explore_low
        assert _cli("record", "--event", "experiment", "--ledger", str(led), "--outcome", "fail", "--sha", "aaaa0002", "--summary", "Fail 1")[0] == 0
        assert _cli("record", "--event", "experiment", "--ledger", str(led), "--outcome", "fail", "--sha", "aaaa0003", "--summary", "Fail 2")[0] == 0
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        exp2 = json.loads(out)["recommendation"]["exploration"]
        assert exp2["state"] == "explore_low" and exp2["genuine_stagnation"] is True and exp2["stagnation_streak"] == 2

        # 3. Streak >= 3 -> explore_moderate
        assert _cli("record", "--event", "experiment", "--ledger", str(led), "--outcome", "fail", "--sha", "aaaa0004", "--summary", "Fail 3")[0] == 0
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        exp3 = json.loads(out)["recommendation"]["exploration"]
        assert exp3["state"] == "explore_moderate" and exp3["genuine_stagnation"] is True and exp3["stagnation_streak"] == 3

        # 4. Non-stagnation guards override even with streak=3 in ledger:
        # 4a. resource_unavailable
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led), "--budget", "0")
        assert rc == 0
        e_res = json.loads(out)["recommendation"]["exploration"]
        assert e_res["state"] == "paused_non_stagnation" and e_res["genuine_stagnation"] is False and e_res["non_stagnation_cause"] == "resource_unavailable"

        # 4b. owner_hold (frozen posture)
        (art / "state.md").write_text("# State\nposture: frozen\n", encoding="utf-8")
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        e_own = json.loads(out)["recommendation"]["exploration"]
        assert e_own["state"] == "paused_non_stagnation" and e_own["genuine_stagnation"] is False and e_own["non_stagnation_cause"] == "owner_hold"

        # 4c. ordinary_waiting (maintenance_only + empty actionable + waiting item)
        (art / "state.md").write_text("# State\nposture: maintenance_only\n", encoding="utf-8")
        (art / "todo_stack.md").write_text("# Todo\n- task-w: run check. Blocked by: external queue\n", encoding="utf-8")
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        e_wait = json.loads(out)["recommendation"]["exploration"]
        assert e_wait["state"] == "paused_non_stagnation" and e_wait["genuine_stagnation"] is False and e_wait["non_stagnation_cause"] == "ordinary_waiting"

        # 4d. objective_complete (maintenance_only + empty stacks)
        (art / "todo_stack.md").write_text("# Todo\n", encoding="utf-8")
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        e_done = json.loads(out)["recommendation"]["exploration"]
        assert e_done["state"] == "paused_non_stagnation" and e_done["genuine_stagnation"] is False and e_done["non_stagnation_cause"] == "objective_complete"

        # 5. Passing checkpoint resets streak -> decay back to exploit
        (art / "state.md").write_text("# State\nposture: active\n", encoding="utf-8")
        (art / "todo_stack.md").write_text("# Todo\n- task-a: resume\n", encoding="utf-8")
        assert _cli("record", "--event", "checkpoint", "--ledger", str(led), "--outcome", "pass", "--sha", "bbbb0005", "--summary", "Recovered")[0] == 0
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        exp_rec = json.loads(out)["recommendation"]["exploration"]
        assert exp_rec["state"] == "exploit" and exp_rec["genuine_stagnation"] is False and exp_rec["stagnation_streak"] == 0


def test_v3_goal_authority_excludes_proposed_and_unauthorized() -> None:
    """Red-first regression: proposed/unauthorized goals and fenced examples must not drive active-goal elaboration."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="ocma_automata_auth_") as tmp:
        repo = Path(tmp) / "repo"
        art = repo / "artifacts"
        art.mkdir(parents=True)
        (art / "state.md").write_text("# State\nposture: active\n", encoding="utf-8")
        (art / "open_stack.md").write_text("# Open\n", encoding="utf-8")
        (art / "todo_stack.md").write_text("# Todo\n", encoding="utf-8")

        led = Path(tmp) / "fail3.jsonl"
        for i in range(1, 4):
            assert _cli(
                "record", "--event", "experiment", "--ledger", str(led),
                "--outcome", "fail", "--sha", f"dddd000{i}", "--summary", f"Fail {i}",
            )[0] == 0

        # 1. Proposed-only goal stack (even with 3 failures in ledger) -> STOP / ALL_REMAINING_OWNER_BLOCKED / owner_hold
        (art / "goal_stack.md").write_text(
            "| ID | Goal | Closing Check |\n"
            "|---|---|---|\n"
            "| G-1 | (Proposed.) Candidate study A | Report exists |\n"
            "| G-2 | Candidate study B (proposed) | Review green |\n",
            encoding="utf-8",
        )
        rc, out, _ = _cli("status", "--repo", str(repo), "--ledger", str(led))
        assert rc == 0
        d1 = json.loads(out)
        assert all(g.get("authorized") is False for g in d1["context"]["goals"]), d1["context"]["goals"]
        rec1 = d1["recommendation"]
        assert rec1["goal_elaboration_needed"] is False, rec1
        assert rec1["mode"] == "STOP", rec1
        assert rec1["canonical_stop"] == "ALL_REMAINING_OWNER_BLOCKED", rec1
        assert rec1["active_goal_ids"] == [], rec1
        assert rec1["excluded_goal_ids"] == ["G-1", "G-2"], rec1
        assert rec1["exploration"]["state"] == "paused_non_stagnation", rec1
        assert rec1["exploration"]["non_stagnation_cause"] == "owner_hold", rec1

        # 2. Otherwise unauthorized markers + fenced code block example
        (art / "goal_stack.md").write_text(
            "# Goals\n"
            "- G-1: [draft] Early idea\n"
            "- G-2: unapproved expansion\n"
            "- G-3: on hold until spring\n"
            "- G-4: AUTONOMY: none experiment\n"
            "- G-5: awaiting PI ratification\n"
            "## Proposed Goals\n"
            "- G-6: Section-level proposed goal\n"
            "```markdown\n"
            "- G-99: Fenced example must not be parsed\n"
            "```\n",
            encoding="utf-8",
        )
        rc, out, _ = _cli("status", "--repo", str(repo))
        assert rc == 0
        d2 = json.loads(out)
        parsed_ids = [g["id"] for g in d2["context"]["goals"]]
        assert "G-99" not in parsed_ids, parsed_ids
        rec2 = d2["recommendation"]
        assert rec2["active_goal_ids"] == [], rec2
        assert rec2["excluded_goal_ids"] == ["G-1", "G-2", "G-3", "G-4", "G-5", "G-6"], rec2
        assert rec2["goal_elaboration_needed"] is False, rec2

        # 3. Mixed authorized + proposed/unauthorized (with PI sign-off in G-1 Closing Check negative control)
        (art / "goal_stack.md").write_text(
            "| ID | Goal | Closing Check |\n"
            "|---|---|---|\n"
            "| G-1 | Deliver core verified release | PI sign-off and authorized submission |\n"
            "| G-2 | (Proposed.) Optional follow-up | Tests pass |\n"
            "| G-3 | (Proposed — direction ratified by PI 2026-12-30.) Calibration study | Pilot green |\n"
            "## Deferred Goals\n"
            "- G-4: Future roadmap item\n",
            encoding="utf-8",
        )
        rc, out, _ = _cli("status", "--repo", str(repo))
        assert rc == 0
        d3 = json.loads(out)
        rec3 = d3["recommendation"]
        assert rec3["active_goal_ids"] == ["G-1"], rec3
        assert rec3["excluded_goal_ids"] == ["G-2", "G-3", "G-4"], rec3
        assert d3["context"]["grand_goal"] == "G-1: Deliver core verified release", d3["context"]["grand_goal"]
        assert rec3["goal_elaboration_needed"] is True and rec3["mode"] == "PREE", rec3

        # 4. Mixed stack where proposed goal appears FIRST -> grand_goal selects first authorized goal (G-2)
        (art / "goal_stack.md").write_text(
            "| ID | Goal | Closing Check |\n"
            "|---|---|---|\n"
            "| G-1 | (Proposed.) Unratified first goal | TBD |\n"
            "| G-2 | Active authorized goal | Gate passes |\n",
            encoding="utf-8",
        )
        rc, out, _ = _cli("status", "--repo", str(repo))
        assert rc == 0
        d4 = json.loads(out)
        rec4 = d4["recommendation"]
        assert rec4["active_goal_ids"] == ["G-2"], rec4
        assert rec4["excluded_goal_ids"] == ["G-1"], rec4
        assert d4["context"]["grand_goal"] == "G-2: Active authorized goal", d4["context"]["grand_goal"]


def main() -> int:
    test_status_without_stacks_is_an_error()
    test_continuation_lines_and_owner_wording_fail_closed()
    test_links_to_a_nested_task_keep_its_block()
    test_owner_keywords_win_over_a_clause()
    test_struck_text_is_not_a_fence()
    test_an_indented_heading_still_opens_its_section()
    test_an_owner_listed_after_another_blocker_is_kept()
    test_colonless_prose_without_an_owner_is_not_a_block()
    test_a_none_clause_does_not_reach_later_fields()
    test_a_prose_fix_cell_does_not_inherit_a_block()
    test_unknown_keys_and_non_boolean_vetoes_are_rejected()
    test_vote_creative_uses_the_creative_floor()
    test_keywords_fences_and_linked_ids()
    test_unparsed_lines_are_warned_not_silent()
    test_below_floor_goes_on_to_the_next_item()
    test_section_metadata_blocks_bullet_below_it()
    test_section_metadata_wording_and_scope()
    test_an_item_that_names_the_owner_is_read_first()
    test_open_rows_that_name_the_owner()
    test_a_not_actionable_section_is_left_out_and_reported()
    test_a_left_out_item_still_blocks_what_names_it()
    test_what_counts_as_a_not_actionable_section()
    test_a_blocking_preamble_is_reported_for_both_stacks()
    test_underscore_emphasis_does_not_hide_a_name()
    test_read_first_items_count_below_the_floor_and_in_checklists()
    test_vote_ledger_baseline_and_bad_input()
    test_ids_stay_apart_and_a_repeated_id_keeps_its_strictest_block()
    test_a_ledger_write_waits_for_the_lock()
    test_read_first_items_keep_the_run_open()
    test_every_vote_flag_reaches_the_vote()
    test_ledger_survives_a_cut_line_and_reports_path_errors()
    test_exact_margin_is_enough()
    test_scientific_lenses_accepted()
    test_baseline_margin_gate()
    test_falsifier_and_require_verified_veto()
    test_model_family_independence()
    test_record_cli_appends_scientific_ledger()
    test_review_p1_regressions()
    test_review_p2_regressions()
    test_vote_selects_highest_non_vetoed_score()
    test_hard_veto_and_owner_reserved_cannot_be_outvoted()
    test_tie_break_prefers_higher_min_then_reversible_then_cost()
    test_malformed_and_incomplete_ballots_fail_closed()
    test_state_machine_seal_and_creative_inspection()
    test_parse_jstack_and_ledger()
    test_rounding_floor_consistency_and_nested_waiting()
    test_rows_blocked_by_others_wait_and_are_not_actionable()
    test_v2_hash_chain_tamper_and_legacy_bridge()
    test_v2_complexity_weight_and_robust_voter_floor()
    test_v2_posture_localized_freeze_and_git_siblings()
    test_v2_lesson_fail_closed_and_promotion_candidates()
    test_v2_export_work_scroll_firewall_and_interop()
    test_v3_continuous_adaptive_pree_gdss_and_recovery()
    test_v3_agsdr_exploration_and_non_stagnation_guards()
    test_v3_goal_authority_excludes_proposed_and_unauthorized()
    print("OCMA_AUTOMATA_SELFTEST_PASS", flush=True)
    return 0


def test_legacy_state_aliases_map_to_canonical() -> None:
    for legacy, canonical in au.LEGACY_STATE_ALIASES.items():
        st = au.AutomataState(grand_goal="G-1", state=legacy)
        nxt, _ = au.next_transition(st)
        assert nxt == canonical, (legacy, nxt, canonical)


if __name__ == "__main__":
    raise SystemExit(main())


def test_default_and_custom_owner_aliases_cli_and_env(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    art = repo / "artifacts"
    art.mkdir(parents=True)
    (art / "goal_stack.md").write_text("# goal stack\n| G-1 | Ship tool | Gate green |\n", encoding="utf-8")
    (art / "todo_stack.md").write_text(
        "# todo stack\n- task-1 Confirm release. Blocked by: customlead.\n",
        encoding="utf-8",
    )
    (art / "open_stack.md").write_text("# open stack\n", encoding="utf-8")
    monkeypatch.delenv("OCMA_OWNER_ALIASES", raising=False)
    try:
        rc, out, err = _cli("status", "--repo", str(repo))
        assert rc == 0, err
        data = json.loads(out)
        assert data["counts"]["todo_waiting"] == 1
        assert data["counts"]["todo_owner_blocked"] == 0

        rc2, out2, err2 = _cli("status", "--repo", str(repo), "--owner-aliases", "customlead")
        assert rc2 == 0, err2
        data2 = json.loads(out2)
        assert data2["counts"]["todo_owner_blocked"] == 1
        assert data2["counts"]["todo_waiting"] == 0

        monkeypatch.setenv("OCMA_OWNER_ALIASES", "customlead")
        rc3, out3, err3 = _cli("status", "--repo", str(repo))
        assert rc3 == 0, err3
        data3 = json.loads(out3)
        assert data3["counts"]["todo_owner_blocked"] == 1
    finally:
        au.configure_owner_aliases(("pi", "lead", "owner"))


def _make_phase_b_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    art = repo / "artifacts"
    art.mkdir(parents=True)
    (art / "goal_stack.md").write_text("# goal stack\n| G-1 | Ship tool | Gate green |\n", encoding="utf-8")
    (art / "todo_stack.md").write_text("# todo stack\n- task-1 Check output.\n", encoding="utf-8")
    (art / "open_stack.md").write_text("# open stack\n", encoding="utf-8")
    b5 = repo / "formations" / "ocma-adaptive-routing" / "B5_SEAL_MANIFEST.json"
    b5.parent.mkdir(parents=True)
    b5.write_text(json.dumps({"frozen_files": {"sealed/b5_file.py": "aa" * 32}}), encoding="utf-8")
    v2 = repo / "cases" / "ocma2_routing_v2" / "V2_SEAL_MANIFEST.json"
    v2.parent.mkdir(parents=True)
    v2.write_text(json.dumps({"files": {"tools/expenditure_guard.py": "bb" * 32}}), encoding="utf-8")
    return repo


def _write_review_record(
    path: Path,
    *,
    work: str = "p-gate",
    reviewer: str = "reviewer_b",
    closed: bool = True,
) -> Path:
    rec = {
        "work": work,
        "track": "mathcode",
        "objective": "Verify gate",
        "author": "writer_a",
        "attacks": [
            {
                "id": "A1",
                "by": reviewer,
                "kind": "logic",
                "rule": "R1",
                "locator": "tools/x.py:1",
                "claim": "Edge case uncovered",
                "defence": {"by": "writer_a", "response": "concede", "evidence": "added test"},
                "repair": {
                    "evidence": "fixed",
                    "recheck": {
                        "by": reviewer,
                        "outcome": "fixed" if closed else "not_fixed",
                        "evidence": "re-ran",
                    },
                },
            }
        ],
        "reviews": [
            {
                "by": reviewer,
                "axes": [18, 18, 18, 18, 18],
                "reasons": {
                    str(i): (["A1"] if (i == 1 and not closed) else ["limit: ok"])
                    for i in range(1, 6)
                },
            }
        ],
    }
    path.write_text(json.dumps(rec), encoding="utf-8")
    return path


def test_propose_blocks_sealed_paths_and_accepts_unsealed(tmp_path: Path) -> None:
    repo = _make_phase_b_repo(tmp_path)
    ledger = tmp_path / "ledger.jsonl"

    for bad_target in (
        "sealed/b5_file.py",
        "tools/expenditure_guard.py",
        "cases/ocma2_routing_v2/V2_SEAL_MANIFEST.json",
        "tools",
        ".",
        "../outside.py",
    ):
        rc, _, err = _cli(
            "propose",
            "--ledger", str(ledger),
            "--repo", str(repo),
            "--proposal-id", "prop-bad",
            "--source-workflow", "ocma-aux-gdss",
            "--trigger-type", "recurring_lesson",
            "--evidence-ref", "lesson:1",
            "--mechanism", "missing check",
            "--target-layer", "validator",
            "--authority-class", "agent_reversible_gate",
            "--target-path", bad_target,
            "--planted-defect-check", "test_bad_input",
            "--metric", "catches",
            "--review-after", "2027-02-01",
        )
        assert rc == 2, f"Expected exit 2 for {bad_target}, got {rc}: {err}"

    rc, out, err = _cli(
        "propose",
        "--ledger", str(ledger),
        "--repo", str(repo),
        "--proposal-id", "prop-1",
        "--source-workflow", "ocma-aux-gdss",
        "--trigger-type", "recurring_lesson",
        "--evidence-ref", "lesson:1",
        "--mechanism", "missing check",
        "--target-layer", "validator",
        "--authority-class", "agent_reversible_gate",
        "--target-path", "tools/new_guard.py",
        "--planted-defect-check", "test_bad_input",
        "--metric", "catches",
        "--review-after", "2027-02-01",
    )
    assert rc == 0, err
    rec = json.loads(out)
    assert rec["event"] == "proposal"
    assert rec["state"] == "PROPOSED"

    rc_dup, _, _ = _cli(
        "propose",
        "--ledger", str(ledger),
        "--repo", str(repo),
        "--proposal-id", "prop-1",
        "--source-workflow", "ocma-aux-gdss",
        "--trigger-type", "recurring_lesson",
        "--evidence-ref", "lesson:2",
        "--mechanism", "dup",
        "--target-layer", "validator",
        "--authority-class", "agent_reversible_gate",
        "--target-path", "tools/new_guard.py",
        "--planted-defect-check", "test_bad_input",
        "--metric", "catches",
        "--review-after", "2027-02-01",
    )
    assert rc_dup == 2


def test_verify_proposal_fail_closed_and_authority_split(tmp_path: Path) -> None:
    repo = _make_phase_b_repo(tmp_path)
    ledger = tmp_path / "ledger.jsonl"

    for pid, layer, auth in (
        ("p-gate", "validator", "agent_reversible_gate"),
        ("p-spec", "formation", "workflow_spec"),
    ):
        rc, _, err = _cli(
            "propose",
            "--ledger", str(ledger),
            "--repo", str(repo),
            "--proposal-id", pid,
            "--source-workflow", "stream",
            "--trigger-type", "evaluator_defect",
            "--evidence-ref", "ev:1",
            "--mechanism", "guard gap",
            "--target-layer", layer,
            "--authority-class", auth,
            "--target-path", "tools/g.py" if layer == "validator" else "formations/README.md",
            "--planted-defect-check", "test_gap",
            "--metric", "caught",
            "--review-after", "2027-02-01",
            "--proposer", "writer_a",
        )
        assert rc == 0, err

    # Fail closed if any boolean missing
    rc_miss, _, _ = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-gate",
        "--baseline-sha", "aaa",
        "--candidate-sha", "bbb",
        "--planted-defect-red",
        "--post-fix-green",
    )
    assert rc_miss == 2

    # Fail closed on unclosed review record or self-review
    open_rev = _write_review_record(tmp_path / "open_rev.json", work="p-gate", reviewer="reviewer_b", closed=False)
    rc_open, _, err_open = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-gate",
        "--baseline-sha", "aaa",
        "--candidate-sha", "bbb",
        "--planted-defect-red",
        "--post-fix-green",
        "--regression-suite-ok",
        "--review-record", str(open_rev),
        "--proposer", "writer_a",
    )
    assert rc_open == 2 and "not closed" in err_open, err_open

    self_rev = _write_review_record(tmp_path / "self_rev.json", work="p-gate", reviewer="writer_a", closed=True)
    rc_self, _, err_self = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-gate",
        "--baseline-sha", "aaa",
        "--candidate-sha", "bbb",
        "--planted-defect-red",
        "--post-fix-green",
        "--regression-suite-ok",
        "--review-record", str(self_rev),
        "--proposer", "writer_a",
    )
    assert rc_self == 2 and "attacked by the author" in err_self, err_self

    # Also test proposer override bypass: passing --proposer someone_else cannot hide recorded writer_a
    rc_ovr, _, err_ovr = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-gate",
        "--baseline-sha", "aaa",
        "--candidate-sha", "bbb",
        "--planted-defect-red",
        "--post-fix-green",
        "--regression-suite-ok",
        "--review-record", str(self_rev),
        "--proposer", "someone_else",
    )
    assert rc_ovr == 2 and "attacked by the author" in err_ovr, err_ovr

    # Also test proposer != review.author caught by automata's own non-writer guard
    mismatch_rev = _write_review_record(tmp_path / "mismatch_rev.json", work="p-gate", reviewer="reviewer_c", closed=True)
    rc_mm, _, err_mm = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-gate",
        "--baseline-sha", "aaa",
        "--candidate-sha", "bbb",
        "--planted-defect-red",
        "--post-fix-green",
        "--regression-suite-ok",
        "--review-record", str(mismatch_rev),
        "--proposer", "reviewer_c",
    )
    assert rc_mm == 2 and "Non-writer violation" in err_mm, err_mm

    closed_rev = _write_review_record(tmp_path / "closed_rev.json", work="p-gate", reviewer="reviewer_b", closed=True)
    rc_ok, out_ok, err_ok = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-gate",
        "--baseline-sha", "aaa",
        "--candidate-sha", "bbb",
        "--planted-defect-red",
        "--post-fix-green",
        "--regression-suite-ok",
        "--cost-delta", "0.5",
        "--review-record", str(closed_rev),
        "--proposer", "writer_a",
    )
    assert rc_ok == 0, err_ok
    assert json.loads(out_ok)["state"] == "APPLIED"

    spec_rev = _write_review_record(tmp_path / "spec_rev.json", work="p-spec", reviewer="reviewer_b", closed=True)
    rc_own, out_own, err_own = _cli(
        "verify-proposal",
        "--ledger", str(ledger),
        "--proposal-id", "p-spec",
        "--baseline-sha", "aaa",
        "--candidate-sha", "ccc",
        "--planted-defect-red",
        "--post-fix-green",
        "--regression-suite-ok",
        "--review-record", str(spec_rev),
        "--proposer", "writer_a",
    )
    assert rc_own == 0, err_own
    assert json.loads(out_own)["state"] == "AWAITING_OWNER"


def test_retire_check_counts_blocks_and_catches(tmp_path: Path) -> None:
    repo = _make_phase_b_repo(tmp_path)
    ledger = tmp_path / "ledger.jsonl"
    for pid in ("p-stale", "p-useful"):
        rev_path = _write_review_record(tmp_path / f"{pid}_rev.json", work=pid, reviewer="reviewer_b", closed=True)
        rc, _, err = _cli(
            "propose",
            "--ledger", str(ledger),
            "--repo", str(repo),
            "--proposal-id", pid,
            "--source-workflow", "stream",
            "--trigger-type", "stagnation",
            "--evidence-ref", "blk:1",
            "--mechanism", f"m-{pid}",
            "--target-layer", "test",
            "--authority-class", "agent_reversible_gate",
            "--target-path", f"tools/{pid}.py",
            "--planted-defect-check", f"test_{pid}",
            "--metric", "catches",
            "--window-blocks", "3",
            "--min-catches", "1",
            "--review-after", "2027-02-01",
            "--proposer", "writer_a",
        )
        assert rc == 0, err
        rc, _, err = _cli(
            "verify-proposal",
            "--ledger", str(ledger),
            "--proposal-id", pid,
            "--baseline-sha", "aaa",
            "--candidate-sha", "bbb",
            "--planted-defect-red",
            "--post-fix-green",
            "--regression-suite-ok",
            "--review-record", str(rev_path),
            "--proposer", "writer_a",
        )
        assert rc == 0, err

    # Record 3 passing checkpoints and 1 catch for p-useful
    for i in range(3):
        rc, _, err = _cli(
            "record", "--event", "checkpoint", "--ledger", str(ledger),
            "--summary", f"block {i}", "--outcome", "pass", "--sha", f"sha{i}",
        )
        assert rc == 0, err
    rc, _, err = _cli(
        "record", "--event", "proposal_catch", "--ledger", str(ledger),
        "--proposal-id", "p-useful", "--summary", "caught regression", "--outcome", "pass",
    )
    assert rc == 0, err

    # A non-pass proposal_catch does NOT count as a catch
    rc, _, err = _cli(
        "record", "--event", "proposal_catch", "--ledger", str(ledger),
        "--proposal-id", "p-stale", "--summary", "false alarm", "--outcome", "fail",
    )
    assert rc == 0, err

    rc, out, err = _cli("retire-check", "--ledger", str(ledger))
    assert rc == 0, err
    rep = json.loads(out)
    assert rep["retire_candidates"] == ["p-stale"]
    by_id = {p["proposal_id"]: p for p in rep["proposals"]}
    assert by_id["p-stale"]["status"] == "RETIRE_CANDIDATE"
    assert by_id["p-useful"]["status"] == "ACTIVE"
    assert by_id["p-useful"]["catches"] == 1


def test_stream_cursor_persistence_and_claim_card_threshold(tmp_path: Path) -> None:
    repo = _make_phase_b_repo(tmp_path)
    ledger = tmp_path / "ledger.jsonl"

    rc, _, err = _cli(
        "record", "--event", "stream_cursor", "--ledger", str(ledger),
        "--summary", "cursor update", "--outcome", "info",
        "--stream-id", "stream-42",
        "--checkpoint-sha", "deadbeef",
        "--creative-cycles-done", "2",
        "--handoff-cursor", "cursor-009",
    )
    assert rc == 0, err

    for i in range(9):
        rc, _, err = _cli(
            "record", "--event", "falsifier", "--ledger", str(ledger),
            "--summary", f"claim {i}", "--outcome", "pass",
            "--claim-id", f"C-{i}", "--changed-lines", "12",
        )
        assert rc == 0, err

    rc, out9, err = _cli("status", "--repo", str(repo), "--ledger", str(ledger))
    assert rc == 0, err
    d9 = json.loads(out9)
    assert d9["resume"]["stream_id"] == "stream-42"
    assert d9["resume"]["checkpoint_sha"] == "deadbeef"
    assert d9["resume"]["creative_cycles_done"] == 2
    assert d9["resume"]["handoff_cursor"] == "cursor-009"
    assert d9["resume"]["distinct_claim_ids"] == 9
    assert d9["resume"]["claim_card_audit_due"] is False

    rc, _, err = _cli(
        "record", "--event", "falsifier", "--ledger", str(ledger),
        "--summary", "claim 9", "--outcome", "pass",
        "--claim-id", "C-9", "--changed-lines", "5",
    )
    assert rc == 0, err
    rc, out10, err = _cli("status", "--repo", str(repo), "--ledger", str(ledger))
    assert rc == 0, err
    d10 = json.loads(out10)
    assert d10["resume"]["distinct_claim_ids"] == 10
    assert d10["resume"]["claim_card_audit_due"] is True
    assert d10["recommendation"]["mode"] == "GDSS"


def test_status_budget_ledger_readonly_and_horizon_dag(tmp_path: Path) -> None:
    repo = _make_phase_b_repo(tmp_path)
    budget_ok = tmp_path / "budget_ok.jsonl"
    budget_ok.write_text(
        "\n".join([
            json.dumps({"type": "init", "authorized_cap": 10.0, "unit": "requests", "monetary_overage_cap_usd": 0.0}),
            json.dumps({"type": "reserve", "reservation_id": "r1", "reserved_units": 3.0}),
            json.dumps({"type": "settle", "reservation_id": "r1", "billed_units": 3.0, "outcome": "ok"}),
        ]) + "\n",
        encoding="utf-8",
    )
    budget_spent = tmp_path / "budget_spent.jsonl"
    budget_spent.write_text(
        "\n".join([
            json.dumps({"type": "init", "authorized_cap": 2.0, "unit": "requests"}),
            json.dumps({"type": "reserve", "reservation_id": "r1", "reserved_units": 2.0}),
            json.dumps({"type": "settle", "reservation_id": "r1", "billed_units": 2.0, "outcome": "ok"}),
        ]) + "\n",
        encoding="utf-8",
    )
    before_bytes = budget_spent.read_bytes()

    dag = tmp_path / "dag.json"
    dag.write_text(
        json.dumps([
            {"task_id": "t1", "title": "First", "dependencies": [], "authorized": True, "gate_passed": True, "status": "done"},
            {"task_id": "t2", "title": "Second", "dependencies": ["t1"], "authorized": True, "status": "pending", "priority": 5, "estimated_cost": 1.0},
        ]),
        encoding="utf-8",
    )

    rc, out, err = _cli("status", "--repo", str(repo), "--budget-ledger", str(budget_ok), "--horizon-dag", str(dag))
    assert rc == 0, err
    data = json.loads(out)
    assert data["budget_ledger"]["remaining_available"] == 7.0
    assert data["horizon"]["state"] == "CONTINUE"
    assert data["horizon"]["next_task_id"] == "t2"

    rc2, out2, err2 = _cli("status", "--repo", str(repo), "--budget-ledger", str(budget_spent), "--horizon-dag", str(dag))
    assert rc2 == 0, err2
    data2 = json.loads(out2)
    assert data2["recommendation"]["canonical_stop"] == "RESOURCES_EXHAUSTED"
    assert data2["horizon"]["state"] == "RESOURCES_EXHAUSTED"
    assert budget_spent.read_bytes() == before_bytes

    bad_budget = tmp_path / "budget_bad.jsonl"
    bad_budget.write_text("", encoding="utf-8")
    rc3, _, _ = _cli("status", "--repo", str(repo), "--budget-ledger", str(bad_budget))
    assert rc3 == 2
