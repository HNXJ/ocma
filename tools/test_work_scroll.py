"""Tests for interoperable work scrolls, deduplication, and privacy boundaries."""

from __future__ import annotations

import json

import pytest

from tools.work_scroll import (
    GENESIS_HASH,
    WorkScroll,
    adapt_jaxfne_trace_to_scroll,
    append_chained_scroll,
    append_scroll,
    canonical_event_id,
    compute_block_hash,
    export_public_scrolls,
    load_scrolls,
    summarize_natural_scrolls,
    validate_scroll,
    verify_scroll_chain,
)


def test_round_trip_and_unknown_optional_fields(tmp_path) -> None:
    path = tmp_path / "scrolls.jsonl"
    scroll = WorkScroll(
        event_id=canonical_event_id("ocma", "e01ceebf", "Adaptive horizon runtime"),
        project="ocma",
        objective="Adaptive horizon runtime",
        baseline_rev="fec33586",
        result_rev="e01ceebf",
        outcome="accepted",
        evidence_refs=("evidence/ocma2_routing/b6_confirmatory_report_2026-12-04.md",),
        visibility="public",
        costs=None,
        feedback=None,
    )
    assert append_scroll(path, scroll) is True
    loaded = load_scrolls(path)
    assert loaded == (scroll,)
    assert loaded[0].costs is None
    assert loaded[0].feedback is None


def test_idempotent_deduplication_prevents_overwrite(tmp_path) -> None:
    path = tmp_path / "scrolls.jsonl"
    eid = canonical_event_id("jaxfne", "64531e43", "JaxFNE 0.5.13 Adaptive Execution Horizon")
    first = WorkScroll(
        event_id=eid,
        project="jaxfne",
        objective="JaxFNE 0.5.13 Adaptive Execution Horizon",
        baseline_rev="7a3c4366",
        result_rev="64531e43",
        outcome="accepted",
        evidence_refs=("evidence/jaxfne_0513_operational_case_study_2026-12-06.md",),
        visibility="public",
    )
    duplicate = WorkScroll(
        event_id=eid,
        project="jaxfne",
        objective="JaxFNE 0.5.13 Adaptive Execution Horizon",
        baseline_rev="7a3c4366",
        result_rev="64531e43",
        outcome="failed",
        evidence_refs=("evidence/other.md",),
        visibility="public",
    )
    assert append_scroll(path, first) is True
    assert append_scroll(path, duplicate) is False
    loaded = load_scrolls(path)
    assert loaded == (first,)
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1


def test_adapt_jaxfne_trace_and_observational_summary() -> None:
    sample_trace = {
        "campaign": "JaxFNE 0.5.13 Adaptive Execution Horizon",
        "date": "2026-12-05",
        "owner_interventions": 1,
        "rc_sha": "64531e431037413531bc7a63cb2da4b482c87b4a",
        "blocks": [{"sha": "7a3c4366"}],
        "gpu_sweep_wall_s": 1840.81,
    }
    scroll = adapt_jaxfne_trace_to_scroll(
        sample_trace,
        source_ref="evidence/jaxfne_0513_operational_case_study_2026-12-06.md",
        visibility="public",
        feedback="Keep fallback reviewer lane when CLI quota limits hit.",
    )
    summary = summarize_natural_scrolls([scroll])
    assert summary["evidence_kind"] == "observational_non_comparative"
    assert summary["total_scrolls"] == 1
    assert summary["by_outcome"] == {"unknown": 1}, "the trace names no outcome, so none may be invented"
    assert scroll.formation is None
    said = adapt_jaxfne_trace_to_scroll({**sample_trace, "outcome": "failed", "formation": "A2"}, source_ref="docs/x.md")
    assert (said.outcome, said.formation) == ("failed", "A2")
    with pytest.raises(ValueError, match="evidence_refs"):
        adapt_jaxfne_trace_to_scroll(sample_trace, source_ref="docs/x.md", evidence_refs="/home/user/s.json")
    assert summary["known_owner_interventions"] == 1
    assert summary["known_cost_records"] == 1
    assert summary["unknown_cost_records"] == 0


