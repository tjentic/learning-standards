import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
from learning import commands
from learning.commands import Workspace
from learning.events import Record, SelfReport, render_event
from learning.library import Library
from learning.locations import MapRef, Repository
from learning.memory import InMemoryGitHub
from learning.verify import GitHistory, VerifyError, verify

PUBLISHER = Repository("tjentic", "rust-standards")
RECORD = Repository("tester", "learning")


class FixedHistory:
    def __init__(self, *versions: str) -> None:
        self._versions = versions

    def versions(self, path: str) -> tuple[str, ...]:
        return self._versions


@pytest.fixture
def written(workspace: Workspace, github: InMemoryGitHub, tmp_path: Path) -> Path:
    """A record with one skipped and one answered question, checked out in tmp_path."""
    commands.start(workspace, "rust", MapRef(PUBLISHER))
    skipped = commands.ask(workspace, "rust").question
    commands.skip(workspace, "rust", skipped.id)
    ask = commands.ask(workspace, "rust").question
    commands.answer(
        workspace,
        "rust",
        ask.id,
        text="ok",
        met=("immutable", "shadowing"),
        missed=(),
        hinted=False,
        judged_by="model",
    )
    file = github.read(RECORD, "rust.toml")
    assert file is not None
    (tmp_path / "rust.toml").write_text(file.text, encoding="utf-8")
    return tmp_path


def problems(
    directory: Path, github: InMemoryGitHub, history: FixedHistory
) -> tuple[str, ...]:
    with pytest.raises(VerifyError, match="problem") as raised:
        verify(directory, Library(github), history)
    return raised.value.problems


def test_a_valid_record_verifies(written: Path, github: InMemoryGitHub) -> None:
    result = verify(written, Library(github), FixedHistory())
    assert (result.subjects, result.events) == (("rust",), 4)


def test_a_rewritten_history_is_reported(written: Path, github: InMemoryGitHub) -> None:
    text = (written / "rust.toml").read_text(encoding="utf-8")
    found = problems(written, github, FixedHistory(text[:40], "rewritten", text))
    assert any("version 2 rewrites" in p or "version 3 rewrites" in p for p in found)
    verify(written, Library(github), FixedHistory(text[:40], text[:200], text))


def test_an_answer_that_does_not_match_the_maps_checks_is_reported(
    written: Path, github: InMemoryGitHub, map_text: str
) -> None:
    text = (written / "rust.toml").read_text(encoding="utf-8")
    (written / "rust.toml").write_text(
        text.replace('"shadowing"]', '"gone"]'), encoding="utf-8"
    )
    found = problems(written, github, FixedHistory())
    assert any("unknown checks ['gone']" in p for p in found)
    assert any("unjudged checks ['shadowing']" in p for p in found)


def test_a_concept_missing_at_the_cited_commit_is_reported(
    written: Path, github: InMemoryGitHub
) -> None:
    text = (written / "rust.toml").read_text(encoding="utf-8")
    (written / "rust.toml").write_text(
        text.replace('concept = "bindings"', 'concept = "ghost"', 1), encoding="utf-8"
    )
    found = problems(written, github, FixedHistory())
    assert any("'ghost', which is not in the map" in p for p in found)


def test_an_unreachable_map_commit_is_reported(
    written: Path, github: InMemoryGitHub
) -> None:
    text = (written / "rust.toml").read_text(encoding="utf-8")
    commit = text.split('map_commit = "')[1].split('"')[0]
    (written / "rust.toml").write_text(text.replace(commit, "0" * 40), encoding="utf-8")
    assert any("map at" in p for p in problems(written, github, FixedHistory()))


def test_a_malformed_record_and_a_misnamed_file_are_reported(
    written: Path, github: InMemoryGitHub
) -> None:
    (written / "bad.toml").write_text("subject = ", encoding="utf-8")
    other = Record.new_text("cpp", MapRef(PUBLISHER)) + "\n" + render_event_text()
    (written / "cpp-notes.toml").write_text(other, encoding="utf-8")
    found = problems(written, github, FixedHistory())
    assert any(p.startswith("bad.toml: not valid TOML") for p in found)
    assert any("cpp-notes.toml: records the subject 'cpp'" in p for p in found)


def render_event_text() -> str:
    return render_event(
        SelfReport(concept="move", at=datetime(2026, 11, 30, tzinfo=UTC))
    )


def test_git_history_returns_each_version_of_a_file(tmp_path: Path) -> None:
    def git(*arguments: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    for text in ("one\n", "one\ntwo\n"):
        (tmp_path / "rust.toml").write_bytes(text.encode("utf-8"))
        git("add", ".")
        git("commit", "-q", "-m", "change")
    assert GitHistory(tmp_path).versions("rust.toml") == ("one\n", "one\ntwo\n")
