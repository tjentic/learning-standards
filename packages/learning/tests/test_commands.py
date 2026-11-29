from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from learning import commands
from learning.commands import (
    ChecksError,
    NothingToAskError,
    QuestionClosedError,
    QuestionOpenError,
    SubjectMismatchError,
    Workspace,
)
from learning.concepts import MapError, UnknownConceptError
from learning.errors import LearningError
from learning.events import Answered, QuestionSource, Skipped
from learning.locations import MapRef, Repository
from learning.memory import InMemoryGitHub
from learning.progress import NextKind
from learning.store import SubjectExistsError, UnknownSubjectError
from learning.verdict import Status, Verdict

PUBLISHER = Repository("tjentic", "rust-standards")
MAP_REF = MapRef(PUBLISHER)
IMMUTABLE = ("immutable", "shadowing")


@pytest.fixture
def started(workspace: Workspace) -> Workspace:
    commands.start(workspace, "rust", MAP_REF)
    return workspace


def good(workspace: Workspace, ask_id: int, concept_checks: tuple[str, ...]) -> None:
    commands.answer(
        workspace,
        "rust",
        ask_id,
        text="ok",
        met=concept_checks,
        missed=(),
        hinted=False,
        judged_by="model",
    )


def test_start_creates_the_record_and_rejects_a_subject_mismatch(
    workspace: Workspace,
) -> None:
    result = commands.start(workspace, "rust", MAP_REF)
    assert (result.path, result.concepts) == ("rust.toml", 4)
    with pytest.raises(SubjectExistsError, match="already has"):
        commands.start(workspace, "rust", MAP_REF)
    with pytest.raises(SubjectMismatchError, match="not cpp"):
        commands.start(workspace, "cpp", MAP_REF)


def test_next_begins_with_the_first_concept_and_hands_over_the_guidance(
    started: Workspace,
) -> None:
    result = commands.next_concept(started, "rust")
    assert result.kind is NextKind.NEW
    assert result.lesson is not None
    assert result.lesson.concept.id == "bindings"
    assert result.lesson.concept.approach == "Show shadowing before the rule."
    assert "Compare with C++" in result.lesson.teaching
    assert result.lesson.references == ("The Book",)


def test_ask_opens_a_bank_question_with_the_rubric(
    started: Workspace, github: InMemoryGitHub
) -> None:
    result = commands.ask(started, "rust")
    assert result.question.id == 1
    assert result.question.concept == "bindings"
    assert result.question.source is QuestionSource.BANK
    assert result.question.question == "Why does shadowing compile?"
    assert result.question.map_commit == github.head(PUBLISHER)
    assert [c.id for c in result.lesson.concept.checks] == ["immutable", "shadowing"]


def test_ask_refuses_while_a_question_is_open_and_next_lists_it_first(
    started: Workspace,
) -> None:
    commands.ask(started, "rust")
    with pytest.raises(QuestionOpenError, match="Question 1"):
        commands.ask(started, "rust")
    pending = commands.next_concept(started, "rust")
    assert pending.kind is NextKind.OPEN
    assert pending.question is not None
    assert pending.question.id == 1


def test_ask_takes_a_contextual_question_for_a_named_concept(
    started: Workspace,
) -> None:
    result = commands.ask(
        started, "rust", concept="borrowing", question="Why did my build fail?"
    )
    assert result.question.source is QuestionSource.CONTEXT
    assert result.question.question == "Why did my build fail?"
    assert [c.id for c in result.lesson.concept.checks] == ["rule", "dangling"]


def test_ask_needs_a_concept_for_a_contextual_question_and_knows_the_map(
    started: Workspace,
) -> None:
    with pytest.raises(NothingToAskError, match="--concept"):
        commands.ask(started, "rust", question="Why?")
    with pytest.raises(UnknownConceptError, match="nope"):
        commands.ask(started, "rust", concept="nope")