def test_privacy_boundary_filters_private_and_rejects_leaks() -> None:
    private_scroll = WorkScroll(
        event_id="scroll-priv-1",
        project="private_store",
        objective="Private knowledge sync",
        baseline_rev="889d7d58",
        result_rev="391c3b18",
        outcome="completed",
        evidence_refs=("artifacts/ref/portfolio_learning_loop_2026-12-06.md",),
        visibility="private",
        source_record="/home/user/workspace/main/private_store/artifacts/state.md",
    )
    public_scroll = WorkScroll(
        event_id="scroll-pub-1",
        project="jaxfne",
        objective="Public release",
        baseline_rev="7a3c4366",
        result_rev="64531e43",
        outcome="accepted",
        evidence_refs=("PyPI:jaxfne==0.5.13",),
        visibility="public",
    )
    assert export_public_scrolls([private_scroll, public_scroll]) == (public_scroll,)

    for bad_ref in (
        "/home/user/secret.json",
        "/mnt/f/warehouse/trace.json",
        "D:\\repos\\jynx\\state.md",
        "HNXJ/jynx@889d7d58",
    ):
        leaky = WorkScroll(
            event_id="scroll-leak",
            project="ocma",
            objective="Leaky",
            baseline_rev="a",
            result_rev="b",
            outcome="completed",
            evidence_refs=(bad_ref,),
            visibility="public",
        )
        with pytest.raises(ValueError, match="leaks private"):
            validate_scroll(leaky)


def test_optional_handoff_and_numeric_costs_validation(tmp_path) -> None:
    scroll = WorkScroll(
        event_id="scroll-handoff-1",
        project="ocma",
        objective="Handoff validation",
        baseline_rev="aaaa1111",
        result_rev="bbbb2222",
        outcome="accepted",
        evidence_refs=("evidence/receipt.md",),
        costs={"wall_s": 12.5, "tokens_out": 100},
        handoff={"from": "ocma", "to": "harness", "artifact": "SYNTHESIS.md", "check": "pytest -q"},
    )
    path = tmp_path / "scrolls.jsonl"
    assert append_scroll(path, scroll) is True
    loaded = load_scrolls(path)
    assert loaded[0].handoff == {"from": "ocma", "to": "harness", "artifact": "SYNTHESIS.md", "check": "pytest -q"}

    # Backward compatibility when handoff is absent in raw JSON dict
    raw = scroll.to_dict()
    del raw["handoff"]
    assert WorkScroll.from_dict(raw).handoff is None

    for bad_costs in ({"wall_s": -1.0}, {"wall_s": float("nan")}, {"wall_s": float("inf")}, {"wall_s": "12s"}, {"wall_s": True}):
        bad = WorkScroll(
            event_id="scroll-bad-cost",
            project="ocma",
            objective="Bad cost",
            baseline_rev="a",
            result_rev="b",
            outcome="accepted",
            evidence_refs=("evidence/r.md",),
            costs=bad_costs,
        )
        with pytest.raises(ValueError, match="cost"):
            validate_scroll(bad)

    for bad_handoff in ({"from": "ocma", "to": "harness"}, {"from": "ocma", "to": "", "artifact": "a", "check": "c"}):
        bad_h = WorkScroll(
            event_id="scroll-bad-handoff",
            project="ocma",
            objective="Bad handoff",
            baseline_rev="a",
            result_rev="b",
            outcome="accepted",
            evidence_refs=("evidence/r.md",),
            handoff=bad_handoff,
        )
        with pytest.raises(ValueError, match="handoff"):
            validate_scroll(bad_h)


@pytest.mark.parametrize("text", [
    "file=/home/user/x.csv", "see:/mnt/f/data", "file:///home/user/x", "C:/Users/user/x", "/root/secrets",
    "/Volumes/drive/x", "git@github.com:HNXJ/ocma-private.git",
    "gcc -I/home/user/x a.c", "gcc -isystem/home/user/x a.c", "../../../home/user/x.py", "see ../mnt/d/x", "../../media/user/drive/x",
    "../../home/user", "../mnt/d", "../../Users/Some User/x", "./../../root/x",
    "../home/user/.ssh/key", "../root/.ssh/key", "../Users/user/x",
])
def test_private_paths_are_rejected_wherever_they_stand(text: str) -> None:
    raw = dict(event_id="e", project="p", objective="o", baseline_rev="a", result_rev="b", visibility="public", outcome="completed",
               evidence_refs=["docs/x.md"], feedback=text)
    with pytest.raises(ValueError, match="leaks private"):
        validate_scroll(WorkScroll.from_dict(raw))
    for fine in ("https://example.org/home/x and docs/home/y.md", "docs-a/home/x.md", "./media/fig1.png", "../media/fig1.png",
                 "./home/index.md", "../home/index.md", "![f](../media/f.png)", "../media/figures/fig1.png",
                 "../users/models.py", "../volumes/a.py"):
        validate_scroll(WorkScroll.from_dict({**raw, "feedback": fine}))


