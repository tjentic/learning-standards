"""An in-memory GitHub for tests and dry runs."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field

from learning.github import ConflictError, GitHubError, RemoteFile
from learning.locations import Repository


@dataclass(slots=True)
class _Repository:
    commits: list[dict[str, str]] = field(default_factory=lambda: [{}])


def _sha(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8"), usedforsecurity=False).hexdigest()


def _commit_sha(files: dict[str, str]) -> str:
    return _sha(
        "\n".join(f"{path}\0{_sha(text)}" for path, text in sorted(files.items()))
    )


class InMemoryGitHub:
    """Repositories as lists of commits, each a snapshot of its files."""

    def __init__(self, login: str = "tester") -> None:
        self._login = login
        self._repositories: dict[Repository, _Repository] = {}
        self.writes: list[tuple[Repository, str, str]] = []
        self.before_write: Callable[[], None] | None = None

    def login(self) -> str:
        return self._login

    def commit(self, repository: Repository, files: dict[str, str]) -> str:
        """Add a commit changing `files`, as a push from outside the tool would."""
        stored = self._repositories.setdefault(repository, _Repository())
        snapshot = {**stored.commits[-1], **files}
        stored.commits.append(snapshot)
        return _commit_sha(snapshot)

    def head(self, repository: Repository) -> str:
        return _commit_sha(self._existing(repository).commits[-1])

    def read(
        self, repository: Repository, path: str, ref: str | None = None
    ) -> RemoteFile | None:
        stored = self._existing(repository)
        snapshot = stored.commits[-1] if ref is None else self._at(stored, ref)
        text = snapshot.get(path)
        return None if text is None else RemoteFile(text=text, blob=_sha(text))

    def names(self, repository: Repository) -> tuple[str, ...]:
        return tuple(
            sorted(
                name
                for name in self._existing(repository).commits[-1]
                if "/" not in name
            )
        )

    def write(
        self,
        repository: Repository,
        path: str,
        text: str,
        message: str,
        previous: str | None,
    ) -> None:
        if self.before_write is not None:
            hook, self.before_write = self.before_write, None
            hook()
        current = self._existing(repository).commits[-1].get(path)
        if (None if current is None else _sha(current)) != previous:
            raise ConflictError(
                f"{repository}:{path} changed while it was being written"
            )
        self.commit(repository, {path: text})
        self.writes.append((repository, path, message))

    def _existing(self, repository: Repository) -> _Repository:
        stored = self._repositories.get(repository)
        if stored is None:
            raise GitHubError(f"{repository} does not exist")
        return stored

    @staticmethod
    def _at(stored: _Repository, ref: str) -> dict[str, str]:
        for snapshot in stored.commits:
            if _commit_sha(snapshot) == ref:
                return snapshot
        raise GitHubError(f"No commit {ref}")
