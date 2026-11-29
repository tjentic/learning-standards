"""The record: one append-only log of events per subject."""

import re
import tomllib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from functools import singledispatch
from typing import Annotated, Literal

import tomlkit
from pydantic import BeforeValidator, ConfigDict, Field, TypeAdapter, ValidationError
from pydantic import dataclasses as pydantic_dataclasses
from tomlkit.items import AoT

from learning.errors import LearningError, validation_problems
from learning.locations import MapRef
from learning.verdict import Verdict

_STRICT = ConfigDict(extra="forbid")
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class RecordError(LearningError):
    """Raised when a record file or a proposed event breaks the record's rules."""

    def __init__(self, source: str, problems: tuple[str, ...]) -> None:
        self.source = source
        super().__init__(f"{source}: " + "; ".join(problems), problems)


class EventKind(StrEnum):
    ASKED = "asked"
    ANSWERED = "answered"
    SKIPPED = "skipped"
    IMPORTED = "imported"
    SELF_REPORT = "self-report"


class QuestionSource(StrEnum):
    BANK = "bank"
    CONTEXT = "context"


@pydantic_dataclasses.dataclass(frozen=True, slots=True, kw_only=True, config=_STRICT)
class Asked:
    kind: Literal[EventKind.ASKED] = EventKind.ASKED
    id: int
    concept: str
    at: datetime
    question: str
    source: QuestionSource
    map_commit: str


@pydantic_dataclasses.dataclass(frozen=True, slots=True, kw_only=True, config=_STRICT)
class Answered:
    kind: Literal[EventKind.ANSWERED] = EventKind.ANSWERED
    asked: int
    at: datetime
    answer: str
    met: tuple[str, ...]
    missed: tuple[str, ...]
    hinted: bool
    verdict: Verdict
    judged_by: str


@pydantic_dataclasses.dataclass(frozen=True, slots=True, kw_only=True, config=_STRICT)
class Skipped:
    """A declined question. It is not evidence."""

    kind: Literal[EventKind.SKIPPED] = EventKind.SKIPPED
    asked: int
    at: datetime


@pydantic_dataclasses.dataclass(frozen=True, slots=True, kw_only=True, config=_STRICT)
class Imported:
    """Evidence carried over from an earlier record, with the stability it earned."""

    kind: Literal[EventKind.IMPORTED] = EventKind.IMPORTED
    concept: str
    at: datetime
    verdict: Verdict
    stability: float = Field(gt=0)
    source: str
    note: str | None = None


@pydantic_dataclasses.dataclass(frozen=True, slots=True, kw_only=True, config=_STRICT)
class SelfReport:
    """Tommy says he is struggling with a concept."""

    kind: Literal[EventKind.SELF_REPORT] = EventKind.SELF_REPORT
    concept: str
    at: datetime
    verdict: Literal[Verdict.AGAIN] = Verdict.AGAIN


type Event = Annotated[
    Asked | Answered | Skipped | Imported | SelfReport, Field(discriminator="kind")
]
_EVENTS: TypeAdapter[tuple[Event, ...]] = TypeAdapter(tuple[Event, ...])


def _map_ref(value: object) -> object:
    return MapRef.parse(value) if isinstance(value, str) else value


@pydantic_dataclasses.dataclass(frozen=True, slots=True, config=_STRICT)
class Record:
    """A record that exists obeys every rule, so replaying it cannot fail."""

    subject: str
    map_ref: Annotated[MapRef, BeforeValidator(_map_ref)]
    events: tuple[Event, ...] = ()

    def __post_init__(self) -> None:
        problems = _problems(self)
        if problems:
            raise RecordError(self.subject, problems)

    @classmethod
    def parse(cls, text: str, source: str) -> "Record":
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            raise RecordError(source, (f"not valid TOML: {error}",)) from error
        data["map_ref"] = data.pop("map", None)
        data["events"] = data.pop("event", [])
        try:
            return cls(**data)
        except ValidationError as error:
            raise RecordError(source, validation_problems(error)) from error
        except RecordError as error:
            raise RecordError(source, error.problems) from error

    @classmethod
    def new_text(cls, subject: str, map_ref: MapRef) -> str:
        """The text of an empty record file."""
        header = tomlkit.document()
        header.add("subject", subject)
        header.add("map", str(map_ref))
        return tomlkit.dumps(header)

    def appended(self, event: Event) -> "Record":
        """This record with one more event, or `RecordError` if it is not allowed."""
        return Record(self.subject, self.map_ref, (*self.events, event))

    def asks(self) -> dict[int, Asked]:
        return {e.id: e for e in self.events if isinstance(e, Asked)}

    def open_question(self) -> Asked | None:
        closed = {e.asked for e in self.events if isinstance(e, Answered | Skipped)}
        open_asks = [ask for ask in self.asks().values() if ask.id not in closed]
        return open_asks[-1] if open_asks else None

    def next_ask_id(self) -> int:
        return len(self.asks()) + 1


