"""What each command reports. The skills read these as JSON."""

from dataclasses import dataclass
from datetime import datetime

from learning.concepts import Concept
from learning.events import Answered, Asked, Skipped
from learning.locations import MapRef
from learning.progress import NextKind, Progress


@dataclass(frozen=True, slots=True)
class Lesson:
    """A concept with everything needed to teach or judge it."""

    subject: str
    concept: Concept
    progress: Progress
    teaching: str
    references: tuple[str, ...]
    map_commit: str


@dataclass(frozen=True, slots=True)
class StartResult:
    subject: str
    path: str
    map_ref: MapRef
    concepts: int


@dataclass(frozen=True, slots=True)
class NextResult:
    subject: str
    kind: NextKind
    lesson: Lesson | None
    question: Asked | None


@dataclass(frozen=True, slots=True)
class AskResult:
    question: Asked
    lesson: Lesson


@dataclass(frozen=True, slots=True)
class RecordResult:
    event: Answered | Skipped
    concept: str
    progress: Progress


@dataclass(frozen=True, slots=True)
class StrugglingResult:
    progress: Progress


@dataclass(frozen=True, slots=True)
class DueItem:
    subject: str
    concept: str
    title: str
    due: datetime
    progress: Progress


@dataclass(frozen=True, slots=True)
class OpenQuestion:
    subject: str
    question: Asked


@dataclass(frozen=True, slots=True)
class DueResult:
    open_questions: tuple[OpenQuestion, ...]
    reviews: tuple[DueItem, ...]
    limit: int
    answered_today: int


@dataclass(frozen=True, slots=True)
class ConceptRow:
    concept: str
    title: str
    area: str
    progress: Progress


@dataclass(frozen=True, slots=True)
class ShowResult:
    subject: str
    question: Asked | None
    rows: tuple[ConceptRow, ...]


@dataclass(frozen=True, slots=True)
class ConceptDetail:
    lesson: Lesson
    question: Asked | None
    answers: tuple[Answered, ...]


@dataclass(frozen=True, slots=True)
class AreaRow:
    area: str
    title: str
    unseen: int
    shaky: int
    fluent: int


@dataclass(frozen=True, slots=True)
class AreasResult:
    subject: str
    question: Asked | None
    areas: tuple[AreaRow, ...]


@dataclass(frozen=True, slots=True)
class CheckResult:
    source: str
    subject: str
    concepts: int
    checks: int


@dataclass(frozen=True, slots=True)
class VerifyResult:
    subjects: tuple[str, ...]
    events: int
