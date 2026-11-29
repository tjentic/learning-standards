"""The record repository: one append-only TOML file per subject."""

from collections.abc import Callable
from dataclasses import dataclass

from learning.errors import LearningError
from learning.events import Event, Record, render_event
from learning.github import ConflictError, GitHub
from learning.locations import MapRef, Repository

MAX_ATTEMPTS = 5
SUFFIX = ".toml"


class UnknownSubjectError(LearningError):
    """Raised when the record repository has no file for a subject."""


class SubjectExistsError(LearningError):
    """Raised when `start` would overwrite an existing record."""


@dataclass(frozen=True, slots=True)
class StoredRecord:
    record: Record
    text: str
    blob: str


@dataclass(frozen=True, slots=True)
class Appended[E: Event]:
    record: Record
    event: E


class RecordStore:
    def __init__(self, github: GitHub, repository: Repository) -> None:
        self._github = github
        self.repository = repository

    def subjects(self) -> tuple[str, ...]:
        names = self._github.names(self.repository)
        return tuple(
            name.removesuffix(SUFFIX) for name in names if name.endswith(SUFFIX)
        )

    def load(self, subject: str) -> StoredRecord:
        path = subject + SUFFIX
        file = self._github.read(self.repository, path)
        if file is None:
            raise UnknownSubjectError(
                f"{self.repository} has no {path}. "
                f"Run `learning start {subject} OWNER/REPO` first."
            )
        return StoredRecord(Record.parse(file.text, path), file.text, file.blob)

    def create(self, subject: str, map_ref: MapRef) -> None:
        path = subject + SUFFIX
        if self._github.read(self.repository, path) is not None:
            raise SubjectExistsError(f"{self.repository} already has {path}")
        text = Record.new_text(subject, map_ref)
        Record.parse(text, path)
        self._github.write(self.repository, path, text, f"Start {subject}", None)

    def append[E: Event](
        self, subject: str, build: Callable[[Record], E]
    ) -> Appended[E]:
        """Append the event `build` derives from the latest record, as one commit.

        If another session wrote first, read again and rebuild from the newer record.
        """
        path = subject + SUFFIX
        for _attempt in range(MAX_ATTEMPTS):
            stored = self.load(subject)
            event = build(stored.record)
            updated = stored.record.appended(event)
            text = f"{stored.text}\n{render_event(event)}"
            try:
                self._github.write(
                    self.repository, path, text, f"{subject}: {event.kind}", stored.blob
                )
            except ConflictError:
                continue
            return Appended(updated, event)
        raise ConflictError(f"{self.repository}:{path} kept changing; try again")