RAW = dict(event_id="e", project="p", objective="o", baseline_rev="a", result_rev="b", outcome="completed",
           evidence_refs=["docs/x.md"], visibility="public")


@pytest.mark.parametrize("field", ["event_id", "project", "objective", "baseline_rev", "result_rev", "outcome", "visibility"])
def test_a_required_field_is_never_filled_in(field: str) -> None:
    for raw in ({**RAW, field: None}, {k: v for k, v in RAW.items() if k != field}):
        with pytest.raises(ValueError, match=field):
            WorkScroll.from_dict(raw)


@pytest.mark.parametrize("field, value", [
    ("evidence_refs", [None]), ("failures", [None]), ("owner_interventions", -3), ("owner_interventions", True),
    ("owner_interventions", "2"), ("feedback", 5), ("costs", ["usd"]), ("costs", {"usd": "1"}),
    ("handoff", {"from": None, "to": "b", "artifact": "c", "check": "d"}), ("handoff", "x"),
])
def test_a_field_of_the_wrong_type_is_refused(field: str, value: object) -> None:
    with pytest.raises(ValueError, match=field.rstrip("s")):
        validate_scroll(WorkScroll.from_dict({**RAW, field: value}))


def test_append_keeps_a_ledger_whose_last_line_is_unfinished_readable(tmp_path) -> None:
    path = tmp_path / "scrolls.jsonl"
    first = WorkScroll.from_dict({**RAW, "feedback": "a\u2028b"})
    path.write_text(json.dumps(first.to_dict(), ensure_ascii=False), encoding="utf-8")  # no final newline
    second = WorkScroll.from_dict({**RAW, "event_id": "f"})
    assert append_scroll(path, second) is True
    assert load_scrolls(path) == (first, second)


def test_a_single_string_is_not_a_list_of_references() -> None:
    raw = dict(event_id="e", project="p", objective="o", baseline_rev="a", result_rev="b", visibility="public", outcome="completed",
               evidence_refs="a.json")
    with pytest.raises(ValueError, match="evidence_refs"):
        WorkScroll.from_dict(raw)


def test_a_path_in_a_single_failure_string_does_not_pass_the_privacy_check() -> None:
    raw = dict(event_id="e", project="p", objective="o", baseline_rev="a", result_rev="b", visibility="public", outcome="failed", evidence_refs=[])
    with pytest.raises(ValueError, match="failures"):
        WorkScroll.from_dict({**raw, "failures": "/home/someone/secret.csv"})


@pytest.mark.parametrize("trace", [{}, {"outcome": None}])
def test_a_trace_without_an_outcome_gives_a_valid_scroll_that_says_unknown(trace) -> None:
    scroll = adapt_jaxfne_trace_to_scroll({"campaign": "t", "rc_sha": "b2", **trace}, source_ref="docs/x.md")
    validate_scroll(scroll)
    assert scroll.outcome == "unknown"


@pytest.mark.parametrize("line", ["5", "null", '"x"', "[]"])
def test_a_line_that_is_not_an_object_is_refused(tmp_path, line) -> None:
    (tmp_path / "s.jsonl").write_text(line + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="object"):
        load_scrolls(tmp_path / "s.jsonl")


