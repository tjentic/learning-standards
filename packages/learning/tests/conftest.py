from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from learning.commands import Workspace
from learning.github import GitHub
from learning.library import Library
from learning.locations import MapRef, Repository
from learning.memory import InMemoryGitHub
from learning.store import RecordStore

MAP = """\
subject = "rust"
teaching = "standards/guide/teaching.md"
references = ["The Book"]

[areas]
ownership = "Ownership"
errors = "Errors"

[[concept]]
id = "bindings"
title = "Bindings"
area = "ownership"
requires = []
approach = "Show shadowing before the rule."
checks = [
  { id = "immutable", text = "Bindings are immutable by default" },
  { id = "shadowing", text = "Shadowing makes a new binding" },
]
questions = ["Why does shadowing compile?", "When do you write mut?"]

[[concept]]
id = "move"
title = "Moves"
area = "ownership"
requires = ["bindings"]
checks = [
  { id = "invalidates", text = "A move invalidates the old binding" },
  { id = "copy", text = "Copy types are duplicated" },
  { id = "contrast", text = "Contrasts with C++ std::move" },
]
questions = ["Does `let b = a; use(a)` compile for a String?"]

[[concept]]
id = "borrowing"
title = "Borrowing"
area = "ownership"
requires = ["move"]
checks = [
  { id = "rule", text = "Many shared or one exclusive reference" },
  { id = "dangling", text = "A reference cannot outlive its value" },
]
questions = ["Why can't you push while holding a reference?"]

[[concept]]
id = "result"
title = "Result"
area = "errors"
requires = []
checks = [
  { id = "both", text = "Holds a success or an error" },
  { id = "vs-option", text = "Prefers Result when the cause matters" },
]
questions = ["Option or Result for parsing a port?"]
"""

TEACHING = "Compare with C++ and C#. Show the compiler message first."
NOW = datetime(2026, 11, 30, 19, 0, tzinfo=UTC)
PUBLISHER = Repository("tjentic", "rust-standards")
RECORD = Repository("tester", "learning")
MAP_REF = MapRef(PUBLISHER)


@pytest.fixture
def map_text() -> str:
    return MAP


@pytest.fixture
def github() -> InMemoryGitHub:
    fake = InMemoryGitHub(login="tester")
    fake.commit(
        PUBLISHER,
        {
            "standards/guide/concepts.toml": MAP,
            "standards/guide/teaching.md": TEACHING,
        },
    )
    fake.commit(RECORD, {"README.md": "record"})
    return fake


@pytest.fixture
def workspace_at(github: InMemoryGitHub) -> Callable[[datetime], Workspace]:
    def build(now: datetime = NOW) -> Workspace:
        port: GitHub = github
        return Workspace(RecordStore(port, RECORD), Library(port), now)

    return build


@pytest.fixture
def workspace(workspace_at: Callable[[datetime], Workspace]) -> Workspace:
    return workspace_at(NOW)
