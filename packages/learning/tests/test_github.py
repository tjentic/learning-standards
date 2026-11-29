import base64
import json
from collections.abc import Sequence

import pytest
from learning.github import ConflictError, GhCli, GhResult, GitHubError
from learning.locations import Repository

REPO = Repository("tjentic", "rust-standards")


class ScriptedGh:
    """A `gh` runner that returns canned results and remembers its calls."""

    def __init__(self, *results: GhResult) -> None:
        self.results = list(results)
        self.calls: list[tuple[Sequence[str], str | None]] = []

    def __call__(self, arguments: Sequence[str], stdin: str | None) -> GhResult:
        self.calls.append((arguments, stdin))
        return self.results.pop(0)


def ok(stdout: str = "") -> GhResult:
    return GhResult(0, stdout, "")


def failed(stderr: str) -> GhResult:
    return GhResult(1, "", stderr)


def test_login_asks_gh_for_the_signed_in_user() -> None:
    gh = ScriptedGh(ok("tomjseery\n"))
    assert GhCli(gh).login() == "tomjseery"
    assert gh.calls[0][0] == ["api", "user", "--jq", ".login"]


def test_head_asks_for_the_default_branch_commit_sha() -> None:
    gh = ScriptedGh(ok("abc123\n"))
    assert GhCli(gh).head(REPO) == "abc123"
    assert gh.calls[0][0][1] == "repos/tjentic/rust-standards/commits/HEAD"


def test_read_decodes_the_file_at_a_ref() -> None:
    body = json.dumps(
        {
            "encoding": "base64",
            "content": base64.b64encode("héllo".encode()).decode(),
            "sha": "blob1",
        }
    )
    gh = ScriptedGh(ok(body))
    file = GhCli(gh).read(REPO, "a/b.toml", "deadbeef")
    assert file is not None
    assert (file.text, file.blob) == ("héllo", "blob1")
    assert (
        gh.calls[0][0][1]
        == "repos/tjentic/rust-standards/contents/a/b.toml?ref=deadbeef"
    )


def test_read_returns_none_for_a_missing_file() -> None:
    gh = ScriptedGh(failed("gh: Not Found (HTTP 404)"))
    assert GhCli(gh).read(REPO, "missing.toml") is None


def test_read_reports_other_failures() -> None:
    gh = ScriptedGh(failed("gh: Bad credentials (HTTP 401)"))
    with pytest.raises(GitHubError, match="401"):
        GhCli(gh).read(REPO, "x.toml")


def test_read_rejects_a_directory() -> None:
    gh = ScriptedGh(ok("[]"))
    with pytest.raises(GitHubError, match="not a readable file"):
        GhCli(gh).read(REPO, "dir")


def test_names_lists_only_files() -> None:
    listing = [
        {"name": "rust.toml", "type": "file"},
        {"name": ".github", "type": "dir"},
    ]
    gh = ScriptedGh(ok(json.dumps(listing)))
    assert GhCli(gh).names(REPO) == ("rust.toml",)


def test_write_sends_the_blob_it_read_as_json_on_standard_input() -> None:
    gh = ScriptedGh(ok())
    GhCli(gh).write(REPO, "rust.toml", "text é", "Ask", "blob1")
    arguments, stdin = gh.calls[0]
    assert arguments[:3] == ["api", "--method", "PUT"]
    assert arguments[-2:] == ["--input", "-"]
    assert stdin is not None
    assert json.loads(stdin) == {
        "message": "Ask",
        "content": base64.b64encode("text é".encode()).decode(),
        "sha": "blob1",
    }


def test_write_creates_a_file_without_a_blob() -> None:
    gh = ScriptedGh(ok())
    GhCli(gh).write(REPO, "rust.toml", "t", "Start", None)
    assert gh.calls[0][1] is not None
    assert "sha" not in json.loads(gh.calls[0][1])


@pytest.mark.parametrize(
    "stderr",
    [
        "gh: x does not match (HTTP 409)",
        'gh: Invalid request.\n\n"sha" wasn\'t supplied. (HTTP 422)',
    ],
)
def test_write_reports_a_changed_file_as_a_conflict(stderr: str) -> None:
    gh = ScriptedGh(failed(stderr))
    with pytest.raises(ConflictError, match="changed while"):
        GhCli(gh).write(REPO, "rust.toml", "t", "Ask", "old")


def test_write_reports_other_failures() -> None:
    gh = ScriptedGh(failed("gh: Resource not accessible (HTTP 403)"))
    with pytest.raises(GitHubError, match="403"):
        GhCli(gh).write(REPO, "rust.toml", "t", "Ask", None)
