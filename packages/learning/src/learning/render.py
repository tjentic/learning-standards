"""Results as JSON for the skills, or as text for a person."""

from datetime import datetime
from functools import singledispatch

from pydantic import TypeAdapter

from learning.events import Answered, Asked
from learning.progress import Progress
from learning.results import (
    AreasResult,
    AskResult,
    CheckResult,
    ConceptDetail,
    DueResult,
    Lesson,
    NextResult,
    RecordResult,
    ShowResult,
    StartResult,
    StrugglingResult,
    VerifyResult,
)

type Result = (
    StartResult
    | NextResult
    | AskResult
    | RecordResult
    | StrugglingResult
    | DueResult
    | ShowResult
    | ConceptDetail
    | AreasResult
    | CheckResult
    | VerifyResult
)


_JSON: TypeAdapter[Result] = TypeAdapter(Result)


def as_json(result: Result) -> str:
    return _JSON.dump_json(result, indent=2).decode("utf-8")


@singledispatch
def as_text(result: Result) -> str:
    raise NotImplementedError(type(result))


@as_text.register
def _(result: StartResult) -> str:
    return (
        f"Started {result.subject} in {result.path}: {result.concepts} concepts "
        f"from {result.map_ref}"
    )


@as_text.register
def _(result: NextResult) -> str:
    if result.lesson is None:
        return f"{result.subject}: nothing to learn next."
    parts = [f"{result.kind.heading}:", _lesson(result.lesson)]
    if result.question is not None:
        parts.append(_question(result.question))
    return "\n".join(parts)


@as_text.register
def _(result: AskResult) -> str:
    return "\n".join([_question(result.question), _lesson(result.lesson)])


@as_text.register
def _(result: RecordResult) -> str:
    return (
        f"Recorded {result.event.kind} for {result.concept}. "
        f"{_progress(result.progress)}"
    )


@as_text.register
def _(result: StrugglingResult) -> str:
    return f"Recorded that you are struggling. {_progress(result.progress)}"


@as_text.register
def _(result: DueResult) -> str:
    lines = [
        f"Question {item.question.id} is open ({item.subject}: {item.question.concept})"
        for item in result.open_questions
    ]
    lines += [
        f"{item.subject}: {item.concept} was due {_day(item.due)}"
        for item in result.reviews
    ]
    if not lines:
        lines.append("Nothing is due")
    lines.append(f"Budget: {result.answered_today} answered today of {result.limit}")
    return "\n".join(lines)


@as_text.register
def _(result: ShowResult) -> str:
    lines = [_open(result.question)] if result.question else []
    lines += [
        f"{row.concept:<24} {row.progress.status:<7} {row.area:<10} {row.title}"
        for row in result.rows
    ]
    return "\n".join(lines)


@as_text.register
def _(result: ConceptDetail) -> str:
    lines = [_lesson(result.lesson)]
    lines += [_answer(answer) for answer in result.answers]
    return "\n".join(lines)


@as_text.register
def _(result: AreasResult) -> str:
    lines = ["| Area | Unseen | Shaky | Fluent |", "| --- | --- | --- | --- |"]
    lines += [
        f"| {row.title} | {row.unseen} | {row.shaky} | {row.fluent} |"
        for row in result.areas
    ]
    return "\n".join(lines)


@as_text.register
def _(result: CheckResult) -> str:
    return (
        f"{result.source}: {result.concepts} concepts and "
        f"{result.checks} checks are valid"
    )


@as_text.register
def _(result: VerifyResult) -> str:
    subjects = ", ".join(result.subjects) or "no records"
    return f"Verified {result.events} events in {subjects}"


def _lesson(lesson: Lesson) -> str:
    lines = [
        f"{lesson.concept.id}: {lesson.concept.title} ({_progress(lesson.progress)})",
        *(f"  check {check.id}: {check.text}" for check in lesson.concept.checks),
    ]
    if lesson.concept.approach:
        lines.append(f"  approach: {lesson.concept.approach}")
    lines += ["", lesson.teaching.strip()]
    return "\n".join(lines)


def _question(question: Asked) -> str:
    return f"Question {question.id} ({question.concept}): {question.question}"


def _open(question: Asked) -> str:
    return f"Question {question.id} is open: {question.question}"


def _answer(answer: Answered) -> str:
    return f"  {_day(answer.at)} {answer.verdict}: {answer.answer}"


def _progress(progress: Progress) -> str:
    when = f", due {_day(progress.due)}" if progress.due else ""
    return f"{progress.status}{when}"


def _day(moment: datetime) -> str:
    return moment.date().isoformat()
