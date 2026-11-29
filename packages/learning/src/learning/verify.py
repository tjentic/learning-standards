"""Checks a record repository's files, as its CI runs them."""

import itertools
import subprocess
from pathlib import Path
from typing import Protocol

from learning.concepts import ConceptMap, MapError, UnknownConceptError
from learning.errors import LearningError
from learning.events import Answered, Asked, Record, RecordError
from learning.github import GitHubError
from learning.library import Library, MapUnavailableError
from learning.results import VerifyResult


class VerifyError(LearningError):
    """Raised when a record repository breaks a rule."""

    def __init__(self, problems: tuple[str, ...]) -> None:
        noun = "problem" if len(problems) == 1 else "problems"
        super().__init__(f"{len(problems)} {noun}: " + "; ".join(problems), problems)


class History(Protocol):
    def versions(self, path: str) -> tuple[str, ...]:
        """The contents of a file at each commit that changed it, oldest first."""
        ...


class GitHistory:
    """A file's history in a local Git checkout."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def versions(self, path: str) -> tuple[str, ...]:
        commits = self._git("log", "--reverse", "--format=%H", "--", path).split()
        return tuple(self._git("show", f"{commit}:{path}") for commit in commits)

    def _git(self, *arguments: str) -> str:
        try:
            completed = subprocess.run(
                ["git", "-C", str(self._directory), *arguments],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
        except (OSError, subprocess.CalledProcessError) as error:
            raise LearningError(
                f"git {arguments[0]} failed in {self._directory}"
            ) from error
        return completed.stdout


def verify(directory: Path, library: Library, history: History) -> VerifyResult:
    """Every record is valid, only ever appended to, and consistent with its maps."""
    problems: list[str] = []
    subjects: list[str] = []
    events = 0
    for file in sorted(directory.glob("*.toml")):
        try:
            record = Record.parse(file.read_text(encoding="utf-8"), file.name)
        except RecordError as error:
            problems.extend(f"{file.name}: {problem}" for problem in error.problems)
            continue
        subjects.append(file.stem)
        events += len(record.events)
        if record.subject != file.stem:
            problems.append(f"{file.name}: records the subject {record.subject!r}")
        problems.extend(_append_only(file.name, history))
        problems.extend(_against_maps(file.name, record, library))
    if problems:
        raise VerifyError(tuple(problems))
    return VerifyResult(tuple(subjects), events)


def _append_only(name: str, history: History) -> list[str]:
    versions = history.versions(name)
    return [
        f"{name}: version {position} rewrites the earlier text instead of appending"
        for position, (earlier, later) in enumerate(itertools.pairwise(versions), 2)
        if not later.startswith(earlier)
    ]


def _against_maps(name: str, record: Record, library: Library) -> list[str]:
    problems: list[str] = []
    maps: dict[str, ConceptMap | None] = {}
    asks = record.asks()

    def concept_map(commit: str) -> ConceptMap | None:
        if commit not in maps:
            try:
                maps[commit] = library.load(record.map_ref, commit).concept_map
            except (GitHubError, MapError, MapUnavailableError) as error:
                problems.append(f"{name}: map at {commit}: {error}")
                maps[commit] = None
        return maps[commit]

    for event in record.events:
        match event:
            case Asked():
                known = concept_map(event.map_commit)
                if known is not None:
                    problems.extend(_unknown_concept(name, event, known))
            case Answered():
                ask = asks[event.asked]
                known = concept_map(ask.map_commit)
                if known is not None:
                    problems.extend(_unjudged_checks(name, ask, event, known))
            case _:
                continue
    return problems


def _unknown_concept(name: str, ask: Asked, known: ConceptMap) -> list[str]:
    try:
        known.concept(ask.concept)
    except UnknownConceptError:
        return [
            f"{name}: question {ask.id} names {ask.concept!r}, which is not in the map"
        ]
    return []


def _unjudged_checks(
    name: str, ask: Asked, answer: Answered, known: ConceptMap
) -> list[str]:
    try:
        concept = known.concept(ask.concept)
    except UnknownConceptError:
        return []
    return [
        f"{name}: answer to question {ask.id}: {problem}"
        for problem in concept.judgement_problems(answer.met, answer.missed)
    ]
