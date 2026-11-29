import pytest
from learning.locations import DEFAULT_MAP_PATH, LocationError, MapRef, Repository


def test_repository_parses_owner_and_name() -> None:
    assert Repository.parse("tjentic/rust-standards") == Repository(
        "tjentic", "rust-standards"
    )
    assert str(Repository("a", "b")) == "a/b"


@pytest.mark.parametrize("text", ["", "norepo", "a/b/c", "/b", "a/"])
def test_repository_rejects_malformed_text(text: str) -> None:
    with pytest.raises(LocationError, match="OWNER/REPO"):
        Repository.parse(text)


def test_map_ref_defaults_the_path() -> None:
    ref = MapRef.parse("tjentic/rust-standards")
    assert ref.path == DEFAULT_MAP_PATH
    assert str(ref) == f"tjentic/rust-standards:{DEFAULT_MAP_PATH}"


def test_map_ref_takes_an_explicit_path() -> None:
    assert MapRef.parse("a/b:maps/x.toml").path == "maps/x.toml"


def test_map_ref_rejects_an_empty_path() -> None:
    with pytest.raises(LocationError, match="after ':'"):
        MapRef.parse("a/b:")
