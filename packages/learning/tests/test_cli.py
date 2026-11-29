import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from learning.cli import Environment, run
from learning.locations import Repository
from learning.memory import InMemoryGitHub

NOW = datetime(2026, 11, 30, 19, 0, tzinfo=UTC)
PUBLISHER = Repository("tjentic", "rust-standards")
MAP_ARG = "tjentic/rust-standards"


@pytest.fixture
def environment(github: InMemoryGitHub, tmp_path: Path) -> Environment:
    return Environment(github, NOW, tmp_path)


def call(
    environment: Environment, capsys: pytest.CaptureFixture[str], *argv: str
) -> tuple[int, str, str]:
    code = run(argv, environment)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_the_default_record_repository_is_the_signed_in_users_learning(
    environment: Environment, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = call(environment, capsys, "start", "rust", MAP_ARG, "--json")
    assert code == 0
    assert json.loads(out)["path"] == "rust.toml"


def test_a_session_from_start_to_status_as_json(
    environment: Environment, capsys: pytest.CaptureFixture[str]
) -> None:
    call(environment, capsys, "start", "rust", MAP_ARG)
    code, out, _ = call(environment, capsys, "ask", "rust", "--json")
    ask = json.loads(out)
    assert code == 0
    assert ask["question"]["id"] == 1
    assert [c["id"] for c in ask["lesson"]["concept"]["checks"]] == [
        "immutable",
        "shadowing",
    ]

    code, out, _ = call(
        environment,
        capsys,
        "record",
        "rust",
        "1",
        "--answer",
        "They are immutable",
        "--met",
        "immutable,shadowing",
        "--missed",
        "",
        "--judge",
        "model",
        "--json",
    )
    recorded = json.loads(out)
    assert code == 0
    assert recorded["event"]["verdict"] == "good"
    assert recorded["progress"]["status"] == "shaky"

    code, out, _ = call(environment, capsys, "next", "rust", "--json")
    assert json.loads(out)["lesson"]["concept"]["id"] == "move"

    code, out, _ = call(environment, capsys, "show", "rust", "--areas", "--json")
    assert json.loads(out)["areas"][0]["shaky"] == 1


def test_text_output_for_a_person(
    environment: Environment, capsys: pytest.CaptureFixture[str]
) -> None:
    call(environment, capsys, "start", "rust", MAP_ARG)
    _, out, _ = call(environment, capsys, "next", "rust")
    assert "The next new concept" in out
    assert "Show shadowing before the rule." in out
    _, out, _ = call(environment, capsys, "show", "rust")
    assert "bindings" in out
    _, out, _ = call(environment, capsys, "show", "rust", "--areas")
    assert "| Ownership |" in out
    _, out, _ = call(environment, capsys, "due")
    assert "Nothing is due" in out
    _, out, _ = call(environment, capsys, "struggling", "rust", "move")
    assert "struggling" in out
    _, out, _ = call(environment, capsys, "show", "rust", "move")
    assert "Moves" in out
    _, out, _ = call(environment, capsys, "ask", "rust", "--concept", "move")
    assert out.startswith("Question 1 (move)")
    _, out, _ = call(environment, capsys, "record", "rust", "1", "--skipped")
    assert "Recorded skipped" in out


def test_a_failure_prints_an_error_and_exits_one(
    environment: Environment, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = call(environment, capsys, "next", "rust")
    assert (code, out) == (1, "")
    assert "learning start rust" in err
    code, out, err = call(environment, capsys, "next", "rust", "--json")
    assert code == 1
    assert "learning start rust" in json.loads(out)["error"]


def test_record_demands_a_complete_answer_or_a_skip(
    environment: Environment, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit, match="2") as raised:
        run(["record", "rust", "1", "--answer", "x"], environment)
    assert raised.value.code == 2
    assert "--met, --missed, --judge" in capsys.readouterr().err
    with pytest.raises(SystemExit, match="2"):
        run(["record", "rust", "1", "--skipped", "--answer", "x"], environment)
    assert "--skipped cannot be combined" in capsys.readouterr().err


def test_a_verdict_cannot_be_supplied(environment: Environment) -> None:
    with pytest.raises(SystemExit, match="2") as raised:
        run(
            [
                "record",
                "rust",
                "1",
                "--answer",
                "x",
                "--met",
                "a",
                "--missed",
                "",
                "--judge",
                "m",
                "--verdict",
                "good",
            ],
            environment,
        )
    assert raised.value.code == 2


def test_check_and_verify_run_against_local_files(
    environment: Environment,
    capsys: pytest.CaptureFixture[str],
    map_text: str,
    tmp_path: Path,
) -> None:
    guide = tmp_path / "standards" / "guide"
    guide.mkdir(parents=True)
    (guide / "concepts.toml").write_text(map_text, encoding="utf-8")
    (guide / "teaching.md").write_text("Teach.", encoding="utf-8")
    code, out, _ = call(
        environment, capsys, "check", "standards/guide/concepts.toml", "--json"
    )
    assert (code, json.loads(out)["concepts"]) == (0, 4)

    (guide / "concepts.toml").write_text("subject = ", encoding="utf-8")
    code, out, _ = call(
        environment, capsys, "check", "standards/guide/concepts.toml", "--json"
    )
    assert code == 1
    assert "not valid TOML" in json.loads(out)["problems"][0]

    (tmp_path / "rust.toml").write_text("subject = ", encoding="utf-8")
    code, out, _ = call(environment, capsys, "verify", "--json")
    assert code == 1
    assert "rust.toml: not valid TOML" in json.loads(out)["problems"][0]


def test_text_output_for_reviews_checks_and_verification(
    environment: Environment,
    capsys: pytest.CaptureFixture[str],
    map_text: str,
    tmp_path: Path,
) -> None:
    call(environment, capsys, "start", "rust", MAP_ARG)
    call(environment, capsys, "struggling", "rust", "move")
    later = Environment(environment.github, NOW.replace(day=29, month=12), tmp_path)
    _, out, _ = call(later, capsys, "due")
    assert "rust: move was due 2026-12-01" in out
    guide = tmp_path / "standards" / "guide"
    guide.mkdir(parents=True)
    (guide / "concepts.toml").write_text(map_text, encoding="utf-8")
    (guide / "teaching.md").write_text("Teach.", encoding="utf-8")
    _, out, _ = call(later, capsys, "check", "standards/guide/concepts.toml")
    assert "4 concepts and 9 checks are valid" in out
    _, out, _ = call(later, capsys, "verify")
    assert out.strip() == "Verified 0 events in no records"
