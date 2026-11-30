# Learning and tutoring design

| Fact | Value |
| --- | --- |
| Status | Proposed 30 Nov 2026, for Tommy's approval. It revises the version agreed and built on 29 Nov 2026; the [change log](#16-status-and-change-log) says what changed |
| Owner | Tommy Seery |
| Scope | The `learn` and `tutor` skills and the `learning` tool in this repository, the concept map each language publisher holds, and Tommy's private record repository |
| Built so far | The 29 Nov version: `packages/learning/`, `plugins/learning/` (skills `explain` and `quiz`), the Rust concept map and Tommy's record repository |
| Outside it | TJentic's code. [What TJ adds](#76-what-tjentic-adds) lists the acceptance cases this design asks TJentic's plan to carry |

### In 30 seconds

- Most of the system exists and works. The `learning` tool, the record repository and the Rust concept map were agreed and built on 29 Nov. This revision adds what Tommy needs to learn Rust while an agent writes TJentic's core.
- The record gains a `met` event: an agent introduced a concept, usually where it first appeared in TJentic's code. It is never evidence. Only evidence moves a concept past `met`: his own answers, or legacy entries he reviews and imports.
- The skills become `learn`, which introduces the concepts a piece of code uses and records that he met them, and `tutor`, which asks, judges each check and records the answer. The basics underneath are cleared by a short quiz warm-up, not by lessons, and after each piece `tutor` asks one question about what it introduced.
- The tool stays Python on [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs). It moves beside the skills so both ship at one pin, and its library and scheduler parameters are pinned so an upgrade can't move a due date unseen. The [fsrs crate](https://crates.io/crates/fsrs) is the choice if it is ever ported to Rust.
- Tomorrow already works with today's `explain` and `quiz`. [Tomorrow morning](#8-tomorrow-morning) says what to type.

```mermaid
---
config:
  markdownAutoWrap: false
  flowchart:
    wrappingWidth: 400
---
flowchart TB
    Me([Tommy]):::outside
    Client[Claude Code or Codex]:::outside
    TJ[TJentic, optional]:::outside
    subgraph LS[Learning system]
        Learn[learn skill]:::inside
        Tutor[tutor skill]:::inside
        Tool[learning tool]:::inside
        Record[(Record repository<br>OWNER/learning)]:::inside
    end
    Fsrs[py-fsrs library]:::outside
    Maps[(Concept maps in<br>language publishers)]:::outside
    Code[(TJentic's code,<br>written by an agent)]:::outside

    Me -->|1 asks, then answers<br>in his own words| Client
    TJ -.->|2 loads the plugin and adds<br>what an agent could forget| Client
    Client -->|3 writes code| Code
    Client -->|4 loads when code<br>needs a concept| Learn
    Client -->|5 loads after a piece<br>or when a review is due| Tutor
    Learn -->|6 gaps, then met| Tool
    Tutor -->|7 ask, then record| Tool
    Tool -->|8 replays the evidence| Fsrs
    Tool -->|9 reads through gh| Maps
    Tool -->|10 appends events,<br>one commit per command| Record

    classDef inside fill:#1F6FEB,stroke:#0B3D91,color:#FFFFFF
    classDef outside fill:#F2CC60,stroke:#9A6700,color:#1F2328
```

