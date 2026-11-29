from datetime import UTC, datetime, timedelta

from learning.concepts import ConceptMap
from learning.events import (
    Answered,
    Asked,
    Imported,
    QuestionSource,
    Record,
    SelfReport,
    Skipped,
)
from learning.locations import MapRef, Repository
from learning.progress import NextKind, Progress, due_reviews, next_step, replay
from learning.verdict import Status, Verdict

T0 = datetime(2026, 11, 29, 18, 0, tzinfo=UTC)
MAP_REF = MapRef(Repository("tjentic", "rust-standards"))


def exchange(
    number: int, concept: str, at: datetime, verdict: Verdict
) -> list[Asked | Answered]:
    met, missed = ((), ("a", "b")) if verdict is Verdict.AGAIN else (("a", "b"), ())
    return [
        Asked(
            id=number,
            concept=concept,
            at=at,
            question="Q",
            source=QuestionSource.BANK,
            map_commit="c",
        ),
        Answered(
            asked=number,
            at=at + timedelta(minutes=1),
            answer="A",
            met=met,
            missed=missed,
            hinted=verdict is Verdict.HARD,
            verdict=verdict,
            judged_by="m",
        ),
    ]


def record(*events: Asked | Answered | Skipped | Imported | SelfReport) -> Record:
    return Record("rust", MAP_REF, events)


def test_a_concept_with_no_events_is_unseen() -> None:
    assert replay(record()) == {}
    assert Progress("move").status is Status.UNSEEN


def test_three_good_answers_on_schedule_reach_fluent() -> None:
    now = T0
    events: list[Asked | Answered] = []
    for number in (1, 2, 3):
        events += exchange(number, "move", now, Verdict.GOOD)
        progress = replay(record(*events))["move"]
        assert progress.due is not None
        now = progress.due
    assert progress.status is Status.FLUENT
    assert progress.stability is not None
    assert progress.stability >= 21
    assert progress.evidence == 3


def test_repeated_hard_answers_stay_shaky() -> None:
    now = T0
    events: list[Asked | Answered] = []
    for number in range(1, 6):
        events += exchange(number, "move", now, Verdict.HARD)
        progress = replay(record(*events))["move"]
        assert progress.due is not None
        now = progress.due
    assert progress.status is Status.SHAKY


def test_a_good_answer_after_a_miss_does_not_restore_fluency_at_low_stability() -> None:
    events = exchange(1, "move", T0, Verdict.AGAIN) + exchange(
        2, "move", T0 + timedelta(days=1), Verdict.GOOD
    )
    progress = replay(record(*events))["move"]
    assert progress.latest is Verdict.GOOD
    assert progress.status is Status.SHAKY


def test_replay_is_deterministic_and_whole_days() -> None:
    events = exchange(1, "move", T0, Verdict.GOOD) + exchange(
        2, "move", T0 + timedelta(days=3), Verdict.HARD
    )
    first = replay(record(*events))
    assert first == replay(record(*events))
    due, reviewed = first["move"].due, first["move"].last_evidence
    assert due is not None
    assert reviewed is not None
    assert (due - reviewed).total_seconds() % 86400 == 0


def test_a_skipped_question_is_not_evidence() -> None:
    ask = exchange(1, "move", T0, Verdict.GOOD)[0]
    progress = replay(record(ask, Skipped(asked=1, at=T0 + timedelta(minutes=1))))[
        "move"
    ]
    assert progress.status is Status.UNSEEN
    assert progress.evidence == 0
    assert progress.last_asked == T0


def test_a_self_report_is_an_again_review() -> None:
    progress = replay(record(SelfReport(concept="move", at=T0)))["move"]
    assert progress.status is Status.SHAKY
    assert progress.latest is Verdict.AGAIN


def test_an_imported_fluent_concept_is_seeded_with_its_stability() -> None:
    imported = Imported(
        concept="move", at=T0, verdict=Verdict.GOOD, stability=30.0, source="x"
    )
    progress = replay(record(imported))["move"]
    assert progress.status is Status.FLUENT
    assert progress.due == T0 + timedelta(days=30)


def test_an_imported_shaky_concept_is_due_soon_and_a_miss_cuts_stability() -> None:
    fluent = Imported(
        concept="move", at=T0, verdict=Verdict.GOOD, stability=30.0, source="x"
    )
    events = [fluent, *exchange(1, "move", T0 + timedelta(days=30), Verdict.AGAIN)]
    progress = replay(record(*events))["move"]
    assert progress.stability is not None
    assert progress.stability < 5


def test_due_reviews_lists_the_most_overdue_first(map_text: str) -> None:
    concept_map = ConceptMap.parse(map_text, "map.toml")
    events = exchange(1, "move", T0, Verdict.AGAIN) + exchange(
        2, "bindings", T0 + timedelta(hours=1), Verdict.AGAIN
    )
    progress = replay(record(*events))
    later = T0 + timedelta(days=30)
    assert [p.concept for p in due_reviews(concept_map, progress, later)] == [
        "move",
        "bindings",
    ]
    assert due_reviews(concept_map, progress, T0) == []


def test_next_step_prefers_an_open_question_then_a_review_then_a_new_concept(
    map_text: str,
) -> None:
    concept_map = ConceptMap.parse(map_text, "map.toml")
    start = record()
    assert next_step(concept_map, start, replay(start), T0).concept == "bindings"

    reviewed = record(*exchange(1, "bindings", T0, Verdict.GOOD))
    soon = T0 + timedelta(hours=1)
    step = next_step(concept_map, reviewed, replay(reviewed), soon)
    assert (step.kind, step.concept) == (NextKind.NEW, "move")

    overdue = T0 + timedelta(days=60)
    step = next_step(concept_map, reviewed, replay(reviewed), overdue)
    assert (step.kind, step.concept) == (NextKind.REVIEW, "bindings")

    ask = Asked(
        id=2,
        concept="result",
        at=overdue,
        question="Q",
        source=QuestionSource.BANK,
        map_commit="c",
    )
    open_record = record(*reviewed.events, ask)
    step = next_step(concept_map, open_record, replay(open_record), overdue)
    assert (step.kind, step.concept) == (NextKind.OPEN, "result")


def test_a_prerequisite_unlocks_on_a_good_verdict_not_on_fluency(map_text: str) -> None:
    concept_map = ConceptMap.parse(map_text, "map.toml")
    hard = record(*exchange(1, "bindings", T0, Verdict.HARD))
    now = T0 + timedelta(hours=1)
    # A hard verdict leaves "move" locked, so "result" is next.
    assert next_step(concept_map, hard, replay(hard), now).concept == "result"
    good = record(*exchange(1, "bindings", T0, Verdict.GOOD))
    assert good.events and replay(good)["bindings"].status is Status.SHAKY
    assert next_step(concept_map, good, replay(good), now).concept == "move"


def test_next_step_reports_when_nothing_is_left(map_text: str) -> None:
    concept_map = ConceptMap.parse(map_text, "map.toml")
    events: list[Asked | Answered] = []
    for number, concept in enumerate(["bindings", "move", "borrowing", "result"], 1):
        events += exchange(
            number, concept, T0 + timedelta(minutes=10 * number), Verdict.GOOD
        )
    everything = record(*events)
    step = next_step(
        concept_map, everything, replay(everything), T0 + timedelta(hours=2)
    )
    assert step.kind is NextKind.NONE
    assert step.concept is None
