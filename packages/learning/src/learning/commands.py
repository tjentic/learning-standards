"""The learning commands. Each takes a workspace and returns a result."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from learning.concepts import Concept, ConceptMap
from learning.errors import LearningError
from learning.events import (
    Answered,
    Asked,
    QuestionSource,
    Record,
    SelfReport,
    Skipped,
)
from learning.library import Library, LoadedMap
from learning.locations import MapRef
from learning.progress import (
    NextKind,
    Progress,
    due_reviews,
    next_step,
    replay,
)
from learning.results import (
    AreaRow,
    AreasResult,
    AskResult,
    CheckResult,
    ConceptDetail,
    ConceptRow,
    DueItem,
    DueResult,
    Lesson,
    NextResult,
    OpenQuestion,
    RecordResult,
    ShowResult,
    StartResult,
    StrugglingResult,
)
from learning.store import Appended, RecordStore
from learning.verdict import Status, Verdict

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
DEFAULT_REVIEW_LIMIT = 10


class SubjectMismatchError(LearningError):
    """Raised when a map and the record that names it disagree about the subject."""


class QuestionOpenError(LearningError):
    """Raised when a question is asked while another waits for its answer."""


class NothingToAskError(LearningError):
    """Raised when no concept is due, unseen or unlocked."""


class QuestionClosedError(LearningError):
    """Raised when an answer names a question that is not open."""


class ChecksError(LearningError):
    """Raised when the judged checks are not exactly the concept's checks."""


@dataclass(frozen=True, slots=True)
class Workspace:
    store: RecordStore
    library: Library
    now: datetime


@dataclass(frozen=True, slots=True)
class _Subject:
    record: Record
    loaded: LoadedMap
    progress: Mapping[str, Progress]

    def lesson(self, concept_id: str, loaded: LoadedMap | None = None) -> Lesson:
        source = loaded if loaded is not None else self.loaded
        return Lesson(
            subject=self.record.subject,
            concept=source.concept_map.concept(concept_id),
            progress=self.progress.get(concept_id, Progress(concept_id)),
            teaching=source.teaching,
            references=source.concept_map.references,
            map_commit=source.commit,
        )


def _subject(workspace: Workspace, name: str) -> _Subject:
    record = workspace.store.load(name).record
    loaded = workspace.library.load(record.map_ref)
    if loaded.concept_map.subject != record.subject:
        raise SubjectMismatchError(
            f"{record.subject} records {record.map_ref}, "
            f"which teaches {loaded.concept_map.subject}"
        )
    return _Subject(record, loaded, replay(record))


def start(workspace: Workspace, subject: str, map_ref: MapRef) -> StartResult:
    loaded = workspace.library.load(map_ref)
    if loaded.concept_map.subject != subject:
        raise SubjectMismatchError(
            f"{map_ref} teaches {loaded.concept_map.subject}, not {subject}"
        )
    workspace.store.create(subject, map_ref)
    return StartResult(
        subject, subject + ".toml", map_ref, len(loaded.concept_map.concepts)
    )


def next_concept(workspace: Workspace, subject: str) -> NextResult:
    state = _subject(workspace, subject)
    step = next_step(
        state.loaded.concept_map, state.record, state.progress, workspace.now
    )
    if step.concept is None:
        return NextResult(subject, step.kind, None, None)
    question = state.record.open_question()
    if step.kind is NextKind.OPEN and question is not None:
        # The checks must be the ones the question will be judged against.
        pinned = workspace.library.load(state.record.map_ref, question.map_commit)
        return NextResult(
            subject, step.kind, state.lesson(step.concept, pinned), question
        )
    return NextResult(subject, step.kind, state.lesson(step.concept), None)


def ask(
    workspace: Workspace,
    subject: str,
    concept: str | None = None,
    question: str | None = None,
) -> AskResult:
    if question is not None and concept is None:
        raise NothingToAskError("A question from real work needs --concept")
    loaded = workspace.library.load(workspace.store.load(subject).record.map_ref)

    def build(record: Record) -> Asked:
        open_question = record.open_question()
        if open_question is not None:
            raise QuestionOpenError(
                f"Question {open_question.id} about {open_question.concept} "
                "is still open. "
                f"Record its answer or skip it first."
            )
        chosen = (
            concept
            if concept is not None
            else _default_concept(loaded.concept_map, record, workspace.now)
        )
        known = loaded.concept_map.concept(chosen)
        text, source = (
            (question, QuestionSource.CONTEXT)
            if question is not None
            else (_bank_question(known, record), QuestionSource.BANK)
        )
        return Asked(
            id=record.next_ask_id(),
            concept=known.id,
            at=_second(workspace.now),
            question=text,
            source=source,
            map_commit=loaded.commit,
        )

    appended = workspace.store.append(subject, build)
    asked = appended.event
    state = _Subject(appended.record, loaded, replay(appended.record))
    return AskResult(asked, state.lesson(asked.concept))


def _default_concept(concept_map: ConceptMap, record: Record, now: datetime) -> str:
    step = next_step(concept_map, record, replay(record), now)
    if step.concept is None:
        raise NothingToAskError(
            "No concept is due, and none is unseen with its prerequisites answered well"
        )
    return step.concept


def _bank_question(concept: Concept, record: Record) -> str:
    """The question asked least recently, the first in the bank on a tie."""
    last: dict[str, datetime] = {}
    for event in record.events:
        if isinstance(event, Asked) and event.concept == concept.id:
            last[event.question] = event.at
    return min(
        concept.questions,
        key=lambda text: (last.get(text, EPOCH), concept.questions.index(text)),
    )


