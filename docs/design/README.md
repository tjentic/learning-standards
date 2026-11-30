# Learning and tutoring design

| Fact | Value |
| --- | --- |
| Status | Agreed 29 Nov 2026, with every recommendation in [decisions](#8-decisions) accepted |
| Owner | Tommy Seery |
| Scope | The learning plugin and tool; the files each language publisher and the learner's record repository hold |
| Implemented in | This repository, `packages/learning/` and `plugins/learning/` |

### In 30 seconds

- This repository holds everything that is the same for every language: the method, the determinism, the `learning` tool and the skills `learning:explain` and `learning:quiz`.
- Each language publisher holds how its language is taught: `standards/guide/concepts.toml` and `standards/guide/teaching.md`. The tool hands both to the skills with every lesson and question.
- The learner's record is one append-only TOML event log per subject in a private repository, `<you>/learning`. Status and schedule are never stored: the tool replays the events through [FSRS](https://github.com/open-spaced-repetition/py-fsrs).
- The agent only judges whether each checklist point is met. The tool computes the verdict, the status, the due date and the next concept.
- Everything the tool reads or writes on GitHub goes through the learner's signed-in `gh`. It handles no token.

```mermaid
flowchart TB
    T((Learner)) -->|1| A[Claude Code or Codex]:::theirs
    TJ[TJentic, optional]:::theirs -.->|2| A
    subgraph LS[Learning system]
        L[explain skill]:::ours
        U[quiz skill]:::ours
        C[learning tool]:::ours
        R[(Record repo<br/>OWNER/learning)]:::ours
    end
    A -->|3| L
    A -->|3| U
    L -->|4| C
    U -->|5| C
    C -->|6| F[fsrs library]:::theirs
    C -->|7| G[gh and GitHub]:::theirs
    G -->|8| M[(Concept maps in<br/>language publishers)]:::theirs
    G -->|9| R
    classDef ours fill:#1F6FEB,stroke:#0B3D91,color:#FFFFFF
    classDef theirs fill:#F2CC60,stroke:#9A6700,color:#1F2328
```

| # | What moves |
| --- | --- |
| 1 | The learner asks to learn, to be quizzed or for a debrief, and answers in their own words |
| 2 | TJentic may load the same plugin. Nothing in the system depends on it |
| 3 | The client loads `learning:explain` or `learning:quiz` from the installed plugin |
| 4 | `explain` reads statuses and the next concept. It never writes |
| 5 | `quiz` opens a question, then closes it with the answer and the judged checks |
| 6 | The tool replays the answers through FSRS to get each concept's schedule |
| 7 | The tool reads and writes GitHub through the signed-in `gh` |
| 8 | Each language publisher's `concepts.toml` is read at its default branch's head |
| 9 | Events are appended to the record, one commit each |

---

## 1. Repositories

| Part | Chosen | Rejected because |
| --- | --- | --- |
| `explain` and `quiz` skills, the tool | New publisher `tjentic/learning-standards`, plugin `learning` | personal-standards hosts only Tommy's engineering rules, and teaching method belongs to no language |
| Each language's concept map | `standards/guide/concepts.toml` in each language publisher | A map inside the learning publisher would separate it from the terminology, prerequisites and references its language already owns |
| The record | A private repository, `<you>/learning` | A Git-ignored file per checkout does not follow the learner between machines, and agent memory is not an audit trail |
| How each language is taught | `standards/guide/teaching.md` in each language publisher, plus an `approach` per concept in its map | A skill per language would copy the method into every repository, and the copies would drift |

[Placement](https://github.com/tjentic/agent-standards/blob/794af9eebd91ee5cccd458eb84377a94693cee08/standards/convention/placement.md) gives a genuinely new subject a new repository. TJ Agents kept teaching separate too ([teaching](https://github.com/tj-agents/learning/blob/22d3ea2b9265ad7b9dd2b11070a38574c819af46/.agents/learning/policy/teaching/SKILL.md)).

### 1.1 Generic and contextual

This repository owns what is the same for every language. Each language publisher owns how that language is taught. Its teaching guide says which comparisons to draw (from C++ and C#, for the first learner), which compiler messages and tools to show, and the usual misconceptions. Each concept's `approach` says how to teach that one concept. The tool hands both to the skill with every lesson and question, so the agent cannot forget to load them. There is no per-language learning skill.

---

## 2. Data formats

### 2.1 Concept map

The map is TOML. It is hand-written and reviewed in pull requests, so it needs comments and clean diffs. The standard library's `tomllib` reads it. YAML needs a third-party parser and coerces bare values. JSON has no comments.

The header names the language's teaching guide (`teaching`). A concept has a stable `id`, a `title`, an `area`, `requires`, an optional `approach`, two to four `checks` (rubric points with ids) and `questions` (a small bank). The file is in teaching order: every concept's prerequisites come earlier. [Add a language](../add-a-language/README.md) shows the file.

### 2.2 Record

The record is TOML, one append-only event log per subject: `rust.toml`, `cpp.toml`, `win32.toml`. The header names the map (`map = "tjentic/rust-standards:standards/guide/concepts.toml"`), so the tool needs no other configuration. Each write appends one `[[event]]`, so diffs only add and history is the audit trail.

```toml
subject = "rust"
map = "tjentic/rust-standards:standards/guide/concepts.toml"

[[event]]
kind = "asked"
id = 1
concept = "borrowing"
at = 2026-11-30T19:02:11Z
question = "Why can't you push to a Vec while holding a reference to its first element?"
source = "bank"
map_commit = "9b78177ffc0f7898dabef2f4817686fc1b65a6ec"

[[event]]
kind = "answered"
asked = 1
at = 2026-11-30T19:05:40Z
answer = "Push may reallocate, so the reference would dangle."
met = ["rule", "no-dangling"]
missed = ["why"]
hinted = false
verdict = "hard"
judged_by = "claude-opus-5-5"
```

| Event kind | Meaning | Evidence |
| --- | --- | --- |
| `asked` | A question opened, from the `bank` or from real work (`context`) | No |
| `answered` | The judged checks, and the verdict the tool computed from them | Yes |
| `skipped` | A question declined | No |
| `self-report` | The learner says they are struggling. Its verdict is always `again` | Yes |
| `imported` | Evidence carried over from an earlier record, with a verdict and the stability it earned | Yes |

### 2.3 Status and schedule are derived

Status and schedule are never stored. The tool derives them by replaying the events, so no edit can set a status that no answer supports.

| Status | Rule (computed) |
| --- | --- |
| `unseen` | No answered, imported or self-report event |
| `shaky` | Has evidence but is not fluent |
| `fluent` | Latest verdict is `good` and FSRS stability is at least 21 days |

With fuzzing off, three on-schedule `good` answers reach fluent, on days 0, 2 and 13. Five `hard` answers in a row only reach a stability of 18 days, and the latest-verdict rule keeps such a concept shaky in any case.

---

## 3. The tool and its library

### 3.1 Library survey

Surveyed on 29 Nov 2026 with the PyPI JSON API, the GitHub API and GitHub's dependents pages.

| Candidate | Latest release | Last commit | Dependents (repositories / packages) | Downloads per month | Notes |
| --- | --- | --- | --- | --- | --- |
| **[fsrs](https://github.com/open-spaced-repetition/py-fsrs)** (py-fsrs) | 6.3.4, 2026-11-29 | 2026-11-29 | 156 / 21 | 413k | MIT. Depends only on typing-extensions. The reference implementation of the FSRS algorithm Anki uses |
| [fsrs-rs-python](https://github.com/open-spaced-repetition/fsrs-rs-python) | 0.9.3, 2026-08-31 | 2026-11-25 | 3 / 0 | 8.5k | Rust bindings. No licence |
| [ebisu](https://github.com/fasiha/ebisu) | 2.2.0, 2024-09-01 | 2024-09-01 | 21 / – | 16.6k | Needs numpy and scipy |
| [anki-sm-2](https://github.com/open-spaced-repetition/anki-sm-2) | 0.2.0, 2024-12-07 | 2024-12-13 | – | 136 | AGPL |
| [supermemo2](https://github.com/alankan886/SuperMemo2) | 3.0.1, 2024-06-23 | archived | 0 | – | Archived |

`fsrs` is the only actively maintained candidate and by far the most depended on:

- `Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False)` gives whole-day intervals. Its default minute-level steps suit flashcards, not concepts.
- Replaying the same events gave identical card JSON five times out of five. With fuzzing on, 20 runs gave three due dates, so fuzzing stays off.
- `Card(state=Review, stability=…, last_review=…)` seeds an imported status.

`uv.lock` pins `fsrs`. A deliberate upgrade re-derives every schedule, which is safe because nothing derived is stored.

### 3.2 Other libraries

| Need | Chosen | Compared | Why |
| --- | --- | --- | --- |
| Read TOML | `tomllib` (standard library) | `tomli` | Built in |
| Write TOML | `tomlkit` | `tomli-w`, which cannot preserve a file | Keeps the file's text, so an append only adds |
| Validate the schema | `pydantic` dataclasses | `attrs` with `cattrs`, `msgspec` | Validates into the frozen dataclasses the conventions ask for, with discriminated event kinds and located messages |
| Find prerequisite cycles | `graphlib` (standard library) | A hand-written walk | Built in |
| GitHub access | The signed-in `gh` CLI | `PyGithub`, `githubkit` | Each would need a token of its own, and the tool would handle it |
| Command line | `argparse` (standard library) | `click`, `typer`, `cyclopts` | Nine subcommands with plain options need no dependency |

### 3.3 Mapping judged checks to FSRS

The tool turns the agent's per-check judgement into a verdict, and the verdict into an FSRS rating.

| Judged checks | Verdict | FSRS rating |
| --- | --- | --- |
| All met, no hint | `good` | Good |
| All met with a hint, or at least half met | `hard` | Hard |
| Fewer than half met | `again` | Again |
| The learner says they are struggling (`self-report`) | `again` | Again |

FSRS's `Easy` rating goes unused: no one can judge "effortless" consistently.

### 3.4 Packaging

The repository is a script repository. The tool is its workspace member `packages/learning/` and exposes a `learning` command. Skills run `uvx --from "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning" learning …`, which builds in uv's cache, not the plugin directory. The plugin lives at `plugins/learning/`, and a client may install only that folder, so the tool is fetched by its Git location, not by a path beside the skills. `uv tool install "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning"` makes the command available in a plain terminal too.

### 3.5 Finding the record on any machine

The record repository defaults to `<gh login>/learning`, from `gh api user`. `--record OWNER/REPO` overrides it. Each subject file names its map. A fresh machine needs only `gh auth login` and uv, with no local file or variable. Writes are a contents-API `PUT` carrying the file's blob SHA, so two sessions cannot overwrite each other: on a conflict the tool re-reads, rebuilds the event from the newer record and appends again. Agent sessions need the network anyway, so there is no offline mode.

### 3.6 Commands

[The README](../../README.md#commands) lists every command. Each takes `--json`.

| Command | Reads | Writes |
| --- | --- | --- |
| `start` | The map | `<subject>.toml` with its header |
| `next` | The map and the record | Nothing |
| `ask` | The map and the record | An `asked` event. By default it takes `next` and the least recently asked bank question. It refuses while a question is open |
| `record` | The map at the question's `map_commit`, and the record | An `answered` event, or a `skipped` one. `met` and `missed` must exactly partition the concept's checks |
| `struggling` | The map and the record | A `self-report` event |
| `due` | Maps and records | Nothing. Lists open questions, then due reviews within a daily budget: the limit minus today's answers |
| `show` | The map and the record | Nothing |
| `check` | A local map | Nothing. Runs in each language publisher's CI |
| `verify` | The record, and the maps at each `map_commit` | Nothing. Runs in the record repository's CI |

---

## 4. Consistent judging

| Option | Consistency | Tests understanding | Decision |
| --- | --- | --- | --- |
| Holistic agent verdict (the earlier explain-and-quiz) | Low: drifts by session and model | Yes | Rejected |
| Question bank with fixed answers, auto-graded | Full | Only recall and prediction | Rejected as too narrow |
| Analytic rubric per concept plus a question bank | High: the judgement is one yes or no per check | Yes | Agreed 29 Nov 2026 |

**Deterministic:** the next concept, its due date, the bank question, which checks apply, the verdict, rating, status and schedule, and rejecting unknown ids, incomplete check lists or a supplied verdict.

**Agent judgement:** whether each check is met in the learner's words, whether it gave a hint, the answer summary, and for a contextual question its wording and concept. A debrief question from real work uses the same checks, so it is judged on the same scale as a quiz. A `predict` question with a fixed expected outcome could later be auto-graded; it is not in the first slice.

---

## 5. How the skills use the tool

- **`learning:explain`** writes nothing. It reads `learning show <subject> <concept>`, which includes the language's teaching guide and the concept's `approach`, teaches any `unseen` or `shaky` prerequisite first, explains from the map's references (bridging from what the learner knows), then offers a `quiz` question. It also carries the handoff rule: check every concept a task needs and teach the gaps first.
- **`learning:quiz`** runs `learning ask`, which prints the question with the same guidance, poses it, waits for the answer, judges the checks, explains any gap, then runs `learning record`. The exchange ends only when the tool prints the new status. If the learner declines, it records `--skipped`.

### 5.1 Why the agent cannot skip a record or invent a status

| Guard | Effect |
| --- | --- |
| No status is stored, and no flag takes a verdict | The tool computes both |
| An unanswered `asked` event blocks the next `ask`, and `next`, `due` and `show` list it first | A dropped question resurfaces |
| No command records that something was taught or a task finished | Only a `quiz` answer or a self-report is evidence |
| The skills forbid editing record files, and `learning verify` flags any hand edit | The record stays append-only |

---

## 6. Migration

| Subject | Decision |
| --- | --- |
| C++ and Win32 ([cpp:knowledge](https://github.com/tj-agents/cpp/blob/5b116c470c951760f668825814cef0a5df11d763/.agents/base/knowledge/knowledge/SKILL.md), [win32:knowledge](https://github.com/tj-agents/cpp/blob/5b116c470c951760f668825814cef0a5df11d763/.agents/win32/knowledge/knowledge/SKILL.md)) | Not imported yet. The import waits for a C++ map. The legacy file at `5b116c4` remains the archive until then. The 49 "Comfortable with" bullets hold about 90 concepts, and each becomes an `imported` event citing the legacy SHA |
| Rust and Python legacy knowledge | Recorded nothing. Their skill trees become `area`s and their reading lists become `references` |
| personal-standards | One cutover removes explain-and-quiz, its skill, `learning_progress.py` with its test and the README's learning sections, and points to `learning:quiz` |
| Learning paths | `concepts.toml` replaces Rust's `learning-path.md` in the same pull request. Python's follows with its map |
| `guide` and `guide-build` skills | Retired. They track no learner knowledge, and no current project needs a guide |
| Per-repository learning checkpoint | Retired. Open questions replace it |

`learning:quiz` replaces explain-and-quiz: after a task, when the learner asks or the project opts in, it asks a contextual question about a concept in the map and judges it with that concept's checks. It keeps the explicit Skip and the follow-up that changes a condition.

---

## 7. Rust first slice

The Rust map has 24 concepts and 55 checks across seven areas: ownership, types, errors, traits, modules, testing and tooling. It is drafted from the legacy skill tree, the earlier learning path and the house error-handling and domain-design conventions. CLI and terminal UI, platform code and async come in later slices. [Rust concept map](https://github.com/tjentic/rust-standards/blob/main/standards/guide/concepts.toml)

---

## 8. Decisions

<details>
<summary>The six open questions, as agreed on 29 Nov 2026</summary>

| Question | Decision |
| --- | --- |
| Record repository name | `learning`. The tool finds it from the `gh` login. `learning-record` repeats what it is |
| A placement check before the first lesson | No. Tutor from the start of the map: a `good` answer unlocks the next concepts, so known material passes quickly |
| A readable summary committed to the record | No. `learning show` prints it, and a summary file would be stored derived state |
| Retire `guide` and `guide-build` | Yes |
| What unlocks a concept | A prerequisite's latest verdict is `good`. Waiting for fluent would stall a new learner for weeks |
| Import the C++ entries before `cpp-standards` exists | No. Wait for its map |

</details>

---

## Glossary

| Term | Meaning |
| --- | --- |
| Concept map | A language publisher's `concepts.toml`: concepts in teaching order, with prerequisites, checks and questions |
| Check | One rubric point the agent judges as met or missed |
| Verdict | `good`, `hard` or `again`, computed from the judged checks |
| Status | `unseen`, `shaky` or `fluent`, derived by replaying the record |
| Record | The learner's append-only event log for one subject |

Sources: [Concept map and record design](https://github.com/tjentic/tjentic/blob/8e4d76e5087287652f17dc084d8b4111ca7d72ad/plans/migration/PLAN.md#learning-and-tutoring), the [FSRS reference implementation](https://github.com/open-spaced-repetition/py-fsrs), read 29 Nov 2026.
