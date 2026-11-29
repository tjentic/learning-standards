from datetime import UTC, datetime

import pytest
from learning.events import Asked, QuestionSource, Record
from learning.github import ConflictError
from learning.locations import MapRef, Repository
from learning.memory import InMemoryGitHub
from learning.store import RecordStore, SubjectExistsError, UnknownSubjectError

PUBLISHER = Repository("tjentic", "rust-standards")
RECORD = Repository("tester", "learning")
MAP_REF = MapRef(PUBLISHER)
T0 = datetime(2026, 11, 30, tzinfo=UTC)


def touch(github: InMemoryGitHub) -> None:
    file = github.read(RECORD, "rust.toml")
    assert file is not None
    github.commit(RECORD, {"rust.toml": file.text + "\n"})


def asked(record: Record) -> Asked:
    return Asked(
        id=record.next_ask_id(),
        concept="move",
        at=T0,
        question="Q",
        source=QuestionSource.BANK,
        map_commit="c",
    )


def test_create_writes_a_header_and_load_reads_it_back(github: InMemoryGitHub) -> None:
    store = RecordStore(github, RECORD)
    store.create("rust", MAP_REF)
    stored = store.load("rust")
    assert stored.record.map_ref == MAP_REF
    assert stored.record.events == ()
    assert store.subjects() == ("rust",)
    assert github.writes[-1][1:] == ("rust.toml", "Start rust")


def test_create_refuses_to_overwrite(github: InMemoryGitHub) -> None:
    store = RecordStore(github, RECORD)
    store.create("rust", MAP_REF)
    with pytest.raises(SubjectExistsError, match=r"already has rust\.toml"):
        store.create("rust", MAP_REF)


def test_load_names_the_command_to_start_a_missing_subject(
    github: InMemoryGitHub,
) -> None:
    with pytest.raises(UnknownSubjectError, match="learning start cpp"):
        RecordStore(github, RECORD).load("cpp")


def test_append_adds_one_commit_that_only_adds_text(github: InMemoryGitHub) -> None:
    store = RecordStore(github, RECORD)
    store.create("rust", MAP_REF)
    before = store.load("rust").text
    appended = store.append("rust", asked)
    after = store.load("rust")
    assert after.text.startswith(before)
    assert after.record == appended.record
    assert github.writes[-1][2] == "rust: asked"


def test_append_rebuilds_from_the_newer_record_after_a_conflict(
    github: InMemoryGitHub,
) -> None:
    store = RecordStore(github, RECORD)
    store.create("rust", MAP_REF)

    def another_session() -> None:
        RecordStore(github, RECORD).append("rust", asked)

    github.before_write = another_session
    seen: list[int] = []

    def build(record: Record) -> Asked:
        seen.append(len(record.events))
        return asked(record) if record.open_question() is None else _raise()

    with pytest.raises(ValueError, match="already open"):
        store.append("rust", build)
    assert seen == [0, 1]


def _raise() -> Asked:
    raise ValueError("already open")


def test_append_gives_up_when_the_file_keeps_changing(github: InMemoryGitHub) -> None:
    store = RecordStore(github, RECORD)
    store.create("rust", MAP_REF)
    count = 0

    def always_conflict(record: Record) -> Asked:
        nonlocal count
        count += 1
        github.before_write = lambda: touch(github)
        return asked(record)

    with pytest.raises(ConflictError, match="kept changing"):
        store.append("rust", always_conflict)
    assert count == 5
