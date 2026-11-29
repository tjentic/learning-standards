"""Concept maps and teaching guides, read from the language publishers."""

from dataclasses import dataclass

from learning.concepts import ConceptMap
from learning.errors import LearningError
from learning.github import GitHub
from learning.locations import MapRef


class MapUnavailableError(LearningError):
    """Raised when a publisher's map or teaching guide cannot be read."""


@dataclass(frozen=True, slots=True)
class LoadedMap:
    concept_map: ConceptMap
    teaching: str
    commit: str


class Library:
    def __init__(self, github: GitHub) -> None:
        self._github = github

    def load(self, ref: MapRef, commit: str | None = None) -> LoadedMap:
        """The map and its teaching guide at a commit, or at the default head."""
        repository = ref.repository
        at = commit if commit is not None else self._github.head(repository)
        source = f"{ref}@{at[:7]}"
        file = self._github.read(repository, ref.path, at)
        if file is None:
            raise MapUnavailableError(f"{source} does not exist")
        concept_map = ConceptMap.parse(file.text, source)
        guide = self._github.read(repository, concept_map.teaching, at)
        if guide is None:
            raise MapUnavailableError(
                f"{source} names the teaching guide {concept_map.teaching}, "
                "which does not exist"
            )
        return LoadedMap(concept_map, guide.text, at)
