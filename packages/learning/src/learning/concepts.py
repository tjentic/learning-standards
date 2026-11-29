"""Concept maps: what one language teaches, in teaching order."""

import graphlib
import re
import tomllib
from collections import Counter
from collections.abc import Collection, Iterable, Mapping

from pydantic import ConfigDict, ValidationError
from pydantic import dataclasses as pydantic_dataclasses

from learning.errors import LearningError, validation_problems

MIN_CHECKS = 2
MAX_CHECKS = 4
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_STRICT = ConfigDict(extra="forbid")


class MapError(LearningError):
    """Raised when a concept map is malformed or inconsistent."""

    def __init__(self, source: str, problems: tuple[str, ...]) -> None:
        self.source = source
        super().__init__(f"{source}: " + "; ".join(problems), problems)


class UnknownConceptError(LearningError):
    """Raised when a command names a concept the map does not contain."""


@pydantic_dataclasses.dataclass(frozen=True, slots=True, config=_STRICT)
class Check:
    """One rubric point the agent judges as met or missed."""

    id: str
    text: str


@pydantic_dataclasses.dataclass(frozen=True, slots=True, config=_STRICT)
class Concept:
    id: str
    title: str
    area: str
    checks: tuple[Check, ...]
    questions: tuple[str, ...]
    requires: tuple[str, ...] = ()
    approach: str | None = None

    def judgement_problems(
        self, met: Collection[str], missed: Collection[str]
    ) -> tuple[str, ...]:
        """Why `met` and `missed` do not exactly partition this concept's checks."""
        expected = {check.id for check in self.checks}
        judged = [*met, *missed]
        problems: list[str] = []
        if len(set(judged)) != len(judged):
            problems.append("a check is judged more than once")
        if unknown := sorted(set(judged) - expected):
            problems.append(f"unknown checks {unknown}")
        if absent := sorted(expected - set(judged)):
            problems.append(f"unjudged checks {absent}")
        return tuple(problems)


@pydantic_dataclasses.dataclass(frozen=True, slots=True, config=_STRICT)
class ConceptMap:
    """A map that exists is consistent, so no caller re-checks it."""

    subject: str
    teaching: str
    areas: Mapping[str, str]
    concepts: tuple[Concept, ...]
    references: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        problems = _problems(self)
        if problems:
            raise MapError(self.subject, problems)

    def concept(self, concept_id: str) -> Concept:
        for concept in self.concepts:
            if concept.id == concept_id:
                return concept
        raise UnknownConceptError(f"{self.subject} has no concept {concept_id!r}")

    @classmethod
    def parse(cls, text: str, source: str) -> "ConceptMap":
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            raise MapError(source, (f"not valid TOML: {error}",)) from error
        data["concepts"] = data.pop("concept", [])
        try:
            return cls(**data)
        except ValidationError as error:
            raise MapError(source, validation_problems(error)) from error
        except MapError as error:
            raise MapError(source, error.problems) from error


def _problems(concept_map: ConceptMap) -> tuple[str, ...]:
    problems: list[str] = []
    if not _SLUG.fullmatch(concept_map.subject):
        problems.append(f"subject {concept_map.subject!r} is not a lowercase slug")
    ids = [concept.id for concept in concept_map.concepts]
    if not ids:
        problems.append("the map has no concepts")
    for concept_id in _duplicates(ids):
        problems.append(f"concept id {concept_id!r} is used more than once")
    for concept in concept_map.concepts:
        problems.extend(_concept_problems(concept, concept_map))
    problems.extend(_prerequisite_problems(concept_map, set(ids)))
    return tuple(problems)


def _concept_problems(concept: Concept, concept_map: ConceptMap) -> list[str]:
    problems: list[str] = []
    if not _SLUG.fullmatch(concept.id):
        problems.append(f"concept id {concept.id!r} is not a lowercase slug")
    if concept.area not in concept_map.areas:
        problems.append(f"{concept.id}: unknown area {concept.area!r}")
    if not MIN_CHECKS <= len(concept.checks) <= MAX_CHECKS:
        problems.append(
            f"{concept.id}: has {len(concept.checks)} checks, "
            f"expected {MIN_CHECKS} to {MAX_CHECKS}"
        )
    check_ids = [check.id for check in concept.checks]
    for check_id in _duplicates(check_ids):
        problems.append(f"{concept.id}: check id {check_id!r} is used more than once")
    if not concept.questions:
        problems.append(f"{concept.id}: has no question")
    return problems


def _prerequisite_problems(concept_map: ConceptMap, ids: set[str]) -> list[str]:
    problems: list[str] = []
    for concept in concept_map.concepts:
        problems.extend(
            f"{concept.id}: requires unknown concept {required!r}"
            for required in concept.requires
            if required not in ids
        )
    if problems:
        return problems
    graph = {concept.id: set(concept.requires) for concept in concept_map.concepts}
    try:
        graphlib.TopologicalSorter(graph).prepare()
    except graphlib.CycleError as error:
        return ["prerequisites form a cycle: " + " -> ".join(error.args[1])]
    seen: set[str] = set()
    for concept in concept_map.concepts:
        problems.extend(
            f"{concept.id}: listed before its prerequisite {required!r}"
            for required in concept.requires
            if required not in seen
        )
        seen.add(concept.id)
    return problems


def _duplicates(items: Iterable[str]) -> list[str]:
    return sorted(item for item, count in Counter(items).items() if count > 1)
