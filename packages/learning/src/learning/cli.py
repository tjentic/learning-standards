"""The `learning` command. Only this module reads process state."""

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from learning import commands
from learning.commands import Workspace
from learning.errors import LearningError
from learning.github import GhCli, GitHub
from learning.library import Library
from learning.locations import MapRef, Repository
from learning.render import Result, as_json, as_text
from learning.store import RecordStore
from learning.verify import GitHistory, verify

RECORD_REPOSITORY = "learning"


class Command(StrEnum):
    START = "start"
    NEXT = "next"
    ASK = "ask"
    RECORD = "record"
    STRUGGLING = "struggling"
    DUE = "due"
    SHOW = "show"
    CHECK = "check"
    VERIFY = "verify"


@dataclass(frozen=True, slots=True)
class Environment:
    """The process state that commands receive as parameters."""

    github: GitHub
    now: datetime
    directory: Path

    def workspace(self, record: str | None) -> Workspace:
        repository = (
            Repository.parse(record)
            if record is not None
            else Repository(self.github.login(), RECORD_REPOSITORY)
        )
        return Workspace(
            RecordStore(self.github, repository), Library(self.github), self.now
        )


type Handler = Callable[[argparse.Namespace, Environment], Result]


def _start(args: argparse.Namespace, env: Environment) -> Result:
    return commands.start(
        env.workspace(args.record), args.subject, MapRef.parse(args.map)
    )


def _next(args: argparse.Namespace, env: Environment) -> Result:
    return commands.next_concept(env.workspace(args.record), args.subject)


def _ask(args: argparse.Namespace, env: Environment) -> Result:
    return commands.ask(
        env.workspace(args.record), args.subject, args.concept, args.question
    )


def _record(args: argparse.Namespace, env: Environment) -> Result:
    workspace = env.workspace(args.record)
    if args.skipped:
        return commands.skip(workspace, args.subject, args.ask_id)
    return commands.answer(
        workspace,
        args.subject,
        args.ask_id,
        text=args.answer,
        met=args.met,
        missed=args.missed,
        hinted=args.hinted,
        judged_by=args.judge,
    )


def _struggling(args: argparse.Namespace, env: Environment) -> Result:
    return commands.struggling(env.workspace(args.record), args.subject, args.concept)


def _due(args: argparse.Namespace, env: Environment) -> Result:
    return commands.due(env.workspace(args.record), args.subject, args.limit)


def _show(args: argparse.Namespace, env: Environment) -> Result:
    workspace = env.workspace(args.record)
    if args.concept is not None:
        return commands.show_concept(workspace, args.subject, args.concept)
    if args.areas:
        return commands.show_areas(workspace, args.subject)
    return commands.show_concepts(workspace, args.subject)


def _check(args: argparse.Namespace, env: Environment) -> Result:
    return commands.check(env.directory / args.map, env.directory / args.root)


def _verify(args: argparse.Namespace, env: Environment) -> Result:
    directory = env.directory / args.directory
    return verify(directory, Library(env.github), GitHistory(directory))


HANDLERS: Mapping[Command, Handler] = {
    Command.START: _start,
    Command.NEXT: _next,
    Command.ASK: _ask,
    Command.RECORD: _record,
    Command.STRUGGLING: _struggling,
    Command.DUE: _due,
    Command.SHOW: _show,
    Command.CHECK: _check,
    Command.VERIFY: _verify,
}


def _ids(text: str) -> tuple[str, ...]:
    return tuple(filter(None, map(str.strip, text.split(","))))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="learning", description="A deterministic learning record."
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="print JSON")
    common.add_argument(
        "--record",
        metavar="OWNER/REPO",
        help="the record repository (default: <you>/learning)",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(command: Command, help_text: str) -> argparse.ArgumentParser:
        return sub.add_parser(
            command, parents=[common], help=help_text, description=help_text
        )

    start = add(Command.START, "begin a subject's record from a concept map")
    start.add_argument("subject")
    start.add_argument("map", metavar="OWNER/REPO[:PATH]")

    add(
        Command.NEXT, "show the open question, else the next review or concept"
    ).add_argument("subject")

    ask = add(Command.ASK, "open a question")
    ask.add_argument("subject")
    ask.add_argument("--concept")
    ask.add_argument("--question", help="a question from real work; needs --concept")

    record = add(Command.RECORD, "close a question with an answer or a skip")
    record.add_argument("subject")
    record.add_argument("ask_id", type=int)
    record.add_argument("--answer")
    record.add_argument("--met", type=_ids, metavar="IDS")
    record.add_argument("--missed", type=_ids, metavar="IDS")
    record.add_argument("--hinted", action="store_true")
    record.add_argument("--judge", metavar="MODEL")
    record.add_argument("--skipped", action="store_true")

    struggling = add(Command.STRUGGLING, "record that a concept is a struggle")
    struggling.add_argument("subject")
    struggling.add_argument("concept")

    due = add(Command.DUE, "list open questions and due reviews")
    due.add_argument("subject", nargs="?")
    due.add_argument("--limit", type=int, default=commands.DEFAULT_REVIEW_LIMIT)

    show = add(Command.SHOW, "show statuses, or one concept's lesson and evidence")
    show.add_argument("subject")
    show.add_argument("concept", nargs="?")
    show.add_argument("--areas", action="store_true", help="summarise by area")

    check = add(Command.CHECK, "check a local concept map")
    check.add_argument("map", metavar="MAP.toml")
    check.add_argument("--root", default=".", help="the publisher's root (default: .)")

    verify_parser = add(Command.VERIFY, "check a record repository")
    verify_parser.add_argument("--directory", default=".")
    return parser


def _require_answer(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.command != Command.RECORD:
        return
    given = {
        "--answer": args.answer,
        "--met": args.met,
        "--missed": args.missed,
        "--judge": args.judge,
    }
    if args.skipped:
        extra = [name for name, value in given.items() if value is not None] + (
            ["--hinted"] if args.hinted else []
        )
        if extra:
            parser.error(f"--skipped cannot be combined with {', '.join(extra)}")
    elif missing := [name for name, value in given.items() if value is None]:
        parser.error(f"record needs {', '.join(missing)}, or --skipped")


def run(argv: Sequence[str], env: Environment) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _require_answer(parser, args)
    try:
        result = HANDLERS[Command(args.command)](args, env)
    except LearningError as error:
        if args.json:
            print(json.dumps({"error": str(error), "problems": list(error.problems)}))
        else:
            print(f"error: {error}", file=sys.stderr)
        return 1
    print(as_json(result) if args.json else as_text(result))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    environment = Environment(GhCli(), datetime.now(UTC), Path.cwd())
    return run(sys.argv[1:] if argv is None else argv, environment)
