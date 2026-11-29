import re
from dataclasses import dataclass

from learning.errors import LearningError

DEFAULT_MAP_PATH = "standards/guide/concepts.toml"
_REPOSITORY = re.compile(
    r"(?P<owner>[A-Za-z0-9][A-Za-z0-9-]*)/(?P<name>[A-Za-z0-9._-]+)"
)


class LocationError(LearningError):
    """Raised when text does not name a GitHub repository or concept map."""


@dataclass(frozen=True, slots=True)
class Repository:
    owner: str
    name: str

    @classmethod
    def parse(cls, text: str) -> "Repository":
        match = _REPOSITORY.fullmatch(text)
        if match is None:
            raise LocationError(f"Expected a repository as OWNER/REPO, got {text!r}")
        return cls(match["owner"], match["name"])

    def __str__(self) -> str:
        return f"{self.owner}/{self.name}"


@dataclass(frozen=True, slots=True)
class MapRef:
    """Where a language publisher keeps its concept map."""

    repository: Repository
    path: str = DEFAULT_MAP_PATH

    @classmethod
    def parse(cls, text: str) -> "MapRef":
        repository, separator, path = text.partition(":")
        if separator and not path:
            raise LocationError(f"Expected a path after ':' in {text!r}")
        return cls(Repository.parse(repository), path or DEFAULT_MAP_PATH)

    def __str__(self) -> str:
        return f"{self.repository}:{self.path}"
