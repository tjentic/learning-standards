from datetime import UTC, datetime, timedelta

import pytest
from learning.events import (
    Answered,
    Asked,
    Imported,
    QuestionSource,
    Record,
    RecordError,
    SelfReport,
    Skipped,
    render_event,
)
from learning.locations import MapRef, Repository
from learning.verdict import Verdict

T0 = datetime(2026, 11, 30, 19, 0, tzinfo=UTC)
MAP_REF = MapRef(Repository("tjentic", "rust-standards"))


def ask(number: int = 1, minutes: int = 0, concept: str = "move") -> Asked:
    return Asked(
        id=number,
        concept=concept,
        at=T0 + timedelta(minutes=minutes),
        question="Why?",
        source=QuestionSource.BANK,
        map_commit="abc1234",
    )


def answer(
    asked: int = 1, minutes: int = 5, verdict: Verdict = Verdict.GOOD
) -> Answered:
    return Answered(
        asked=asked,
        at=T0 + timedelta(minutes=minutes),
        answer="Because.",
        met=("a", "b"),
        missed=(),
        hinted=False,
        verdict=verdict,
        judged_by="model",
    )


def record(*events: Asked | Answered | Skipped | Imported | SelfReport) -> Record:
    return Record("rust", MAP_REF, events)


def problems_of(*events: Asked | Answered | Skipped | Imported | SelfReport) -> str:
    with pytest.raises(RecordError, match="rust") as raised:
        record(*events)
    return "; ".join(raised.value.problems)


def test_a_record_with_a_closed_question_is_valid() -> None:
    result = record(ask(), answer())
    assert result.open_question() is None
    assert result.next_ask_id() == 2


def test_open_question_is_the_ask_nobody_closed() -> None:
    assert record(ask()).open_question() == ask()
    assert (
        record(ask(), Skipped(asked=1, at=T0 + timedelta(minutes=1))).open_question()
        is None
    )


def test_asking_while_a_question_is_open_is_refused() -> None:
    assert "still open" in problems_of(ask(1), ask(2, minutes=1))


def test_question_ids_count_up_from_one() -> None:
    assert "should be 1" in problems_of(ask(7))


def test_answering_an_unknown_or_closed_question_is_refused() -> None:
    assert "unknown question 3" in problems_of(ask(), answer(asked=3))
    assert "not the open one" in problems_of(ask(), answer(), answer(minutes=6))


def test_the_verdict_must_follow_from_the_checks() -> None:
    assert "the checks give good" in problems_of(ask(), answer(verdict=Verdict.HARD))


def test_a_check_cannot_be_both_met_and_missed() -> None:
    bad = Answered(
        asked=1,
        at=T0 + timedelta(minutes=1),
        answer="x",
        met=("a",),
        missed=("a",),
        hinted=False,
        verdict=Verdict.GOOD,
        judged_by="model",
    )
    assert "both met and missed" in problems_of(ask(), bad)


def test_an_answer_must_judge_at_least_one_check() -> None:
    bad = Answered(
        asked=1,
        at=T0 + timedelta(minutes=1),
        answer="x",
        met=(),
        missed=(),
        hinted=False,
        verdict=Verdict.GOOD,
        judged_by="model",
    )
    assert "judged no checks" in problems_of(ask(), bad)


def test_events_may_not_go_back_in_time() -> None:
    assert "earlier than the event before" in problems_of(
        ask(minutes=10), answer(minutes=5)
    )


def test_a_time_without_a_zone_is_refused() -> None:
    naive = Asked(
        id=1,
        concept="move",
        at=datetime(2026, 11, 30, 19, 0),
        question="Why?",
        source=QuestionSource.BANK,
        map_commit="abc",
    )
    assert "no zone" in problems_of(naive)


def test_parse_reads_what_render_event_writes() -> None:
    events = (
        ask(),
        answer(),
        ask(2, minutes=10),
        Skipped(asked=2, at=T0 + timedelta(minutes=11)),
        Imported(
            concept="bindings",
            at=T0 + timedelta(minutes=12),
            verdict=Verdict.GOOD,
            stability=30.0,
            source="legacy@5b116c4",
            note="rvalue = temporary",
        ),
        SelfReport(concept="move", at=T0 + timedelta(minutes=13)),
    )
    text = Record.new_text("rust", MAP_REF) + "".join(
        "\n" + render_event(e) for e in events
    )
    assert Record.parse(text, "rust.toml") == record(*events)


def test_render_event_writes_the_documented_shape() -> None:
    assert render_event(ask()) == (
        "[[event]]\n"
        'kind = "asked"\n'
        "id = 1\n"
        'concept = "move"\n'
        "at = 2026-11-30T19:00:00Z\n"
        'question = "Why?"\n'
        'source = "bank"\n'
        'map_commit = "abc1234"\n'
    )
    assert 'kind = "self-report"' in render_event(SelfReport(concept="move", at=T0))


def test_parse_reports_invalid_toml_unknown_keys_and_a_missing_map() -> None:
    with pytest.raises(RecordError, match="not valid TOML"):
        Record.parse("subject = ", "rust.toml")
    with pytest.raises(RecordError, match="map_ref"):
        Record.parse('subject = "rust"\n', "rust.toml")
    text = Record.new_text("rust", MAP_REF) + '\n[[event]]\nkind = "teleported"\n'
    with pytest.raises(RecordError, match="event"):
        Record.parse(text, "rust.toml")


def test_a_hand_set_self_report_verdict_is_refused() -> None:
    text = Record.new_text("rust", MAP_REF) + (
        '\n[[event]]\nkind = "self-report"\nconcept = "move"\n'
        'at = 2026-11-30T19:00:00Z\nverdict = "good"\n'
    )
    with pytest.raises(RecordError, match="verdict"):
        Record.parse(text, "rust.toml")


def test_appended_validates_the_new_event() -> None:
    base = record(ask())
    with pytest.raises(RecordError, match="still open"):
        base.appended(ask(2, minutes=1))
    assert (
        record(ask(), answer()).appended(ask(2, minutes=9)).open_question() is not None
    )