def test_the_bank_rotates_to_the_least_recently_asked_question(
    started: Workspace, workspace_at: Callable[[datetime], Workspace]
) -> None:
    first = commands.ask(started, "rust", concept="bindings")
    commands.skip(started, "rust", first.question.id)
    later = workspace_at(started.now + timedelta(minutes=5))
    second = commands.ask(later, "rust", concept="bindings")
    third_at = workspace_at(started.now + timedelta(minutes=10))
    commands.skip(later, "rust", second.question.id)
    third = commands.ask(third_at, "rust", concept="bindings")
    assert [
        first.question.question,
        second.question.question,
        third.question.question,
    ] == [
        "Why does shadowing compile?",
        "When do you write mut?",
        "Why does shadowing compile?",
    ]


def test_record_judges_the_checks_and_reports_the_new_status(
    started: Workspace,
) -> None:
    ask = commands.ask(started, "rust").question
    result = commands.answer(
        started,
        "rust",
        ask.id,
        text="They are immutable.",
        met=("immutable",),
        missed=("shadowing",),
        hinted=False,
        judged_by="model",
    )
    assert isinstance(result.event, Answered)
    assert result.event.verdict is Verdict.HARD
    assert result.concept == "bindings"
    assert result.progress.status is Status.SHAKY
    assert result.progress.due is not None


def test_record_rejects_incomplete_unknown_or_repeated_checks(
    started: Workspace,
) -> None:
    ask = commands.ask(started, "rust").question
    for met, missed in [
        (("immutable",), ()),
        (("immutable", "shadowing", "x"), ()),
        (("immutable",), ("immutable", "shadowing")),
    ]:
        with pytest.raises(ChecksError, match="partition"):
            commands.answer(
                started,
                "rust",
                ask.id,
                text="a",
                met=met,
                missed=missed,
                hinted=False,
                judged_by="m",
            )
    assert commands.next_concept(started, "rust").question is not None


def test_record_judges_against_the_map_the_question_was_asked_under(
    started: Workspace, github: InMemoryGitHub, map_text: str
) -> None:
    ask = commands.ask(started, "rust").question
    github.commit(
        PUBLISHER,
        {
            "standards/guide/concepts.toml": map_text.replace(
                'id = "immutable"', 'id = "renamed"'
            )
        },
    )
    good(started, ask.id, IMMUTABLE)
    assert (
        commands.show_concept(started, "rust", "bindings").answers[0].verdict
        is Verdict.GOOD
    )


def test_record_refuses_a_question_that_is_not_open(started: Workspace) -> None:
    with pytest.raises(QuestionClosedError, match="No question is open"):
        good(started, 1, IMMUTABLE)
    ask = commands.ask(started, "rust").question
    with pytest.raises(QuestionClosedError, match=f"Question {ask.id} is"):
        good(started, 9, IMMUTABLE)
    good(started, ask.id, IMMUTABLE)
    with pytest.raises(QuestionClosedError, match="is not open"):
        good(started, ask.id, IMMUTABLE)


def test_a_skip_closes_the_question_without_evidence(started: Workspace) -> None:
    ask = commands.ask(started, "rust").question
    result = commands.skip(started, "rust", ask.id)
    assert isinstance(result.event, Skipped)
    assert result.progress.status is Status.UNSEEN
    assert commands.next_concept(started, "rust").question is None


def test_struggling_records_an_again_review_for_a_known_concept(
    started: Workspace,
) -> None:
    result = commands.struggling(started, "rust", "move")
    assert result.progress.latest is Verdict.AGAIN
    assert result.progress.status is Status.SHAKY
    with pytest.raises(UnknownConceptError, match="nope"):
        commands.struggling(started, "rust", "nope")


