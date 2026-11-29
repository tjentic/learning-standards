import pytest
from learning.github import ConflictError, GitHubError
from learning.locations import Repository
from learning.memory import InMemoryGitHub

REPO = Repository("o", "r")


def test_read_returns_files_at_the_head_and_at_older_commits() -> None:
    github = InMemoryGitHub()
    first = github.commit(REPO, {"a.txt": "one"})
    github.commit(REPO, {"a.txt": "two"})
    head = github.read(REPO, "a.txt")
    assert head is not None
    assert head.text == "two"
    old = github.read(REPO, "a.txt", first)
    assert old is not None
    assert old.text == "one"
    assert github.read(REPO, "missing") is None
    assert github.head(REPO) != first


def test_an_unknown_repository_or_commit_is_an_error() -> None:
    github = InMemoryGitHub()
    with pytest.raises(GitHubError, match="does not exist"):
        github.head(REPO)
    github.commit(REPO, {})
    with pytest.raises(GitHubError, match="No commit"):
        github.read(REPO, "a", "nope")


def test_write_requires_the_blob_that_was_read() -> None:
    github = InMemoryGitHub()
    github.commit(REPO, {})
    github.write(REPO, "a.txt", "one", "Create", None)
    with pytest.raises(ConflictError, match="changed while"):
        github.write(REPO, "a.txt", "two", "Again", None)
    blob = github.read(REPO, "a.txt")
    assert blob is not None
    github.write(REPO, "a.txt", "two", "Update", blob.blob)
    assert github.names(REPO) == ("a.txt",)
    assert [message for _, _, message in github.writes] == ["Create", "Update"]


def test_names_lists_root_files_only() -> None:
    github = InMemoryGitHub()
    github.commit(REPO, {"b.toml": "", "a.toml": "", "dir/c.toml": ""})
    assert github.names(REPO) == ("a.toml", "b.toml")