def test_chained_scroll_append_verify_and_idempotency(tmp_path) -> None:
    path = tmp_path / "chain.jsonl"
    s1 = WorkScroll(
        event_id=canonical_event_id("ocma", "11111111", "Plan step"),
        project="ocma",
        objective="Plan step",
        baseline_rev="00000000",
        result_rev="11111111",
        outcome="completed",
        evidence_refs=("evidence/plan.md",),
        visibility="public",
        phase="plan",
    )
    s2 = WorkScroll(
        event_id=canonical_event_id("ocma", "22222222", "Verify step"),
        project="ocma",
        objective="Verify step",
        baseline_rev="11111111",
        result_rev="22222222",
        outcome="accepted",
        evidence_refs=("evidence/verify.md",),
        visibility="public",
        phase="verify",
    )
    c1 = append_chained_scroll(path, s1)
    assert c1 is not None
    assert c1.prev_hash == GENESIS_HASH
    assert c1.block_hash == compute_block_hash(s1, prev_hash=GENESIS_HASH)
    assert append_chained_scroll(path, s1) is None

    c2 = append_chained_scroll(path, s2)
    assert c2 is not None
    assert c2.prev_hash == c1.block_hash
    report = verify_scroll_chain(path)
    assert report == {"ok": True, "count": 2, "head_hash": c2.block_hash, "errors": []}


def test_chained_scroll_detects_tamper_swap_and_privacy_leak(tmp_path) -> None:
    path = tmp_path / "chain.jsonl"
    s1 = WorkScroll.from_dict({**RAW, "event_id": "e1", "phase": "plan"})
    s2 = WorkScroll.from_dict({**RAW, "event_id": "e2", "phase": "verify"})
    append_chained_scroll(path, s1)
    append_chained_scroll(path, s2)

    lines = path.read_text(encoding="utf-8").splitlines()
    tampered = json.loads(lines[0])
    tampered["objective"] = "O_tampered"
    bad_path = tmp_path / "tampered.jsonl"
    bad_path.write_text(json.dumps(tampered, sort_keys=True) + "\n" + lines[1] + "\n", encoding="utf-8")
    r_tamper = verify_scroll_chain(bad_path)
    assert r_tamper["ok"] is False and any("block_hash mismatch" in e for e in r_tamper["errors"])

    swapped_path = tmp_path / "swapped.jsonl"
    swapped_path.write_text(lines[1] + "\n" + lines[0] + "\n", encoding="utf-8")
    r_swap = verify_scroll_chain(swapped_path)
    assert r_swap["ok"] is False and any("prev_hash mismatch" in e for e in r_swap["errors"])

    injected = json.loads(lines[0])
    injected["injected"] = "evil"
    inj_path = tmp_path / "injected.jsonl"
    inj_path.write_text(json.dumps(injected, sort_keys=True) + "\n" + lines[1] + "\n", encoding="utf-8")
    r_inj = verify_scroll_chain(inj_path)
    assert r_inj["ok"] is False and any("unexpected keys" in e for e in r_inj["errors"])

    missing_hash = json.loads(lines[0])
    del missing_hash["block_hash"]
    mh_path = tmp_path / "missing_hash.jsonl"
    mh_path.write_text(json.dumps(missing_hash, sort_keys=True) + "\n" + lines[1] + "\n", encoding="utf-8")
    r_mh = verify_scroll_chain(mh_path)
    assert r_mh["ok"] is False and any("missing block_hash" in e for e in r_mh["errors"])
    assert any("prev_hash mismatch" in e for e in r_mh["errors"])

    leaky = WorkScroll.from_dict({**RAW, "event_id": "e3", "evidence_refs": ["/home/alice/secret.txt"], "phase": "execute"})
    with pytest.raises(ValueError, match="leaks private"):
        append_chained_scroll(path, leaky)

    legacy_path = tmp_path / "legacy.jsonl"
    append_scroll(legacy_path, WorkScroll.from_dict({**RAW, "event_id": "leg1"}))
    with pytest.raises(ValueError, match="unchained scroll file"):
        append_chained_scroll(legacy_path, WorkScroll.from_dict({**RAW, "event_id": "leg2", "phase": "verify"}))


def test_chained_scroll_rejects_invalid_phase_and_mismatched_hashes(tmp_path) -> None:
    path = tmp_path / "chain.jsonl"
    bad_phase = WorkScroll.from_dict({**RAW, "event_id": "badp", "phase": "invented"})
    with pytest.raises(ValueError, match="phase"):
        append_chained_scroll(path, bad_phase)
    good = WorkScroll.from_dict({**RAW, "event_id": "ok1", "phase": "freeze"})
    append_chained_scroll(path, good)
    bad_prev = WorkScroll.from_dict({**RAW, "event_id": "ok2", "prev_hash": GENESIS_HASH})
    with pytest.raises(ValueError, match="prev_hash"):
        append_chained_scroll(path, bad_prev)