def test_a_good_answer_unlocks_the_next_concept(started: Workspace) -> None:
    ask = commands.ask(started, "rust").question
    good(started, ask.id, IMMUTABLE)
    nxt = commands.next_concept(started, "rust")
    assert nxt.kind is NextKind.NEW
    assert nxt.lesson is not None
    assert nxt.lesson.concept.id == "move"


def test_due_lists_open_questions_then_reviews_within_the_daily_budget(
    started: Workspace, workspace_at: Callable[[datetime], Workspace]
) -> None:
    for concept in ("bindings", "result"):
        ask = commands.ask(started, "rust", concept=concept).question
        commands.answer(
            started,
            "rust",
            ask.id,
            text="no",
            met=(),
            missed=_checks(concept),
            hinted=False,
            judged_by="m",
        )
    later = workspace_at(started.now + timedelta(days=30))
    commands.ask(later, "rust", concept="move")
    result = commands.due(later, "rust", limit=1)
    assert [o.question.concept for o in result.open_questions] == ["move"]
    assert [r.concept for r in result.reviews] == ["bindings"]
    assert result.answered_today == 0
    everything = commands.due(later)
    assert [r.concept for r in everything.reviews] == ["bindings", "result"]


def _checks(concept: str) -> tuple[str, ...]:
    return {"bindings": IMMUTABLE, "result": ("both", "vs-option")}[concept]


def test_due_counts_todays_answers_against_the_budget(started: Workspace) -> None:
    ask = commands.ask(started, "rust").question
    commands.answer(
        started,
        "rust",
        ask.id,
        text="no",
        met=(),
        missed=IMMUTABLE,
        hinted=False,
        judged_by="m",
    )
    result = commands.due(started, "rust", limit=1)
    assert result.answered_today == 1
    assert result.reviews == ()


def test_show_summarises_concepts_one_concept_and_areas(started: Workspace) -> None:
    ask = commands.ask(started, "rust").question
    good(started, ask.id, IMMUTABLE)
    overview = commands.show_concepts(started, "rust")
    assert [(r.concept, r.progress.status) for r in overview.rows][:2] == [
        ("bindings", Status.SHAKY),
        ("move", Status.UNSEEN),
    ]
    detail = commands.show_concept(started, "rust", "bindings")
    assert [a.answer for a in detail.answers] == ["ok"]
    assert detail.lesson.teaching
    areas = commands.show_areas(started, "rust")
    ownership = next(a for a in areas.areas if a.area == "ownership")
    assert (ownership.unseen, ownership.shaky, ownership.fluent) == (2, 1, 0)


def test_commands_report_an_unknown_subject(workspace: Workspace) -> None:
    with pytest.raises(UnknownSubjectError, match="learning start"):
        commands.next_concept(workspace, "rust")


def test_a_record_naming_a_different_subject_is_refused(
    started: Workspace, github: InMemoryGitHub, map_text: str
) -> None:
    github.commit(
        PUBLISHER,
        {
            "standards/guide/concepts.toml": map_text.replace(
                'subject = "rust"', 'subject = "python"'
            )
        },
    )
    with pytest.raises(SubjectMismatchError, match="teaches python"):
        commands.next_concept(started, "rust")


def test_check_validates_a_local_map_and_its_teaching_guide(
    tmp_path: Path, map_text: str
) -> None:
    guide = tmp_path / "standards" / "guide"
    guide.mkdir(parents=True)
    (guide / "concepts.toml").write_text(map_text, encoding="utf-8")
    with pytest.raises(LearningError, match="teaching guide"):
        commands.check(guide / "concepts.toml", tmp_path)
    (guide / "teaching.md").write_text("How to teach.", encoding="utf-8")
    result = commands.check(guide / "concepts.toml", tmp_path)
    assert (result.subject, result.concepts, result.checks) == ("rust", 4, 9)
    (guide / "concepts.toml").write_text("subject = ", encoding="utf-8")
    with pytest.raises(MapError, match="not valid TOML"):
        commands.check(guide / "concepts.toml", tmp_path)
