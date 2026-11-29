"""GitHub access behind a port. The real adapter uses the signed-in `gh`."""

import base64
import json
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from learning.errors import LearningError
from learning.locations import Repository


class GitHubError(LearningError):
    """Raised when GitHub or `gh` fails."""


class ConflictError(GitHubError):
    """Raised when a write was made against a file changed since it was read."""


@dataclass(frozen=True, slots=True)
class RemoteFile:
    text: str
    blob: str


class GitHub(Protocol):
    def login(self) -> str:
        """The signed-in user's login."""
        ...

    def head(self, repository: Repository) -> str:
        """The commit at the head of the repository's default branch."""
        ...

    def read(
        self, repository: Repository, path: str, ref: str | None = None
    ) -> RemoteFile | None:
        """A file at a commit (the default head when `ref` is None), or None."""
        ...

    def names(self, repository: Repository) -> tuple[str, ...]:
        """The files at the root of the default branch."""
        ...

    def write(
        self,
        repository: Repository,
        path: str,
        text: str,
        message: str,
        previous: str | None,
    ) -> None:
        """Commit a file. `previous` is the blob read earlier, or None to create it.

        Raises `ConflictError` when the file has changed since.
        """
        ...


@dataclass(frozen=True, slots=True)
class GhResult:
    returncode: int
    stdout: str
    stderr: str


type GhRunner = Callable[[Sequence[str], str | None], GhResult]


def run_gh(arguments: Sequence[str], stdin: str | None) -> GhResult:
    """Run `gh`. Only an entry point should pass this to `GhCli`."""
    try:
        completed = subprocess.run(
            ["gh", *arguments],
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except FileNotFoundError as error:
        raise GitHubError(
            "Install the GitHub CLI (gh) and run `gh auth login`"
        ) from error
    return GhResult(completed.returncode, completed.stdout, completed.stderr)


class GhCli:
    """The GitHub port over the signed-in `gh`, so the tool never handles a token."""

    def __init__(self, runner: GhRunner = run_gh) -> None:
        self._run = runner

    def login(self) -> str:
        return self._call(["api", "user", "--jq", ".login"]).stdout.strip()

    def head(self, repository: Repository) -> str:
        endpoint = f"repos/{repository}/commits/HEAD"
        return self._call(
            ["api", endpoint, "-H", "Accept: application/vnd.github.sha"]
        ).stdout.strip()

    def read(
        self, repository: Repository, path: str, ref: str | None = None
    ) -> RemoteFile | None:
        endpoint = f"repos/{repository}/contents/{path}"
        if ref is not None:
            endpoint += f"?ref={ref}"
        result = self._run(["api", endpoint], None)
        if result.returncode != 0:
            if "HTTP 404" in result.stderr:
                return None
            raise GitHubError(_failure(["api", endpoint], result))
        data = json.loads(result.stdout)
        if not isinstance(data, dict) or data.get("encoding") != "base64":
            raise GitHubError(f"{repository}:{path} is not a readable file")
        text = base64.b64decode(data["content"]).decode("utf-8")
        return RemoteFile(text=text, blob=str(data["sha"]))

    def names(self, repository: Repository) -> tuple[str, ...]:
        listing = json.loads(
            self._call(["api", f"repos/{repository}/contents/"]).stdout
        )
        return tuple(
            str(entry["name"]) for entry in listing if entry.get("type") == "file"
        )

    def write(
        self,
        repository: Repository,
        path: str,
        text: str,
        message: str,
        previous: str | None,
    ) -> None:
        body: dict[str, str] = {
            "message": message,
            "content": base64.b64encode(text.encode("utf-8")).decode("ascii"),
        }
        if previous is not None:
            body["sha"] = previous
        arguments = [
            "api",
            "--method",
            "PUT",
            f"repos/{repository}/contents/{path}",
            "--input",
            "-",
        ]
        result = self._run(arguments, json.dumps(body))
        if result.returncode == 0:
            return
        if "HTTP 409" in result.stderr or '"sha"' in result.stderr:
            raise ConflictError(
                f"{repository}:{path} changed while it was being written"
            )
        raise GitHubError(_failure(arguments, result))

    def _call(self, arguments: Sequence[str]) -> GhResult:
        result = self._run(arguments, None)
        if result.returncode != 0:
            raise GitHubError(_failure(arguments, result))
        return result


def _failure(arguments: Sequence[str], result: GhResult) -> str:
    detail = result.stderr.strip() or result.stdout.strip()
    return f"gh {' '.join(arguments[:2])} failed: {detail}"