def answer(
    workspace: Workspace,
    subject: str,
    ask_id: int,
    *,
    text: str,
    met: Collection[str],
    missed: Collection[str],
    hinted: bool,
    judged_by: str,
) -> RecordResult:
    def build(record: Record) -> Answered:
        question = _open_question(record, ask_id)
        loaded = workspace.library.load(record.map_ref, question.map_commit)
        concept = loaded.concept_map.concept(question.concept)
        if problems := concept.judgement_problems(met, missed):
            raise ChecksError(
                f"{concept.id}: met and missed must partition "
                f"{[check.id for check in concept.checks]}: " + "; ".join(problems)
            )
        return Answered(
            asked=ask_id,
            at=_second(workspace.now),
            answer=text,
            met=tuple(met),
            missed=tuple(missed),
            hinted=hinted,
            verdict=Verdict.judged(len(met), len(concept.checks), hinted=hinted),
            judged_by=judged_by,
        )

    return _closed(workspace.store.append(subject, build), ask_id)


def skip(workspace: Workspace, subject: str, ask_id: int) -> RecordResult:
    def build(record: Record) -> Skipped:
        _open_question(record, ask_id)
        return Skipped(asked=ask_id, at=_second(workspace.now))

    return _closed(workspace.store.append(subject, build), ask_id)


def _closed(
    appended: Appended[Answered] | Appended[Skipped], ask_id: int
) -> RecordResult:
    concept = appended.record.asks()[ask_id].concept
    progress = replay(appended.record).get(concept, Progress(concept))
    return RecordResult(appended.event, concept, progress)


def _open_question(record: Record, ask_id: int) -> Asked:
    question = record.open_question()
    if question is None or question.id != ask_id:
        raise QuestionClosedError(
            f"Question {ask_id} is not open. "
            + (
                f"Question {question.id} is."
                if question is not None
                else "No question is open."
            )
        )
    return question


def struggling(workspace: Workspace, subject: str, concept: str) -> StrugglingResult:
    loaded = workspace.library.load(workspace.store.load(subject).record.map_ref)
    known = loaded.concept_map.concept(concept)

    def build(record: Record) -> SelfReport:
        return SelfReport(concept=known.id, at=_second(workspace.now))

    appended = workspace.store.append(subject, build)
    return StrugglingResult(replay(appended.record)[known.id])


def due(
    workspace: Workspace, subject: str | None = None, limit: int = DEFAULT_REVIEW_LIMIT
) -> DueResult:
    """Open questions first, then the reviews left in today's budget."""
    names = (subject,) if subject is not None else workspace.store.subjects()
    open_questions: list[OpenQuestion] = []
    reviews: list[DueItem] = []
    answered_today = 0
    for name in names:
        state = _subject(workspace, name)
        question = state.record.open_question()
        if question is not None:
            open_questions.append(OpenQuestion(name, question))
        answered_today += sum(
            1
            for event in state.record.events
            if isinstance(event, Answered) and event.at.date() == workspace.now.date()
        )
        for item in due_reviews(
            state.loaded.concept_map, state.progress, workspace.now
        ):
            known = state.loaded.concept_map.concept(item.concept)
            assert item.due is not None
            reviews.append(DueItem(name, item.concept, known.title, item.due, item))
    reviews.sort(key=lambda item: (item.due, item.subject, item.concept))
    left = max(limit - answered_today, 0)
    return DueResult(
        tuple(open_questions), tuple(reviews[:left]), limit, answered_today
    )


def show_concepts(workspace: Workspace, subject: str) -> ShowResult:
    state = _subject(workspace, subject)
    rows = tuple(
        ConceptRow(
            concept.id,
            concept.title,
            concept.area,
            state.progress.get(concept.id, Progress(concept.id)),
        )
        for concept in state.loaded.concept_map.concepts
    )
    return ShowResult(subject, state.record.open_question(), rows)


def show_concept(workspace: Workspace, subject: str, concept: str) -> ConceptDetail:
    state = _subject(workspace, subject)
    asks = state.record.asks()
    answers = tuple(
        event
        for event in state.record.events
        if isinstance(event, Answered) and asks[event.asked].concept == concept
    )
    return ConceptDetail(state.lesson(concept), state.record.open_question(), answers)


def show_areas(workspace: Workspace, subject: str) -> AreasResult:
    state = _subject(workspace, subject)
    concept_map = state.loaded.concept_map
    rows = []
    for area, title in concept_map.areas.items():
        statuses = [
            state.progress.get(concept.id, Progress(concept.id)).status
            for concept in concept_map.concepts
            if concept.area == area
        ]
        rows.append(
            AreaRow(
                area,
                title,
                unseen=statuses.count(Status.UNSEEN),
                shaky=statuses.count(Status.SHAKY),
                fluent=statuses.count(Status.FLUENT),
            )
        )
    return AreasResult(subject, state.record.open_question(), tuple(rows))


def check(map_path: Path, root: Path) -> CheckResult:
    """Check a local map and the teaching guide it names, as publisher CI does."""
    text = map_path.read_text(encoding="utf-8")
    concept_map = ConceptMap.parse(text, str(map_path))
    if not (root / concept_map.teaching).is_file():
        raise LearningError(
            f"{map_path}: the teaching guide {concept_map.teaching} "
            f"does not exist under {root}"
        )
    return CheckResult(
        str(map_path),
        concept_map.subject,
        len(concept_map.concepts),
        sum(len(concept.checks) for concept in concept_map.concepts),
    )


def _second(moment: datetime) -> datetime:
    return moment.astimezone(UTC).replace(microsecond=0)
