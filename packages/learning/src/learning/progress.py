"""Status and schedule, derived by replaying a record through FSRS."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from functools import singledispatch
from typing import Self

from fsrs import Card, Scheduler, State

from learning.concepts import ConceptMap
from learning.events import (
    Answered,
    Asked,
    Event,
    Imported,
    Record,
    SelfReport,
    Skipped,
)
from learning.verdict import Status, Verdict

FLUENT_STABILITY_DAYS = 21.0
IMPORTED_DIFFICULTY = 5.0
# Whole-day intervals and no fuzzing: replaying the same record gives the same schedule.
SCHEDULER = Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False)


@dataclass(frozen=True, slots=True)
class Progress:
    """What the record establishes about one concept."""

    concept: str
    status: Status = Status.UNSEEN
    latest: Verdict | None = None
    evidence: int = 0
    stability: float | None = None
    due: datetime | None = None
    last_evidence: datetime | None = None
    last_asked: datetime | None = None

    def is_due(self, now: datetime) -> bool:
        return self.due is not None and self.due <= now


@dataclass(slots=True)
class _Learning:
    card: Card | None = None
    latest: Verdict | None = None
    evidence: int = 0
    last_evidence: datetime | None = None
    last_asked: datetime | None = None

    def review(self, verdict: Verdict, at: datetime) -> None:
        card = self.card if self.card is not None else Card(card_id=0)
        self.card, _log = SCHEDULER.review_card(
            card, verdict.rating, review_datetime=_utc(at)
        )
        self._remember(verdict, at)

    def seed(self, event: Imported) -> None:
        at = _utc(event.at)
        self.card = Card(
            card_id=0,
            state=State.Review,
            step=None,
            stability=event.stability,
            difficulty=IMPORTED_DIFFICULTY,
            due=at + timedelta(days=round(event.stability)),
            last_review=at,
        )
        self._remember(event.verdict, event.at)

    def _remember(self, verdict: Verdict, at: datetime) -> None:
        self.latest = verdict
        self.evidence += 1
        self.last_evidence = at

    def progress(self, concept: str) -> Progress:
        card = self.card
        if card is None or self.latest is None:
            return Progress(concept, last_asked=self.last_asked)
        fluent = self.latest is Verdict.GOOD and (
            card.stability is not None and card.stability >= FLUENT_STABILITY_DAYS
        )
        return Progress(
            concept,
            status=Status.FLUENT if fluent else Status.SHAKY,
            latest=self.latest,
            evidence=self.evidence,
            stability=card.stability,
            due=card.due,
            last_evidence=self.last_evidence,
            last_asked=self.last_asked,
        )


@dataclass(slots=True)
class _Ledger:
    asks: dict[int, Asked] = field(default_factory=dict)
    learning: dict[str, _Learning] = field(default_factory=dict)

    def of(self, concept: str) -> _Learning:
        return self.learning.setdefault(concept, _Learning())


def replay(record: Record) -> Mapping[str, Progress]:
    """Progress for every concept the record mentions. Others are unseen."""
    ledger = _Ledger()
    for event in record.events:
        _apply(event, ledger)
    return {
        concept: state.progress(concept) for concept, state in ledger.learning.items()
    }


@singledispatch
def _apply(event: Event, ledger: _Ledger) -> None:
    raise NotImplementedError(type(event))


@_apply.register
def _(event: Asked, ledger: _Ledger) -> None:
    ledger.asks[event.id] = event
    ledger.of(event.concept).last_asked = event.at


@_apply.register
def _(event: Answered, ledger: _Ledger) -> None:
    ledger.of(ledger.asks[event.asked].concept).review(event.verdict, event.at)


@_apply.register
def _(event: Skipped, ledger: _Ledger) -> None:
    """A skipped question is not evidence."""


@_apply.register
def _(event: Imported, ledger: _Ledger) -> None:
    ledger.of(event.concept).seed(event)


@_apply.register
def _(event: SelfReport, ledger: _Ledger) -> None:
    ledger.of(event.concept).review(event.verdict, event.at)


class NextKind(StrEnum):
    """What comes next, with how a person is told."""

    heading: str

    OPEN = ("open", "An unanswered question is open")
    REVIEW = ("review", "A review is due")
    NEW = ("new", "The next new concept")
    NONE = ("none", "Nothing is left to learn")

    def __new__(cls, text: str, heading: str) -> Self:
        member = str.__new__(cls, text)
        member._value_ = text
        member.heading = heading
        return member


@dataclass(frozen=True, slots=True)
class Step:
    """What to do next, and with which concept."""

    kind: NextKind
    concept: str | None = None


def due_reviews(
    concept_map: ConceptMap, progress: Mapping[str, Progress], now: datetime
) -> list[Progress]:
    """Concepts whose review date has come, the most overdue first."""
    known = {concept.id for concept in concept_map.concepts}
    dated = [
        (p.due, p)
        for p in progress.values()
        if p.concept in known and p.due is not None and p.due <= now
    ]
    return [p for _due, p in sorted(dated, key=lambda pair: (pair[0], pair[1].concept))]


def next_step(
    concept_map: ConceptMap,
    record: Record,
    progress: Mapping[str, Progress],
    now: datetime,
) -> Step:
    """The open question, else the most overdue review, else the first new concept."""
    open_ask = record.open_question()
    if open_ask is not None:
        return Step(NextKind.OPEN, open_ask.concept)
    due = due_reviews(concept_map, progress, now)
    if due:
        return Step(NextKind.REVIEW, due[0].concept)
    for concept in concept_map.concepts:
        current = progress.get(concept.id, Progress(concept.id))
        if current.status is Status.UNSEEN and all(
            progress.get(required, Progress(required)).latest is Verdict.GOOD
            for required in concept.requires
        ):
            return Step(NextKind.NEW, concept.id)
    return Step(NextKind.NONE)


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC)