def render_event(event: Event) -> str:
    """The text appended to a record file for one event."""
    fields: dict[str, object] = {"kind": str(event.kind)}
    for name, value in _EVENTS.dump_python((event,), mode="python")[0].items():
        if name != "kind" and value is not None:
            fields[name] = _toml_value(value)
    table = tomlkit.table()
    for name, value in fields.items():
        table.add(name, value)
    events = AoT([table])
    document = tomlkit.document()
    document.add("event", events)
    return tomlkit.dumps(document)


def _toml_value(value: object) -> object:
    match value:
        case StrEnum():
            return value.value
        case datetime():
            return value.astimezone(UTC).replace(microsecond=0)
        case tuple() | list():
            return [_toml_value(item) for item in value]
        case _:
            return value


@dataclass(slots=True)
class _Audit:
    """What the walk over a record has seen so far."""

    problems: list[str] = field(default_factory=list)
    asks: dict[int, Asked] = field(default_factory=dict)
    open_ask: int | None = None
    label: str = ""

    def report(self, problem: str) -> None:
        self.problems.append(f"{self.label}: {problem}")


def _problems(record: Record) -> tuple[str, ...]:
    audit = _Audit()
    if not _SLUG.fullmatch(record.subject):
        audit.report(f"subject {record.subject!r} is not a lowercase slug")
    previous: datetime | None = None
    for position, event in enumerate(record.events, start=1):
        audit.label = f"event {position}"
        if event.at.utcoffset() is None:
            audit.report("time has no zone")
        elif previous is not None and event.at < previous:
            audit.report("is earlier than the event before it")
        previous = event.at
        _audit_event(event, audit)
    return tuple(audit.problems)


@singledispatch
def _audit_event(event: Event, audit: _Audit) -> None:
    raise NotImplementedError(type(event))


@_audit_event.register
def _(event: Asked, audit: _Audit) -> None:
    if audit.open_ask is not None:
        audit.report(f"asks while question {audit.open_ask} is still open")
    if event.id != len(audit.asks) + 1:
        audit.report(f"question id {event.id} should be {len(audit.asks) + 1}")
    audit.asks[event.id] = event
    audit.open_ask = event.id


@_audit_event.register
def _(event: Answered, audit: _Audit) -> None:
    _close(event.asked, audit)
    overlap = set(event.met) & set(event.missed)
    if overlap:
        audit.report(f"checks {sorted(overlap)} are both met and missed")
    total = len(event.met) + len(event.missed)
    if total and len(set(event.met) | set(event.missed)) == total:
        expected = Verdict.judged(len(event.met), total, hinted=event.hinted)
        if event.verdict is not expected:
            audit.report(f"verdict is {event.verdict}, the checks give {expected}")
    else:
        audit.report("judged no checks, or repeated one")


@_audit_event.register
def _(event: Skipped, audit: _Audit) -> None:
    _close(event.asked, audit)


@_audit_event.register
def _(event: Imported, audit: _Audit) -> None:
    """Imported evidence has no rule that spans events."""


@_audit_event.register
def _(event: SelfReport, audit: _Audit) -> None:
    """A self-report has no rule that spans events."""


def _close(asked: int, audit: _Audit) -> None:
    if asked not in audit.asks:
        audit.report(f"answers unknown question {asked}")
    elif audit.open_ask != asked:
        audit.report(f"answers question {asked}, which is not the open one")
    else:
        audit.open_ask = None