| # | What moves |
| --- | --- |
| 1 | Tommy asks for work, a lesson or a quiz, and answers questions in his own words |
| 2 | Optional. TJ loads the same plugin and adds the prompts and checks in [what TJ adds](#76-what-tjentic-adds). Nothing in the system needs it |
| 3 | The agent writes TJentic's code. That code is never evidence of what Tommy knows |
| 4 | `learn` loads when code the agent is about to write uses a concept, or when Tommy asks |
| 5 | `tutor` loads at the end of a piece of work, when a review is due, or when Tommy asks |
| 6 | `learn` asks the tool which concepts need introducing, then records that he met them |
| 7 | `tutor` opens a question, then records the judged answer |
| 8 | The tool derives every status and due date by replaying the evidence through FSRS |
| 9 | Each language publisher owns its `standards/guide/concepts.toml` and `teaching.md` |
| 10 | Each command that writes makes one commit in Tommy's private record repository |

---

## 1. The problem

The 29 Nov version teaches and quizzes from a map. It was not built for learning from code an agent writes, and running it showed gaps in how it ships.

| Problem | Effect | Fixed by |
| --- | --- | --- |
| Nothing records that Tommy met a concept | An agent either re-teaches it each time or assumes he knows it because it is in the code | The `met` event ([3.3](#33-the-record)) |
| `explain` teaches every unseen prerequisite first | On his empty record, a piece that uses newtypes starts with ten lessons, from `bindings` to `result` | Prerequisites are checked by a question in the warm-up, not taught in the piece ([7.1](#71-the-procedure)) |
| `next` follows the map's order, not the code | `quiz` asks about `cargo-basics` while TJentic's code is full of newtypes | Met concepts are checked before new ones ([3.4](#34-status-is-derived)) |
| The skills are pinned but the tool floats | Skills at the marketplace's pin run the tool from the publisher's `main` | The tool ships beside the skills ([4.3](#43-how-a-skill-runs-the-tool)) |
| The tool's libraries float | `uv tool` has no `--locked`, so each machine resolves `fsrs>=6.3.4` afresh. py-fsrs 6.3.2 changed a schedule ("Fix same-day Hard stability floor") | Constraints, pinned parameters and a golden replay ([3.5](#35-surviving-library-and-format-changes)) |
| A concept can't be removed from a map | Its evidence silently drops out of `next` and `due` | `[[retired]]` ([3.2](#32-how-a-map-versions)) |
| A map field the tool doesn't know breaks every learner | The tool reads maps with unknown fields forbidden, and learners read the publisher's `main` | Tolerant reading and a `format` number ([3.2](#32-how-a-map-versions)) |
| The C++ entries have no way in | The `imported` event exists, but no command writes it | `learning import` ([9.2](#92-the-c-entries)) |
| The Rust map lacks what TJentic's first steps use | `TryFrom`, serde wire types, `pub(crate)`, `tests/it` and closures can't be recorded | Build step 1 ([11](#11-build-steps)) |

Two shortcuts look cheaper and fail:

- **Let the agent remember what it explained.** Agent memory stays on one machine and one client, unreviewed, so a Codex session tomorrow disagrees with a Claude session today.
- **Count merged code as knowledge.** The agent wrote it. TJ Agents' C++ rule said it first: "Code that *uses* X is not proof I *know* X — it may have been written in delivery mode, or copied."

---

## 2. What exists today

Observed on 30 Nov 2026.

| Part | State | How it was checked |
| --- | --- | --- |
| `learning` tool | Nine commands in `packages/learning/`: about 2,200 lines with 1,700 lines of tests | 130 tests pass at `f348edc`; CI is green on Linux and Windows |
| Skills | `learning:explain` teaches and writes nothing. `learning:quiz` asks, judges and records | `plugins/learning/` at `f348edc`, which the marketplace pins |
| Rust map | 24 concepts, 55 checks, seven areas, and a teaching guide that bridges from C++ and C# | rust-standards at `263f041` |
| Tommy's record | His private `learning` repository holds `rust.toml` with its header and no events, and a verify workflow pinned to `ef83cf5` | Read through `gh` |
| A dry run | `learning next rust` printed `cargo-basics`, its two checks and the teaching guide | Run through `uvx` |
| TJentic's selection | TJentic selects `learning@tjentic` | [tjentic#36](https://github.com/tjentic/tjentic/pull/36), merged 30 Nov |
| "TJentic's current quiz" | Not in TJentic. It was personal-standards' `explain-and-quiz` with `learning_progress.py`, which kept `learning-progress.local.md` Git-excluded in one checkout. [personal-standards#6](https://github.com/tjentic/personal-standards/pull/6) replaced it with `learning:quiz` on 29 Nov. No such file exists under `~/projects` on Tommy's Linux machine, so it has nothing to carry over | TJentic `main` searched; personal-standards `42df0b2` and `9bcb6a7` |
| Legacy material | TJ Agents' learning repository and the learning skills of its C++ and .NET repositories | [Legacy material](#9-legacy-material) |

---

## 3. Data formats

### 3.1 The concept map

The map stays the TOML file each language publisher holds at `standards/guide/concepts.toml`, with the fields [Add a language](../../add-a-language/README.md) lists (agreed 29 Nov). It is hand-written and reviewed, so it needs comments and clean diffs, which TOML has and JSON lacks. Two additions are proposed:

```toml
format = 1                       # absent means 1
subject = "rust"
teaching = "standards/guide/teaching.md"

[[concept]]
id = "newtypes"
title = "Newtypes that enforce an invariant"
area = "types"
requires = ["structs", "modules", "result"]
checks = [
  { id = "private-field", text = "The field is private, so the only way in is the constructor" },
  { id = "fallible-new", text = "new returns Result, so an invalid value can never exist" },
  { id = "parse-dont-validate", text = "Callers receive the checked type instead of re-validating a raw value" },
]
questions = ["Why give Email a private String field and `fn new(s) -> Result<Email, EmailError>`?"]

[[retired]]                      # an example: no concept has been retired yet
id = "ownership-basics"
reason = "Split into move and drop"
```

### 3.2 How a map versions

| Rule | Why |
| --- | --- |
| A concept's `id` is permanent: never renamed and never reused. Its title, approach, checks and questions may change | The record cites ids. A title is for people, so fixing it costs nothing |
| A map's version is its Git commit. Every event that names a concept records the `map_commit` it was made against, now including `met` and `self-report` | `learning verify` checks each event against the map it saw, as it already does for questions |
| Removing a concept moves its id to `[[retired]]`. `learning check --previous OLD.toml` fails when an id in the old map is neither present nor retired | The record still verifies, and a publisher can't drop a learner's evidence by accident |
| Evidence on a retired concept stays in `learning show` under "retired" and drives nothing. It does not pass to the concepts that replaced it | An answer about one concept is not evidence about another |
| `learning check`, which runs in the publisher's CI, refuses unknown fields. The learner's commands ignore unknown fields | A publisher can't merge a typo, and a learner's pinned tool keeps working when a map gains an optional field first |
| A map's `format` goes up only for a change an older tool would misread. A tool refuses a map whose format is newer than it knows, and says to update the plugin | An old tool fails loudly instead of teaching from a misread map |

Tolerant reading only helps a tool that has it, and today's tool rejects unknown fields. So a publisher adopts a new field, `format` and `[[retired]]` included, only once the marketplace pins a learning commit that reads it, which is [build step 5](#11-build-steps) or later, and its own CI's pinned commit checks it. Renaming an id was considered and rejected: it would need an alias table in every record, and a stable slug never needs one.

### 3.3 The record

The record stays one append-only TOML event log per subject in Tommy's private repository (agreed 29 Nov). It gains the `met` event.

A record has no format number. A header added later would change earlier text, which `learning verify` forbids, and a format marker in the log would be skipped by the very tools it should stop. It doesn't need one: a record holds only facts, so it changes only by adding event kinds and fields. A change in what an existing kind means is made as a new kind, never by changing the old one, and a change in how facts are interpreted goes into the tool, which re-derives everything.

```toml
subject = "rust"
map = "tjentic/rust-standards:standards/guide/concepts.toml"

[[event]]
kind = "met"
concept = "newtypes"
at = 2026-12-01T10:42:00Z
map_commit = "263f0415132214dea3b9444e835e6e10d102e045"
where = "tjentic/tjentic@feature/lanes:tj/src/domain/client.rs"

[[event]]
kind = "asked"
id = 1
concept = "newtypes"
at = 2026-12-01T11:30:05Z
question = "Model::new returns Result<Model, ModelError>. Why not check the string where a Model is used?"
source = "context"
from = "tjentic/tjentic"
map_commit = "263f0415132214dea3b9444e835e6e10d102e045"

[[event]]
kind = "answered"
asked = 1
at = 2026-12-01T11:32:40Z
answer = "Then every caller re-checks it. With new returning Result you can't build a bad Model, and the field is private so nobody gets round it."
met = ["private-field", "fallible-new", "parse-dont-validate"]
missed = []
hinted = false
verdict = "good"
judged_by = "claude-opus-5-5"
```

| Event kind | Means | Evidence | Written by |
| --- | --- | --- | --- |
| `met` | An agent introduced the concept, in a lesson or where it first appeared in code. `where` names the repository, ref and path, and is kept only for a public repository ([4.2](#42-finding-the-record-on-any-machine)) | No | `learning met`, from `learn`. New |
| `asked` | A question opened, from the bank or from real work. A contextual one now names the public repository it came `from` | No | `learning ask`, from `tutor` |
| `answered` | His answer, the judged checks and the verdict the tool computed | Yes | `learning record`, from `tutor` |
| `skipped` | A question declined | No | `learning record --skipped` |
| `self-report` | He says he is struggling. Its verdict is always `again`. It now records `map_commit` | Yes | `learning struggling` |
| `imported` | Evidence carried over from an earlier record, with its source and the stability the import rule gave it | Yes | `learning import`. New command |

A concept is met once. A second `learning met` for it prints when it was met and writes nothing, because exposure is a fact, not a count, and a log of repeats would bury the answers.

### 3.4 Status is derived

Status and schedule are never stored (agreed 29 Nov). The tool replays the events, so no edit can set a status that no answer supports. `met` is the one new status.

| Status | Rule |
| --- | --- |
| `unseen` | No event names the concept |
| `met` | A `met` event and no evidence. New |
| `shaky` | Evidence, but not fluent |
| `fluent` | The latest verdict is `good` and FSRS stability is at least 21 days |

```mermaid
stateDiagram-v2
    [*] --> unseen
    unseen --> met: learn introduces it
    unseen --> shaky: an answer or a self-report
    met --> shaky: an answer or a self-report
    unseen --> fluent: an import as good
    shaky --> fluent: latest good, stability 21 days or more
    fluent --> shaky: a later answer below good, or struggling
```

A concept unlocks when each prerequisite's latest verdict is `good` (agreed 29 Nov). `learning next` picks the first of these that exists:

1. The open question.
2. The most overdue review.
3. The first unlocked `met` concept in map order. New: it checks what he met in real work.
4. The first unlocked `unseen` concept in map order that a `met` concept needs, directly or through others. New: it clears the way to what he met.
5. The first unlocked `unseen` concept in map order.

Steps 3 and 4 make the warm-up about TJentic's code: on his empty record, once a piece has introduced `newtypes`, the warm-up works through `bindings`, `move` and the rest of what `newtypes` needs, in order, before anything the code hasn't touched.

### 3.5 Surviving library and format changes

| Change | What keeps the record correct |
| --- | --- |
| A py-fsrs upgrade | No status or schedule is stored, so an upgrade re-derives every one. The tool passes FSRS-6's 21 parameters, retention 0.9, whole days and no fuzzing explicitly, so a new default can't move a date. A golden replay test fails when any due date changes. Exported constraints give every machine the same py-fsrs |
| A port to another library or language | It must replay the same golden fixture to the same due days with the same parameters. The fsrs crate supports FSRS-6 as well as FSRS-7 |
| An imported concept | The one stored number is an import's stability, set once by the import rule ([9.2](#92-the-c-entries)). It is the import's claim about legacy evidence, so it stays fixed when parameters change; the next review re-derives from there |
| A new event kind or field in a record | Additive. From build step 5, the learner's commands skip an unknown event kind or field with a warning naming it, so a tool one pin behind still reads a newer record. `learning verify` stays strict |
| A new field in a map | Ignored by learner commands from build step 5; a map's `format` goes up for anything an older tool would misread |
| Anything else | History is never rewritten: `learning verify` fails a commit that changes earlier text (agreed 29 Nov) |

---

## 4. Where each part lives

### 4.1 Placement

| Part | Lives in | State | Why |
| --- | --- | --- | --- |
| `learn` and `tutor` | This repository, `plugins/learning/skills/tasks/` | Renamed from `explain` and `quiz`. Proposed | The teaching method is the same for every language. Each needs judgement, so each is a task |
| `learning` tool | This repository, moved from `packages/learning/` to `plugins/learning/tool/` | Proposed | It ships at the same pin as the skills that call it ([4.3](#43-how-a-skill-runs-the-tool)) |
| Concept map and teaching guide | Each language publisher's `standards/guide/` | Agreed 29 Nov | The language owns its terms, prerequisites and comparisons |
| The record | Tommy's private `<login>/learning`, one file per subject | Agreed and built 29 Nov | It follows him across machines and clients, and Git history is the audit trail |
| Session prompts and guards | TJentic | Proposed for TJentic's plan | TJentic's principle: "Standards hold conventions and tasks; TJentic holds the harness" |

### 4.2 Finding the record on any machine

- The tool asks `gh api user` for the login and uses `<login>/learning`. Each subject file names its map, so nothing on the machine names either (agreed 29 Nov). `--record OWNER/REPO` overrides it.
- New: when the active account has no `learning` repository, the tool tries each other github.com account `gh` is signed in to (`gh auth status --json hosts`, then `gh auth token --user`), and says which one it used. An employer account left active doesn't hide his record, and no per-machine setting is needed. It never creates a record: `learning start` is his to run, and the skills say so.
- A new machine needs `gh auth login` and uv, the same two that TJentic's sessions and every publisher's tools already need. The first `learn` or `tutor` in any session, in either client, then reads the same record. Nothing else is set up by hand.
- Two sessions can't overwrite each other: each write carries the file's blob SHA, and on a conflict the tool rebuilds the event from the newer record (agreed 29 Nov).
- New: the tool refuses to write to a record repository that isn't private, naming it. His answers record what he doesn't know yet.
- New: nothing from a private work repository reaches the record. `met --where` and a contextual question's `--from` name the work's repository, and the tool asks GitHub whether it is public. For a private one, such as an employer's, `met` drops `where` and `ask` refuses a contextual question, so `tutor` asks the map's own question instead. His answer is his own text, and `tutor` reminds him that it is saved to his record.
- Tommy's repository is named `learning`, exists, and needs no other setup. Its verify workflow pins a learning-standards commit, which must move before the first `met` event is written ([running it](#12-running-it)).

### 4.3 How a skill runs the tool

Recommended: the tool ships beside the skills, and a skill runs it by its path with exported constraints: `uvx --constraints <tool>/constraints.txt --from <tool> learning`, where `<tool>` is `../../../tool` from the skill.

- The tool is then at the same commit as the skills, and py-fsrs at exactly `uv.lock`'s version on every machine.
- The dev plugin already ships `plugins/dev/scripts/conventions.py` and runs it from the installed plugin in both clients, so a plugin's own files are there to run. That precedent is one file with no dependencies; this tool is a package with three, so step 3 starts with a spike (below).
- `uv export` writes `constraints.txt`, and CI fails when it differs from the lock, as the guidance convention asks of a generated copy.
- Publisher and record CI keep `uv tool run --from "git+…@COMMIT#subdirectory=plugins/learning/tool"`. From a terminal, Tommy runs the same with `@main`, which is never older than a session's pin. It resolves py-fsrs afresh, which can change only what it displays: no schedule is stored ([3.5](#35-surviving-library-and-format-changes)).

The spike, before step 3 moves any code, checks the commands on a scratch branch with `CLAUDE_CONFIG_DIR` and `CODEX_HOME` pointed at empty folders:

```sh
uv export --frozen --package learning --no-dev --no-hashes --no-emit-workspace \
  --no-header --no-annotate -o plugins/learning/tool/constraints.txt
# install the marketplace entry at the scratch branch in each client, then from the installed copy:
uvx --constraints "$TOOL/constraints.txt" --from "$TOOL" learning --version
```

Both commands work from a checkout today: run on 30 Nov against `packages/learning`, the export wrote the seven locked packages, py-fsrs 6.3.4 among them, and `uvx` ran the tool with them. The spike passes when, in both clients on Linux and Windows, the installed plugin folder holds `tool/` with its `pyproject.toml`, `src/` and `constraints.txt`, and the command prints the locked py-fsrs version. Codex installs a Git marketplace entry by its subdirectory, so the tool must sit inside `plugins/learning/`; that is why it moves there. If either client can't run it, that client keeps today's command, and the skew it allows goes into TJentic's plan as a gap.

<details>
<summary>Which ways of running the tool were compared?</summary>

| Option | Tool version | Library versions | Decision |
| --- | --- | --- | --- |
| Today: `uvx --from "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning" learning` | The publisher's `main`, whatever the skills' pin | Resolved afresh on each machine | Replace |
| The tool beside the skills, run by its path with constraints | The same commit as the skills | Exactly `uv.lock`'s | Recommended |
| Publish to PyPI and name the version in each skill | A version written in skill text | Pinned | Rejected: a pin moved by hand |

</details>

### 4.4 Who selects the plugin

- Learning is personal: it teaches one person from his record.
- TJentic selects `learning@tjentic` in its shared settings ([tjentic#36](https://github.com/tjentic/tjentic/pull/36)). Another contributor gets two skills that find no record and say so, and nothing else.
- TJentic's vision gives personal plugins a home in the clone's `.git/tjentic/config.toml`, which TJ will read from its core step 2a. Plain clients never read it.
- Recommended: keep the shared selection now, and move it to the personal layer once TJ reads it. Tommy decides ([open questions](#15-open-questions)).

---

## 5. The tool

### 5.1 Its language

Recommended: keep Python on py-fsrs. It exists with 130 passing tests, `uvx` runs it on Linux and Windows with no install, and TJentic's core rebuild keeps Python in publishers' scripts. A Rust port is a good study project for later, written by Tommy, not a reason to delay tomorrow.

<details>
<summary>Which languages were compared?</summary>

| Option | For | Against | Decision |
| --- | --- | --- | --- |
| Python on py-fsrs, as built | Exists with 130 passing tests on Linux and Windows. `uvx` runs it with no install. TJentic's core rebuild keeps Python in publishers' scripts. py-fsrs is the most depended-on maintained scheduler in Python | Tommy is learning Rust, not Python | Recommended |
| Rust on the fsrs crate, ported now | TJentic's language, and the crate Anki uses | Rewrites a working tool before he knows the concepts it needs. Every machine needs a release binary or a Rust toolchain, since `cargo install` compiles ndarray and rayon. Nothing would work tomorrow | Rejected |
| Rust, later, written by Tommy as a study project | Small, specified by its commands and the golden replay, and checkable | Needs the error-handling, traits and modules areas first | [Open question](#15-open-questions) |
| Inside TJ, as `tj learn` | TJ is Rust | Breaks "it works without TJentic" | Rejected |

</details>

### 5.2 Spaced-repetition libraries

Recommended: **py-fsrs** for the tool, and the **fsrs crate** for any Rust port.

- Only FSRS has maintained implementations in either language. FSRS models each concept's stability in days, which the `fluent` rule uses directly; SM-2 keeps only an ease factor and an interval.
- py-fsrs is the most depended-on maintained candidate in Python, with a release the day before the survey.
- The fsrs crate is the most depended-on maintained crate, and Anki builds on it. rs-fsrs, the lighter port, has had no release in two years.
- Both follow the dependency-selection conventions: maintained, with a recent release and recent commits, then the most dependents.

Surveyed on 30 Nov 2026 with the PyPI JSON API, pypistats, the crates.io API (versions and `reverse_dependencies`), the GitHub API (commits, releases and licence) and GitHub's dependency graph pages. Dependents are GitHub's repositories / packages, then crates.io's reverse dependencies for a crate.

<details>
<summary>Python candidates</summary>

| Candidate | Algorithm | Latest release | Last commit | Dependents | Licence | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **[fsrs](https://github.com/open-spaced-repetition/py-fsrs)** (py-fsrs) | FSRS-6 | 6.3.4, 29 Nov 2026 | 29 Nov 2026 | 157 / 21 | MIT | 418,680 downloads last month. Depends only on typing-extensions, ships `py.typed`. Kept |
| [fsrs-rs-python](https://github.com/open-spaced-repetition/fsrs-rs-python) | FSRS, bindings to the crate | 0.9.3, 31 Aug 2026 | 25 Nov 2026 | 3 / 0 | None declared | No licence on PyPI or GitHub, so it can't be used |
| [sm-2](https://github.com/open-spaced-repetition/sm-2) | SM-2 | 0.3.0, 7 Dec 2024 | 9 Aug 2025 | 3 / 0 | MIT | No release in two years |
| [anki-sm-2](https://github.com/open-spaced-repetition/anki-sm-2) | Anki's SM-2 | 0.2.0, 7 Dec 2024 | 13 Dec 2024 | 2 / 0 | AGPL-3.0 | Dormant |
| [supermemo2](https://github.com/alankan886/SuperMemo2) | SM-2 | 3.0.1, 23 Jun 2024 | Archived | 0 / 0 | MIT | Archived |
| [simple-spaced-repetition](https://github.com/vlopezferrando/simple-spaced-repetition) | SM-2 variant | 0.2.0, 10 Jan 2024 | 2 Oct 2024 | 0 / 0 | MIT | Dormant |
| [ebisu](https://github.com/fasiha/ebisu) | Bayesian | 2.2.0, 1 Sep 2024 | 1 Sep 2024 | 21 / 1 | Unlicense | Needs numpy and scipy. Dormant |

</details>

<details>
<summary>Rust candidates</summary>

| Candidate | Algorithm | Latest release | Last commit | Dependents | Licence | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **[fsrs](https://github.com/open-spaced-repetition/fsrs-rs)** (fsrs-rs) | FSRS-6 and FSRS-7 | 7.0.0, 10 Nov 2026 | 30 Nov 2026 | 221 / 8; 7 | BSD-3-Clause | Anki's `Cargo.toml` depends on it (6.6.2). `next_states` schedules, and `memory_state` rebuilds a state from a review history. Pulls in ndarray and rayon for its optimizer. The choice for a port |
| [rs-fsrs](https://github.com/open-spaced-repetition/rs-fsrs) | FSRS | 1.2.1, 28 Oct 2024 | 23 Jun 2026, dependency bumps only | 22 / 4; 3 | MIT on GitHub, "non-standard" on crates.io | No release in two years; its last feature (4 Jan 2026) is unreleased |
| [fsrsrs](https://crates.io/crates/fsrsrs) | FSRS | 1.1.0, 5 Jan 2025 | No repository listed | 0 | Non-standard | No source repository |
| [sm-2](https://github.com/open-spaced-repetition/sm-2-rs) | SM-2 | 0.2.0, 18 Aug 2025 | 18 Aug 2025 | 0 / 0; 0 | MIT | Dormant |
| [srs-sm2](https://github.com/suradet-ps/srs-sm2) | SM-2 | 0.1.1, 21 Jul 2026 | 9 Oct 2026 | 1 / 0; 0 | MIT or Apache-2.0 | One author, no dependents |
| [spaced-repetition](https://github.com/ISibboI/spaced-repetition-rs) | Its own | 1.1.0, 16 Apr 2022 | 16 Apr 2022 | 0 | BSD-2-Clause | Dormant |
| [sra](https://github.com/k0ur0x/sra) | SM-2 | 0.1.0, 23 Aug 2021 | 4 Feb 2022 | 0 | MIT or Apache-2.0 | Dormant |

</details>

### 5.3 Commands

Every command is deterministic. The agent supplies only judgement: concept ids, a contextual question's text, Tommy's answer, which checks it met, whether a hint was given, the judge's model id and where a concept was met. The tool decides everything else. All output is JSON with `--json`, which now carries `"format": 1`, because TJ will read it.

| Command | Reads | Writes | State |
| --- | --- | --- | --- |
| `learning start SUBJECT OWNER/REPO[:PATH]` | The map | `<subject>.toml` with its header. Refuses a public record repository | Kept; the refusal is new |
| `learning next SUBJECT` | Map and record | Nothing | Kept; met concepts and what they need come before new ones ([3.4](#34-status-is-derived)) |
| `learning gaps SUBJECT CONCEPT...` | Map and record | Nothing. One action for each concept a piece of work uses, and the warm-up list (below) | New |
| `learning met SUBJECT CONCEPT [--where OWNER/REPO@REF:PATH]` | Map, record and the work repository's visibility | One `met` event, or nothing when already met. Refuses an unknown id, naming it | New |
| `learning ask SUBJECT [--concept ID --question TEXT --from OWNER/REPO]` | Map, record and the work repository's visibility | An `asked` event. Refuses while a question is open, and refuses a contextual question from a private work repository | Kept; `--from` is new |
| `learning record SUBJECT ASK-ID --answer TEXT --met IDS --missed IDS [--hinted] --judge MODEL` | The map at the question's commit, and the record | An `answered` event with the computed verdict | Kept |
| `learning record SUBJECT ASK-ID --skipped` | The record | A `skipped` event | Kept |
| `learning struggling SUBJECT CONCEPT` | Map and record | A `self-report` event, now with `map_commit` | Kept |
| `learning due [SUBJECT] [--limit N]` | Maps, records and the record's latest verify run | Nothing. Open questions, then due reviews within the daily budget (10). Now also says when the record's latest verify run failed, so a failure shows in his next session, not only in a GitHub email | Kept |
| `learning show SUBJECT [CONCEPT] [--areas]` | Map and record | Nothing. Now shows `met` and retired concepts | Kept |
| `learning import SUBJECT FILE` | Map, record and a reviewed import file | One `imported` event per mapped concept, all in one write, so an import lands whole or not at all. Refuses a source already imported and a concept that has evidence, before writing anything | New |
| `learning check MAP.toml [--root DIR] [--previous OLD.toml]` | A local map | Nothing | Kept; `--previous` is new |
| `learning verify [--directory DIR]` | The record and each cited map | Nothing. Now also checks `met`, `self-report` and `imported` ids | Kept |
| `learning --version` | Nothing | Nothing. Prints the tool's version and the py-fsrs version it runs | New |

With `LEARNING_READ_ONLY=1` in its environment, every command that writes refuses and says why, and the reading commands work. TJ sets it for agents' shells ([7.6](#76-what-tjentic-adds)).

`gaps` gives each concept it is given the first action that applies:

1. `review` when a review is due, whatever its status.
2. `introduce` when unseen.
3. `remind` when met or shaky.
4. `none` when fluent.

Their prerequisites are not taught in the piece. Those without a `good` answer are listed once, in map order, as the warm-up, which `tutor` works through by `next` ([7.1](#71-the-procedure)). When more than three concepts say `introduce`, `gaps` adds a note to split the piece. An id the map lacks is reported, and the rest are still listed. With `--json`, each line is an object.

```text
$ learning gaps rust enums result unit-tests     # on his empty record
introduce  enums
introduce  result
introduce  unit-tests
warm-up    cargo-basics bindings move drop borrowing structs modules match option
```

---

## 6. The skills

| | `learn` | `tutor` |
| --- | --- | --- |
| Replaces | `explain` | `quiz` |
| Use when | Tommy asks to learn something; code the agent is about to write, or has just written, uses a concept; before handing him a piece to write | He asks to be quizzed; a build step finished; a review is due; he says he is struggling |
| The agent judges | Which map concepts the code uses; how to bridge from C++ and C#, as the teaching guide directs; whether a concept the code uses is missing from the map | The wording and concept of a contextual question; whether each check is met in his words; whether a hint was given |
| It hands the tool | `gaps` and `show` to read; `met` after introducing a concept | `next`, `ask`, `record`, `struggling` and `due` |
| It never | Records evidence, says a concept is learned, puts teaching into code comments, or stops a piece to teach a prerequisite he didn't ask about | Records an answer he didn't give, passes a verdict, or treats code as an answer |

The rename uses the names TJentic's plan decided on 29 Nov. `learn` now writes a `met` event, so "explain" no longer describes it.

Four working rules carry over from TJ Agents' C++ and .NET `learning` skills, which said the same thing in both: teach in chat, not in the code; once a pattern is taught, repeating it is the agent's boilerplate; give the specification with every piece handed to Tommy; and ask "you write it, or me?" when a piece could be his.

---

## 7. Teaching during implementation

### 7.1 The procedure

An agent writes TJentic's Rust, and Tommy learns from it as it is written. The unit is a *piece*: what the agent writes between two check-ins with him, such as the `Lane` enum and its tests. A core step such as 2a is several pieces.

```mermaid
sequenceDiagram
    autonumber
    actor T as Tommy
    participant A as Agent
    participant L as learning tool
    participant R as Record repository
    T->>A: Build the next piece, Lane and its tests
    A->>L: gaps for enums, result and unit-tests
    L-->>A: introduce all three, and a warm-up list
    A->>T: Introduces the three with the Lane code it is about to write
    A->>L: met for each, and where it appears
    L->>R: Appends met, which is not evidence
    A->>A: Writes and checks the code
    A->>T: Walks through the diff, concept by concept
    A->>T: Offers one question about Lane, or Skip
    T->>A: Takes the question
    A->>L: ask, with the question
    L->>R: Appends asked
    A->>T: Asks it
    T->>A: Answers in his own words
    A->>L: record, with the judged checks
    L->>R: Appends answered with the computed verdict
    L-->>A: The new status and next review date
    A->>T: Tells him both
```

- **Before code.** The agent names the concepts the piece uses, by map id, and runs `learning gaps`. A concept that isn't in the map is explained anyway and named as missing from the map. It isn't recorded: `met` refuses an id the map lacks.
- **Only what the code uses.** Each `introduce` concept is taught where it first appears, with the code being written as the example, before that code is shown as done, bridging from C++ and C# as the teaching guide directs. Each `remind` concept gets one sentence. After teaching, `learn` runs `learning met` with where the concept appeared.
- **Prerequisites wait for the warm-up.** The piece doesn't stop to teach `structs` or `option`. On his empty record, `next` then puts what the met concepts need first, so the next warm-up asks about `cargo-basics`, `bindings` and onwards. A `good` answer clears one in a minute; an `again` answer makes `learn` teach it there. This replaces the old `explain` rule of teaching every unseen prerequisite before the concept, which on his empty record would mean ten lessons before the first line of `Lane`.
- **Pace.** At most three concepts say `introduce` in one piece; `gaps` notes a fourth, and the agent splits the piece. The teaching guide's rule holds: an explanation short enough that he can answer a question about it straight away.
- **At the end of the piece.** The agent walks through the diff concept by concept, quoting the code as the language's code-excerpts convention says, then hands over to `tutor`.
- **Subagents don't teach.** Only the conversation Tommy talks to teaches and records. A subagent that writes code lists the concepts its change used in its result, and the parent introduces them. It never runs `met`, `ask` or `record`.

### 7.2 When `tutor` checks him

| Moment | What happens | Why |
| --- | --- | --- |
| The end of each piece | One contextual question about a concept the piece introduced, with Skip offered | Fresh, about his own project's code, and one question doesn't stall the build |
| The start of a session | The warm-up: due reviews, then what `next` offers, within the daily budget, if he agrees | FSRS timing; a dropped question resurfaces first; what he met is checked before new material |
| Before he writes a piece himself | `gaps` on the piece's concepts: `introduce` ones are taught, `review` ones asked, and the warm-up list asked first | TJ Agents' rule: teach the gaps before the handoff, "not after I'm staring at a blank function" |
| When he asks, or says he is struggling | A question, or a `self-report` | His call |

Never in the middle of a piece: a question waits for the piece's end.

### 7.3 Code an agent wrote is never evidence

| Guard | Enforced by |
| --- | --- |
| No command accepts code, a commit, a pull request or a finished task as evidence | The tool: no such input exists |
| `met` sets status `met` and nothing else: no stability, no due date | The tool, with tests |
| `record` takes his answer text and the judged checks; the tool computes the verdict and refuses one supplied | The tool (agreed 29 Nov) |
| The answer is his own words | The skill's rule without TJ. With TJ, the answer is his turns as TJ received them, and an agent's shell can't write (L4, [7.6](#76-what-tjentic-adds)) |
| The record is only appended to | `learning verify` in the record's CI (agreed 29 Nov) |

Code Tommy writes himself is not evidence either in this version: a question about it is, because his answer is his words. [Open question](#15-open-questions).

### 7.4 Who writes the code

Tommy's plan for TJentic is that an agent writes the core and he learns from it: TJ Agents called this delivery mode. Study mode, where he writes a piece himself, stays available whenever he says so, and `learn` offers it with the specification when a piece is small and its concepts are met. The default split is his to set.

### 7.5 In each client, with and without TJ

| | Claude Code without TJ | Codex without TJ | Either, with TJ |
| --- | --- | --- | --- |
| The plugin loads | From the project's `.claude/settings.json` | From `.codex/config.toml` | TJ loads the marketplace's pin and reloads it when the pin moves |
| A concept is introduced where it first appears | The agent follows `learn`, whose description names writing code in a project that selects learning | The same | Also L1 and L2: his statuses are in context from the start, and later each Rust diff names the concepts he hasn't met |
| `tutor` at the end of a piece | `tutor` offers the question and Skip through Claude's question picker | The same choice in chat | Also L3: TJ offers the debrief when a pull request is marked ready |
| Reviews due | When he asks, or the agent offers at session start | The same | Also L6: `tj status` shows reviews due |
| The answer is his | The skill's rule | The skill's rule | Also L4 |
| Subagents | The skill's rule | The skill's rule | Also L5 |

Without TJ, teaching during implementation depends on the agent following `learn`. That is the gap TJentic's principle names: a mistake TJ could prevent is TJ's to prevent.

### 7.6 What TJentic adds

These are acceptance cases for TJentic's plan, in the steps that build each control point. TJ reads the record only through `learning … --json`; it never keeps learning state of its own.

With TJ, writes move out of the agent's shell. TJ launches each agent shell with `LEARNING_READ_ONLY=1`, and gives the conversation Tommy talks to a learning tool of TJ's own, with `met`, `ask` and `record` actions, that runs `learning` itself. For `record`, the agent supplies the question's id, the checks it judged met and missed, and whether it hinted. TJ supplies the answer: Tommy's turns since the `ask`, exactly as TJ received them. Nothing is compared or normalised, because the agent never handles the text. A delegated child gets no learning tool. The variable guards against an agent's mistake, not an agent working round it, and every write is still a commit he can read.

| Case | Passes when |
| --- | --- |
| L1. Statuses in context | In a project that selects learning, the first model request of a fresh `tj claude` and `tj codex` session holds his statuses for the project's subjects. A project that doesn't select learning gets none |
| L2. Unmet concepts in a diff | After a turn that changes `.rs` files, the next turn's context names each concept in the change that his record shows as unseen. The concept detector is Rust in rust-standards, because a checker is written in the language it checks. Later than L1 |
| L3. A debrief at the end of a piece | Marking a pull request ready in a learning project offers one `tutor` debrief, once per pull request, not once per push |
| L4. The answer is his | In `tj claude` and `tj codex`: after `ask`, the recorded `answer` equals his typed turns since then, byte for byte, even when the agent paraphrases them in its call. `learning record` run from the agent's shell is refused. A picker choice with no typed text records nothing, and the agent asks him to answer in his own words. Choosing Skip in the picker records `skipped` |
| L5. Subagents don't record | A child TJ delegates has no learning tool, and `learning met` from its shell is refused by the read-only variable. Its result lists the concepts its change used, and the parent's `gaps` call names them |
| L6. Reviews in status | `tj status` shows how many reviews are due today, and when the record's latest verify run failed |

---

## 8. Tomorrow morning

Nothing in this design needs to be built first. Checked on 30 Nov:

- TJentic selects `learning@tjentic` ([tjentic#36](https://github.com/tjentic/tjentic/pull/36)), and the marketplace pins it at `f348edc`, which has `explain` and `quiz`.
- His record repository exists with `rust.toml` started from rust-standards and no events.
- `learning next rust` runs through uvx and prints `cargo-basics`.
- uv and a signed-in gh are on his Linux machine.

In the first session:

1. Start the session in the TJentic worktree as usual, with `tj claude` or `tj codex`. In Claude, typing `/learning:` lists `learning:explain` and `learning:quiz`; in Codex they are in the skill picker.
2. **Warm up, about ten minutes.** Type: *Quiz me on Rust with learning:quiz.* Answer in your own words. A `good` answer unlocks the next concept, so what you already know passes quickly (agreed 29 Nov: no placement test). `cargo-basics`, `bindings` and `diagnostics` come first, which is close to what core step 2a needs underneath.
3. **Before the agent writes each piece**, type: *Write this step in small pieces. Before each piece, use learning:explain to teach me only the Rust concepts that piece's code uses and my record shows as unseen or shaky, at most three, with the code you're about to write as the example and bridging from C++ and C#. Don't teach their prerequisites; the quiz warm-up covers those. Teach in chat, not in code comments. List any concept the map doesn't have.*
4. **When the compiler rejects something,** ask the agent to read the error with you before fixing it. The teaching guide starts from the compiler.
5. **After each piece,** type: *Debrief me with learning:quiz: one question about a concept this piece used.*
6. **At the end of the day,** ask for `learning show rust --areas`, and `learning due` to see what comes back tomorrow.

What doesn't work yet:

- `explain` says to teach every unseen prerequisite first. The prompt in step 3 overrides that; without it, the first piece starts with about ten lessons.
- Nothing records that he met a concept, so an agent may explain it again. Say so and move on; only answers count.
- `quiz` follows the map's order, not TJentic's code. Ask for a debrief on a named concept instead.
- Concepts core step 2a uses but the map lacks, such as `TryFrom` and serde wire types, can be explained but not quizzed until [build step 1](#11-build-steps).

---

## 9. Legacy material

### 9.1 What carries over

| Legacy item | Decision | Why |
| --- | --- | --- |
| [learning:teaching](https://github.com/tj-agents/learning/blob/22d3ea2b9265ad7b9dd2b11070a38574c819af46/.agents/learning/policy/teaching/SKILL.md): guided delivery and study modes | Carried into `learn` ([7.4](#74-who-writes-the-code)) | Its rule holds: "A delivery-mode explanation is a study lead, not proof of understanding" |
| Its `learning/checkpoint.md` | Retired (agreed 29 Nov) | `met` events and open questions replace it |
| [learning:guide](https://github.com/tj-agents/learning/blob/22d3ea2b9265ad7b9dd2b11070a38574c819af46/.agents/learning/convention/guide/SKILL.md) and `guide-build` | Retired (agreed 29 Nov) | They track no knowledge, and no project needs a guide |
| [cpp:knowledge](https://github.com/tj-agents/cpp/blob/5b116c470c951760f668825814cef0a5df11d763/.agents/base/knowledge/knowledge/SKILL.md) and [win32:knowledge](https://github.com/tj-agents/cpp/blob/5b116c470c951760f668825814cef0a5df11d763/.agents/win32/knowledge/knowledge/SKILL.md) | Imported once cpp-standards has a map ([9.2](#92-the-c-entries)) | The only legacy progress ever filled in |
| [cpp:direction](https://github.com/tj-agents/cpp/blob/5b116c470c951760f668825814cef0a5df11d763/.agents/base/knowledge/direction/SKILL.md): the goal and an eight-area tooling tree | The C++ map's `areas` and its teaching guide's "The learner" section | A map's areas are its skill tree |
| [cpp:learning](https://github.com/tj-agents/cpp/blob/5b116c470c951760f668825814cef0a5df11d763/.agents/base/knowledge/learning/SKILL.md) | Generic rules into `learn` ([6](#6-the-skills)). The Cherno's vocabulary and brace initialisation into the C++ teaching guide | Each rule goes to the owner of its subject |
| .NET's `direction`, `knowledge` and `learning` (tj-agents/dotnet at `8aadd89`, private) | Nothing to import: its knowledge was "not placed yet", and its rules match the C++ ones | Its rule that Tommy is .NET-fluent by default means a future .NET map starts with `tutor`, as Rust does |
| personal-standards' explain-and-quiz | Already replaced by `quiz` on 29 Nov; no progress file exists to import | [What exists today](#2-what-exists-today) |
| Rust and Python legacy knowledge | Nothing recorded (agreed 29 Nov) | Their trees became map areas |

### 9.2 The C++ entries

The "about 100 C++ entries" are TJ Agents' `cpp:knowledge`, at the link above:

| Section | Entries |
| --- | --- |
| Comfortable with | 49 bullets naming about 97 items, from translation units to `std::expected` |
| Seen but shaky | 8, such as the move assignment operator and ref-qualified member functions |
| Not yet covered | 10 language items and 5 systems foundations |

`win32:knowledge` adds nothing known: "Comfortable with" is empty, and 41 items are not yet covered.

They carry over once cpp-standards, created on 30 Nov with conventions but no map, writes `standards/guide/concepts.toml` (agreed 29 Nov: wait for the map).

1. The "not yet covered" items and the 41 Win32 items seed the C++ and `win32` maps' concept lists. They import nothing: `unseen` is the default.
2. An agent drafts `imports/cpp.toml` in the record repository, mapping each legacy bullet to map ids and a verdict: `good` for comfortable, `hard` for shaky. Bullets the map lacks are listed as unmapped.
3. Tommy reviews that file as a pull request in his record repository and strikes anything he no longer stands behind. The legacy list was his own record, but this is its first review.
4. `learning import cpp imports/cpp.toml` appends one `imported` event per mapped concept, citing the legacy file at `5b116c4`. The tool seeds the stability: 21 days for `good`, so the concept shows `fluent` and comes back within three weeks; FSRS's first Hard stability for `hard`, so it comes back first. The daily budget spreads the reviews.

```toml
subject = "cpp"
source = "tj-agents/cpp@5b116c470c951760f668825814cef0a5df11d763:.agents/base/knowledge/knowledge/SKILL.md"

[[entry]]
legacy = "Move constructor: T(T&&) noexcept, steal the resource, null out the source"
concepts = ["move-constructor"]
verdict = "good"

[[entry]]
legacy = "Move assignment operator: only touched lightly"
concepts = ["move-assignment"]
verdict = "hard"

[[unmapped]]
legacy = "Moq (mocking), WebApplicationFactory (integration tests)"
reason = "C# testing, not C++"
```

---

## 10. What could go wrong

| Risk | Effect | What is done about it |
| --- | --- | --- |
| Without TJ, the agent forgets to introduce a concept | He meets unexplained code | `learn`'s description names writing code in a learning project; tomorrow's prompts ask for it; L1 and L2 make it TJ's job |
| An agent records progress Tommy didn't make | False statuses | `met` is not evidence; `record` needs his answer and computes the verdict; L4; every event is a commit he can read |
| Teaching slows the build until he turns it off | No learning | One question per step, a budget of 10 reviews a day, Skip always offered, and at most about three new concepts per step |
| The map lacks concepts TJentic uses | Nothing to record | Build step 1 adds those of core step 2a before it starts; later steps add theirs first; `gaps` names unknown ids |
| Due dates differ between machines | Two sessions disagree | Constraints, pinned parameters and the golden replay |
| The skills and the tool drift apart | A skill calls a command the tool lacks | The tool ships beside the skills; `--version` says what runs |
| A publisher adds a map field before learners' tools know it | Every learner's tool fails | Learner commands ignore unknown fields from build step 5, and a publisher adopts a field only once the marketplace pins a tool that reads it; `format` for real breaks |
| A session on the previous pin reads a newer record | It fails on an event kind it doesn't know | From build step 5, learner commands skip an unknown kind with a warning; step 6 merges only once the marketplace pins step 5 |
| A concept is removed from a map | Evidence orphaned | `[[retired]]` and `check --previous` |
| The record's verify pin is behind the tool | His record's CI fails after the first `met` | Build step 6 moves the pin before `met` is released; `due` and `tj status` say when the latest verify run failed |
| Work in a private repository, such as an employer's | Its code or paths reach his record | `where` and contextual questions are kept only for public repositories ([4.2](#42-finding-the-record-on-any-machine)) |
| An import fails partway | Half an import, and a re-run refused | One write for the whole import |
| GitHub or `gh` is unavailable | Nothing can be recorded | The tool fails loudly and writes nothing; the open question resurfaces later (agreed 29 Nov). No offline mode |
| The record repository is made public | His answers are exposed | The tool refuses to write to it |
| TJ reads the JSON output | A change breaks TJ silently | The output carries `"format": 1`; a breaking change bumps it |
| A write is retried | A duplicate event | `met` and `import` write nothing the second time; `record` refuses a closed question |

---

## 11. Build steps

Each step is one pull request that leaves the tests passing, and each reaches learners when the marketplace pin moves. Each step names the cases it must pass.

| # | Repository | Builds | Passes when |
| --- | --- | --- | --- |
| 1 | rust-standards | The concepts core step 2a uses that the map lacks (below) | `learning check` passes in its CI; each new concept has two to four checks and a question; `learning show rust conversions` prints its checks against a scratch record |
| 2 | learning-standards | `explain` and `quiz` renamed to `learn` and `tutor`, with [the procedure](#71-the-procedure) and the end-of-piece debrief | The plugin check passes; fresh Claude and Codex sessions in a scratch repository that selects learning list `learning:learn` and `learning:tutor` and neither old name; `git grep -E 'learning:(explain\|quiz)'` finds nothing; asked "teach me borrowing", Claude loads `learn`; asked to write `Lane` against an empty scratch record, the agent introduces at most three concepts and teaches no prerequisite |
| 3 | learning-standards | The [spike](#43-how-a-skill-runs-the-tool), then the tool moved to `plugins/learning/tool/` with `constraints.txt` and `--version`; the skills run it from beside them | The spike passes in both clients on Linux and Windows; the skill runs the installed plugin's tool, and `learning --version` prints the py-fsrs version in `constraints.txt`; after `uv lock --upgrade-package fsrs`, CI fails until `constraints.txt` is regenerated; no skill contains `git+https` |
| 4 | learning-standards | FSRS-6's parameters passed explicitly, and a golden replay | A checked-in record of 12 answers replays to checked-in stabilities and due dates; changing one parameter fails the test; upgrading py-fsrs in the lock with identical output passes |
| 5 | learning-standards | Tolerant reading, and a map's `format` | `next` and `show` work on a record with an unknown event kind or field and warn naming it, and `verify` fails it; `next` works on a map with an unknown field and `check` fails it; a map with `format = 2` is refused with the plugin update named; a map without `format` reads as 1 |
| 6 | learning-standards and the record repository | The `met` event and status, the new `next` order and `learning met`; the record's verify pin moved. Merged only once the marketplace pins step 5 | `learning met rust newtypes --where tjentic/tjentic@main:src/lib.rs` appends one event; a second call writes nothing and prints the first date; with a private repository in `--where`, the event has no `where`; `show` says `met`; a met concept has no due date; with only `newtypes` met, `next` offers `bindings`, not `cargo-basics`, and offers `newtypes` once its prerequisites are `good`; an unknown id is refused, naming it; `verify` passes at the record's new pin; step 5's tool, as a session on the previous pin runs it, reads a record containing `met`, warns and still answers `next` |
| 7 | learning-standards | `learning gaps` | On an empty record, `gaps rust enums result unit-tests` gives those three `introduce` and lists the nine prerequisites from `cargo-basics` to `option` as the warm-up in map order, with no other `introduce`; a `good` answer on a prerequisite drops it from the warm-up; a fourth unseen concept adds the note to split; a due concept says `review` whether shaky or fluent; an unknown id is reported and the others are still listed |
| 8 | learning-standards | `[[retired]]` and `check --previous` | Removing a concept fails `check --previous`; listing it as retired passes; a record citing it still verifies and `show` lists it as retired; a retired id can't be used again |
| 9 | learning-standards | Record repository checks | `start` and every write refuse a public record repository, naming it, and a private one works; with an active `gh` account that has no record, the tool finds it under another signed-in account and names that account; `ask --from` a private repository refuses a contextual question and a bank question works; with `LEARNING_READ_ONLY=1` every write refuses and every read works; `due` reports a failed latest verify run |
| 10 | learning-standards, cpp-standards and the record repository | `learning import`, once cpp-standards has a map | The reviewed file appends one `imported` event per mapped concept, citing its source, in one commit; a second run writes nothing; a concept with evidence is refused before anything is written; a write that fails on a conflict leaves no `imported` event, and running it again imports everything; `verify` passes |
| 11 | tjentic | L1 to L6 added to the plan's Learning and tutoring section, linking this design | The section's next action points here, and each case sits in the step that builds its control point |

Steps 1 and 2 change no tool code and can land first. Step 3 comes before 4 to 10, and 5 before 6, so that reverting 6 leaves a tool that skips `met`. Step 6 merges only once the marketplace pins a commit with step 5, so no session meets a `met` event with a tool that can't skip it. A person moves the marketplace's pins by hand today ([`2148fd5`](https://github.com/tjentic/marketplace/commit/2148fd510df411e2126d2ef7fbd2500da9c89e54)); TJentic's decision D7 proposes Renovate until TJ opens pin pull requests itself.

The concepts step 1 adds, as a proposal for rust-standards to settle in its own pull request. Three more wait for the core step that first uses them, and each is added before that step starts: `generic-types` for `TypedUuid<Message>` in 2b, `trait-objects` for the first port that needs `dyn`, which the core design doesn't plan, and `extension-traits` for the first `#[ext]` in core, where the core design plans none.

| Proposed id | Title | Area | Requires | Where core step 2a uses it |
| --- | --- | --- | --- | --- |
| `visibility` | `pub`, `pub(crate)` and private items | modules | `modules` | Everything except what `main` and `tests/it` use |
| `integration-tests` | The `tests/it` binary and its modules | testing | `unit-tests`, `modules` | Two-repository selection cases |
| `closures` | Closures and the `Fn` traits | traits | `traits`, `borrowing` | `map_err` on every error |
| `iterators` | Iterator adapters and `collect` | traits | `closures`, `vec-iteration` | Building a `Selection` |
| `conversions` | `From`, `Into`, `TryFrom` and `FromStr` | traits | `traits`, `result` | `Manifest` into `Marketplace` |
| `serde-wire-types` | Deserialising into wire structs at the edge | types | `derive`, `conversions` | The marketplace manifest |
| `collections` | `HashMap`, `BTreeMap` and the entry API | ownership | `vec-iteration`, `option` | The ladder's overrides |

---

## 12. Running it

- **Prerequisites.** uv and a signed-in gh on each machine, Linux or Windows. The record repository, which exists.
- **Environments.** Plain Claude Code, plain Codex, `tj claude` and `tj codex` all load the same plugin from the marketplace. A terminal runs the tool from `main` through `uvx` ([4.3](#43-how-a-skill-runs-the-tool)). Publisher and record CI run the tool at a pinned commit.
- **Order.** As in [build steps](#11-build-steps). Step 6 merges once the marketplace pins step 5, and moves the record repository's verify pin before `met` is released: by Renovate if it is enabled there, otherwise by the step's own pull request to the record repository.
- **Who notices a failure.** A failed verify run in the record repository emails him, as GitHub does for a run his push started, and from step 9 `due` says so in his next session. A failed publisher check blocks that publisher's pull request.
- **Rollback.** Revert the step's pull request and let the marketplace pin follow. Never edit the record to roll back: it keeps every event, and from step 5 the previous tool skips an event kind it doesn't know.

---

## 13. Python design checklist

The [Python design checklist](https://github.com/tjentic/python-standards/blob/583c211b24356017b4750e9fc858f5113a5d4951/plugins/python/skills/conventions/design-checklist/SKILL.md) applies to the tool. The Rust checklist doesn't: this design writes no Rust, and a port would answer it in its own design.

| Decision | Answer |
| --- | --- |
| Distribution | The existing `learning` distribution, a workspace member, moved to `plugins/learning/tool/` |
| Modules | `learning.events` gains `Met`; `learning.progress` gains the met status and the new `next` order; new `learning.gaps` owns the actions for a piece's concepts and its warm-up list; new `learning.imports` owns the import file and its translation into events; `learning.concepts` gains `Retired`, `format` and the comparison with a previous map. No bucket module |
| Public API | The `learning` command, its JSON output and the `LEARNING_READ_ONLY` variable. Nothing is imported by other packages |
| Entry point and I/O | `learning.cli:main` reads the arguments, `LEARNING_READ_ONLY` and the clock once, into its `Environment` and `Workspace.now`; `learning.github` is the only module that runs `gh`; importing a module does no I/O |
| Dependency direction | `concepts` and `events` ← `progress` ← `gaps` ← `commands` ← `cli`; `imports` uses `concepts` and `events`; `store` and `library` reach GitHub only through `github`. No cycle |
| Records and values | Frozen pydantic dataclasses with `extra="forbid"`, as today: `Met` (concept, time, `map_commit`, optional `where`), `Retired` (id, reason), `ImportEntry` (legacy text, ids, verdict), `Gap` (concept, status, action) and `Gaps` (gaps, warm-up ids, unknown ids, whether to split). Each is checked where it is parsed |
| Closed choices | `Status` in `learning.verdict` gains `MET`; `EventKind` gains `MET`; `NextKind` gains `MET` and `PREREQUISITE`, each with its heading on the member; a new `Action` enum (`introduce`, `remind`, `review`, `none`) does the same; the CLI's `Command` gains `MET`, `GAPS` and `IMPORT` |
| Protocols | The existing `GitHub` protocol gains repository visibility, the latest workflow run and the signed-in accounts, and `InMemoryGitHub` implements them. No new protocol: nothing else has two implementations |
| Dispatch | Replay's `singledispatch` gains a `Met` handler, `render`'s gains the new results, and `HANDLERS` gains `met`, `gaps` and `import` |
| Behaviour owner | `ConceptMap.closure(ids)` returns the prerequisites in map order; `Progress.action(now)` gives a concept's action; `ImportFile.events(map, at)` builds the events; `Repository` carries its visibility |
| Open modelling choice | How learner commands read tolerantly. Recommended: a pre-pass over the parsed TOML that drops unknown event kinds and fields with a warning, so the models stay strict and `verify` uses them unchanged. The alternative, a second lenient model per event, doubles every event type |
| Exceptions | Under `LearningError`, each in the module that raises it: `UnknownFormatError` (`concepts`), `PublicRecordError` and `ReadOnlyError` (`store`), `PrivateSourceError` (`commands`), `RemovedConceptError` (`concepts`), and `AlreadyImportedError` and `ImportFileError` (`imports`). A malformed import file's pydantic error is translated with `raise ImportFileError(…) from error`, as `events` and `concepts` already do. Bad command-line input stays argparse's |
| Absence and failure | A concept already met, and a private repository's `where`, are normal outcomes, returned as such; every other failure is raised |
| Reporting | Unchanged: `main` prints one message and exits non-zero |
| Packages compared | No new package. py-fsrs, pydantic and tomlkit stay; [5.2](#52-spaced-repetition-libraries) has the scheduler survey; `uv export` writes the constraints |
| Tests | Each case in [build steps](#11-build-steps), in `tests/` mirroring its module, against `InMemoryGitHub` with the clock passed in, named for the behaviour as `test_progress.py` does: for example `test_met_is_not_evidence`, `test_next_offers_what_a_met_concept_needs_first`, `test_gaps_lists_prerequisites_as_warm_up`, `test_import_writes_once`, `test_replay_matches_the_golden_fixture` and `test_read_only_refuses_every_write`. The golden replay is a checked-in fixture. Both clients' runs in steps 2 and 3 are native checks recorded in the pull request |
| Toolchain | Python 3.12 unchanged. The workspace member path changes, and CI gains the constraints drift check |

---

## 14. Decisions

| Decision | Recommendation | Alternatives considered | Given up | State |
| --- | --- | --- | --- | --- |
| Skill names | `learn` and `tutor`, as TJentic's plan names them | Keep `explain` and `quiz` | One rename across skills and docs | Proposed |
| Recording exposure | A `met` event that is never evidence | Nothing recorded; counting merged code as knowledge | A status that says only "an agent showed him this" | Proposed |
| Teaching a piece | Only the concepts its code uses, at most three, with prerequisites cleared in the warm-up | Teach every unseen prerequisite first, as `explain` does; a placement test | The guarantee that every prerequisite is taught before it is used | Proposed |
| What `next` checks first | Met concepts, then what they need, before anything new | The map's order alone | A strict path through the map | Proposed |
| Map versioning | Permanent ids, `[[retired]]`, tolerant reading and a map `format` | Renaming ids with an alias table | Ever renaming an id | Proposed |
| Record versioning | No format number: new event kinds only, skipped by older tools | A header or a format-marker event | Changing an existing kind's meaning in place | Proposed |
| Surviving library changes | Pinned parameters, constraints and a golden replay | Storing schedules; trusting library defaults | A free py-fsrs upgrade: each needs the replay to pass | Proposed |
| The tool's language | Python on py-fsrs; the fsrs crate for any port | Rust now; `tj learn` inside TJ | A Rust tool until he can write it | Proposed, confirming 29 Nov |
| How skills run the tool | From beside them in the plugin, with constraints | The publisher's `main` through `uvx`, as today; PyPI with a version in each skill | A tool fix reaches sessions only when the marketplace pin moves | Proposed |
| Where the record lives and how it is found | `<login>/learning` through `gh`, trying each signed-in account | A per-machine setting | Records under any other name, except with `--record` | Agreed 29 Nov; the account search proposed |
| Private work repositories | No `where` and no contextual question from a private repository | Record everything; a list of owners he trusts | Questions about employer code, which use the map's bank instead | Proposed |
| Carrying the C++ entries | After cpp-standards has a map, through a reviewed import file in one write | Import now against a draft map; drop them | Importing before the map exists | Wait agreed 29 Nov; method proposed |
| What TJ adds | L1 to L6 in TJentic's plan, with writes through TJ's tool | Hooks into each client | Nothing: TJ's principle rules out hooks | Proposed |
| Who writes the code | An agent, with study mode on request | Tommy writes each concept's first use | Practice writing each concept first | Open |

---

## 15. Open questions

- [ ] Who writes tomorrow's code: an agent for every piece, as recommended, or Tommy for the first use of each new concept? (owner: Tommy)
- [ ] Does "no placement test" (29 Nov) still hold, now that the warm-up clears the basics under each piece? Recommended: yes; the warm-up is a placement test spread over the first days, driven by the code. (owner: Tommy)
- [ ] How often may `tutor` interrupt a build: once per finished piece, as recommended, once per pull request, or only when asked? (owner: Tommy)
- [ ] Is 10 reviews a day the right budget? (owner: Tommy)
- [ ] Should code he writes himself count as evidence? Recommended: no, but questions about it do. (owner: Tommy)
- [ ] Keep `learning@tjentic` in TJentic's shared settings, or move it to his personal layer once TJ reads it, as recommended? (owner: Tommy)
- [ ] Port the tool to Rust later as a study project he writes himself? Recommended: yes, once his record shows the errors, traits and modules areas as fluent. (owner: Tommy)
- [ ] Enable Renovate on the private record repository, so its verify pin moves without a hand edit? (owner: Tommy)
- [ ] Is keeping nothing from private repositories right, or should repositories he owns privately be trusted, with a list in the record repository? Recommended: nothing from private repositories until he has one he wants questions about. (owner: Tommy)
- [ ] Approve TJentic's decision D7, so the marketplace's pins, which steps 5 and 6 wait on, move without a hand edit? (owner: Tommy)

---

## 16. Status and change log

<details>
<summary>Changes to the approach</summary>

| Date | Change |
| --- | --- |
| 29 Nov 2026 | Agreed and built: `explain` and `quiz`, the TOML map and event log, FSRS through py-fsrs, the record found through `gh`, six decisions ([#1](https://github.com/tjentic/learning-standards/pull/1) to [#3](https://github.com/tjentic/learning-standards/pull/3)) |
| 30 Nov 2026 | Proposed: the page moves to `docs/design/learning-system/`; `learn` and `tutor`; the `met` event and status; the new `next` order; `gaps` with its warm-up list, `met`, `import` and `--version`; teaching only what a piece's code uses; map versioning and a map `format`, with no record format; the tool beside the skills with constraints and pinned parameters; nothing kept from private repositories; the record found under any signed-in `gh` account; `LEARNING_READ_ONLY`; teaching during implementation; TJ's cases L1 to L6; the C++ import method; the library survey repeated with Rust candidates |

</details>

Not verified: how either client invokes the renamed skills, running the tool from an installed plugin's folder (the step 3 spike), the fsrs crate replaying the golden fixture, Codex's skill picker with these names, and the account search with two signed-in `gh` accounts (its flags exist in gh 2.106). Code read on 30 Nov 2026: learning-standards at `f348edc`, rust-standards at `263f041`, TJentic `main` at `648f0a4` and its `docs/core-design` branch at `81f7428`, and the legacy sources at the SHAs linked above.

---

## Glossary

| Term | Meaning |
| --- | --- |
| Concept map | A language publisher's `concepts.toml`: concepts in teaching order, with prerequisites, checks and questions |
| Check | One rubric point the agent judges as met or missed |
| Evidence | An `answered`, `imported` or `self-report` event. Only evidence moves a concept past `met` |
| Met | An agent introduced the concept to him. Not evidence |
| Verdict | `good`, `hard` or `again`, computed from the judged checks |
| Status | `unseen`, `met`, `shaky` or `fluent`, derived by replaying the record |
| Record | His append-only event log for one subject |
| Golden replay | A checked-in record whose derived schedules a test compares with checked-in values |
| Delivery mode, study mode | An agent writes the code and teaches from it; he writes a piece himself |

Sources, read 30 Nov 2026: [TJentic plan, Learning and tutoring](https://github.com/tjentic/tjentic/blob/648f0a485bcbb4b3359a840fd83553a9a21c2e55/plans/migration/PLAN.md#learning-and-tutoring); [TJentic vision and principles](https://github.com/tjentic/tjentic/blob/81f742870e957ac693cd8d2d48485f7047233ebd/docs/vision/README.md) and [core design](https://github.com/tjentic/tjentic/blob/81f742870e957ac693cd8d2d48485f7047233ebd/docs/architecture/README.md) on `docs/core-design`; [migration sources](https://github.com/tjentic/tjentic/blob/81f742870e957ac693cd8d2d48485f7047233ebd/plans/migration/SOURCES.md); the [Rust concept map](https://github.com/tjentic/rust-standards/blob/263f0415132214dea3b9444e835e6e10d102e045/standards/guide/concepts.toml) and [teaching guide](https://github.com/tjentic/rust-standards/blob/263f0415132214dea3b9444e835e6e10d102e045/standards/guide/teaching.md); [tj-agents/learning](https://github.com/tj-agents/learning/tree/22d3ea2b9265ad7b9dd2b11070a38574c819af46); [tj-agents/cpp](https://github.com/tj-agents/cpp/tree/5b116c470c951760f668825814cef0a5df11d763); tj-agents/dotnet at `8aadd89` (private); [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs); [fsrs-rs](https://github.com/open-spaced-repetition/fsrs-rs); the registries and repositories in [5.2](#52-spaced-repetition-libraries).
