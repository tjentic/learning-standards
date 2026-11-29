import pytest
from learning.concepts import MapError
from learning.library import Library, MapUnavailableError
from learning.locations import MapRef, Repository
from learning.memory import InMemoryGitHub

PUBLISHER = Repository("tjentic", "rust-standards")


def test_load_reads_the_map_and_its_teaching_guide(github: InMemoryGitHub) -> None:
    loaded = Library(github).load(MapRef(PUBLISHER))
    assert loaded.concept_map.subject == "rust"
    assert "Compare with C++" in loaded.teaching
    assert loaded.commit == github.head(PUBLISHER)


def test_load_pins_to_a_commit_even_after_the_map_moves(
    github: InMemoryGitHub, map_text: str
) -> None:
    pinned = github.head(PUBLISHER)
    github.commit(PUBLISHER, {"standards/guide/concepts.toml": "broken ="})
    loaded = Library(github).load(MapRef(PUBLISHER), pinned)
    assert len(loaded.concept_map.concepts) == 4
    with pytest.raises(MapError, match="not valid TOML"):
        Library(github).load(MapRef(PUBLISHER))


def test_load_reports_a_missing_map(github: InMemoryGitHub) -> None:
    with pytest.raises(MapUnavailableError, match="does not exist"):
        Library(github).load(MapRef(PUBLISHER, "nope.toml"))


def test_load_reports_a_missing_teaching_guide(map_text: str) -> None:
    github = InMemoryGitHub()
    github.commit(PUBLISHER, {"standards/guide/concepts.toml": map_text})
    with pytest.raises(MapUnavailableError, match="teaching guide"):
        Library(github).load(MapRef(PUBLISHER))
