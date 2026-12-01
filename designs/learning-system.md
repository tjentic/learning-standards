# Learning and tutoring design

| Fact | Value |
| --- | --- |
| Status | Proposed 30 Nov 2026. Tommy decided every question it raised the same day ([15](#15-questions-decided)), including who writes the code ([7.4](#74-who-writes-the-code)). Later that day he moved teaching out of the build ([#6](https://github.com/tjentic/learning-standards/pull/6)), which leaves one question open ([15](#15-questions-decided)). It revises the version agreed and built on 29 Nov 2026; the [change log](#16-status-and-change-log) says what changed |
| Owner | Tommy Seery |
| Scope | The `learn` and `tutor` skills and the `learning` tool in this repository, the concept map each language publisher holds, and Tommy's private record repository, which also holds his settings |
| Built so far | The 29 Nov version: `packages/learning/`, `plugins/learning/` (skills `explain` and `quiz`), the Rust concept map and Tommy's record repository |
| Outside it | TJentic's code. [What TJ adds](#76-what-tjentic-adds) lists the acceptance cases this design asks TJentic's plan to carry |

### In 30 seconds

- Most of the system exists and works. The `learning` tool, the record repository and the Rust concept map were agreed and built on 29 Nov. This revision adds what Tommy needs to learn Rust from the TJentic core an agent writes.
- **Tommy writes no code.** He decided this on 30 Nov 2026. The agent writes all of it without stopping to teach, and he learns from a lesson on the finished change, in a new session, and from his typed answers. A setting, `writes-code` in `settings.toml` in his record repository, says whether he writes anything. It defaults to `never`. The other value, `second-use`, is for someone who wants to write a little ([7.4](#74-who-writes-the-code)).
- The record gains a `met` event: an agent introduced a concept, usually in a lesson on TJentic's code. It is never evidence. Only evidence moves a concept past `met`: his own answers, or legacy entries he reviews and imports.
- The skills become `learn`, which introduces the concepts a finished change uses and records that he met them, and `tutor`, which asks, judges each check and records the answer. The basics underneath are cleared by a short quiz warm-up, not by lessons, and after each chunk of a lesson `tutor` asks one skippable question about it.
- The tool stays Python on [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs). It moves beside the skills so both ship at one pin, and its library and scheduler parameters are pinned so an upgrade can't move a due date unseen. The [fsrs crate](https://crates.io/crates/fsrs) is the choice if it is ever ported to Rust.
- Tomorrow works with today's `explain` and `quiz`, which [#5](https://github.com/tjentic/learning-standards/pull/5) and [#6](https://github.com/tjentic/learning-standards/pull/6) changed on 30 Nov, so he pastes nothing: nothing is taught while the agent builds, and a lesson follows the finished change. [Tomorrow morning](#8-tomorrow-morning) says what to expect.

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
    Client -->|4 loads to offer<br>and give a lesson| Learn
    Client -->|5 loads after a chunk<br>or when a review is due| Tutor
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
| 4 | `learn` loads when an agent has finished a change, to offer a lesson, then in the lesson's own session. It also loads when Tommy asks |
| 5 | `tutor` loads after each chunk of a lesson, when a review is due outside a build, or when Tommy asks |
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
| `explain` taught every unseen prerequisite first | On his empty record, code that uses newtypes started with ten lessons, from `bindings` to `result` | Fixed in the skills by [#5](https://github.com/tjentic/learning-standards/pull/5) on 30 Nov; `gaps` makes it the tool's job ([7.1](#71-the-procedure)) |
| `next` follows the map's order, not the code | `quiz` asks about `cargo-basics` while TJentic's code is full of newtypes | Met concepts are checked before new ones ([3.4](#34-status-is-derived)) |
| The skills are pinned but the tool floats | Skills at the marketplace's pin run the tool from the publisher's `main` | The tool ships beside the skills ([4.3](#43-how-a-skill-runs-the-tool)) |
| A record over 1 MB can't be read | The tool reads through GitHub's contents API, which returns no content above 1 MB: about 1,700 questions, half a year to a year at five to ten a day | Reading the raw media type ([3.3](#33-the-record)) |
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
| Skills | `learning:explain` teaches and writes nothing; since [#6](https://github.com/tjentic/learning-standards/pull/6) it teaches nothing while an agent builds, offers a lesson on the finished change and gives it in a new session, in chunks of at most three concepts, with no prerequisite lessons ([#5](https://github.com/tjentic/learning-standards/pull/5)). `learning:quiz` asks, judges and records, and offers one debrief after each chunk | `plugins/learning/` at `3c627a9`, which the marketplace pins, and #6 |
| Rust map | 24 concepts, 55 checks, seven areas, and a teaching guide that bridges from C++ and C# | rust-standards at `263f041` |
| Tommy's record | His private `learning` repository holds `rust.toml` with its header and no events, and a verify workflow pinned to `ef83cf5` | Read through `gh` |
| A dry run | `learning next rust` printed `cargo-basics`, its two checks and the teaching guide | Run through `uvx` |
| TJentic's selection | TJentic selects `learning@tjentic` | [tjentic#36](https://github.com/tjentic/tjentic/pull/36), merged 30 Nov |
| "TJentic's current quiz" | Not in TJentic. It was personal-standards' `explain-and-quiz` with `learning_progress.py`, which kept `learning-progress.local.md` Git-excluded in one checkout. [personal-standards#6](https://github.com/tjentic/personal-standards/pull/6) replaced it with `learning:quiz` on 29 Nov. No such file exists under `~/projects` on Tommy's Linux machine, so it has nothing to carry over | TJentic `main` searched; personal-standards `42df0b2` and `9bcb6a7` |
| Legacy material | TJ Agents' learning repository and the learning skills of its C++ and .NET repositories | [Legacy material](#9-legacy-material) |

---

## 3. Data formats

### 3.1 The concept map

The map stays the TOML file each language publisher holds at `standards/guide/concepts.toml`, with the fields [Add a language](../docs/add-a-language/README.md) lists (agreed 29 Nov). It is hand-written and reviewed, so it needs comments and clean diffs, which TOML has and JSON lacks. Two additions are proposed:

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
| When a map moves, such as when an organisation is renamed, `learning map-moved` appends a `map-moved` event naming the new location. Later events use it; earlier ones keep the location they cite | A record's header can't change, and GitHub's redirect for a renamed repository is not a promise |

Tolerant reading only helps a tool that has it, and today's tool rejects unknown fields. So a publisher adopts a new field, `format` and `[[retired]]` included, only once the marketplace pins a learning commit that reads it, which is [build step 5](#11-build-steps) or later, and its own CI's pinned commit checks it. Renaming an id was considered and rejected: it would need an alias table in every record, and a stable slug never needs one.

### 3.3 The record

The record stays one append-only TOML event log per subject in Tommy's private repository (agreed 29 Nov). It gains the `met` and `map-moved` events.

A record has no format number. A header added later would change earlier text, which `learning verify` forbids, and a format marker in the log would be skipped by the very tools it should stop. It doesn't need one: a record holds only facts, so it changes only by adding event kinds and fields. A change in what an existing kind means is made as a new kind, never by changing the old one, and a change in how facts are interpreted goes into the tool, which re-derives everything.

```toml
subject = "rust"
map = "tjentic/rust-standards:standards/guide/concepts.toml"

[[event]]
kind = "met"
concept = "newtypes"
at = 2026-12-01T10:42:00Z
map_commit = "263f0415132214dea3b9444e835e6e10d102e045"
where = "tjentic/tjentic@0123456789abcdef0123456789abcdef01234567:tj/src/domain/lane.rs"   # an illustrative commit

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
| `met` | An agent introduced the concept in a lesson. `where` names the repository, commit and path of the code the lesson used, which the tool reads from the file's Git checkout, and is kept only for a public repository ([4.2](#42-finding-the-record-on-any-machine)) | No | `learning met`, from `learn`. New |
| `asked` | A question opened, from the bank or from real work. A contextual one now names the public repository it came `from`, which the tool reads from the work's checkout | No | `learning ask`, from `tutor` |
| `answered` | His answer, the judged checks and the verdict the tool computed | Yes | `learning record`, from `tutor` |
| `skipped` | A question declined | No | `learning record --skipped` |
| `self-report` | He says he is struggling. Its verdict is always `again`. It now records `map_commit` | Yes | `learning struggling` |
| `imported` | Evidence carried over from an earlier record, with its source and the stability the import rule gave it | Yes | `learning import`. New command |
| `map-moved` | The subject's map is now at a new location | No | `learning map-moved`. New |

A concept is met once. A second `learning met` for it prints when it was met and writes nothing, because exposure is a fact, not a count, and a log of repeats would bury the answers.

A record grows by about 600 bytes a question, and GitHub's contents API returns no content for a file over 1 MB. The tool therefore reads the record with the raw media type, which serves files up to 100 MB, and takes the blob SHA for its conflict-safe write from the object media type, which still returns it. Writes keep the contents API, whose reference states no size limit; [build step 9a](#11-build-steps) proves both on a 2 MB record.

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

Items 3 and 4 make the warm-up about TJentic's code: on his empty record, once a lesson has introduced `newtypes`, the warm-up works through `bindings`, `move` and the rest of what `newtypes` needs, in order, before anything the code hasn't touched.

### 3.5 Surviving library and format changes

| Change | What keeps the record correct |
| --- | --- |
| A py-fsrs upgrade | No status or schedule is stored, so an upgrade re-derives every one. The tool passes FSRS-6's 21 parameters, retention 0.9, whole days and no fuzzing explicitly, so a new default can't move a date. A golden replay test fails when any due date changes. Exported constraints give every machine the same py-fsrs |
| A port to another library or language | It must replay the same golden fixture to the same due days with the same parameters. The fsrs crate supports FSRS-6 as well as FSRS-7 |
| An imported concept | The one stored number is an import's stability, set once by the import rule ([9.2](#92-the-c-entries)). It is the import's claim about legacy evidence, so it stays fixed when parameters change; the next review re-derives from there |
| A new event kind or field in a record | Additive. From build step 5, the learner's commands skip an unknown event kind or field with a warning naming it, so a tool one pin behind still reads a newer record. `learning verify` stays strict |
| A new field in a map | Ignored by learner commands from build step 5; a map's `format` goes up for anything an older tool would misread |
| Anything else | History is never rewritten: `learning verify` fails a commit that changes earlier text (agreed 29 Nov) |

### 3.6 The settings file

New, and decided by Tommy on 30 Nov 2026 ([7.4](#74-who-writes-the-code)). No learner setting exists yet: the daily review limit is a command flag with a default of 10 ([5.3](#53-commands)). So the first one, `writes-code`, starts a file, `settings.toml`, at the root of his record repository.

```toml
# settings.toml, at the root of <login>/learning
writes-code = "never"            # or "second-use"
```

| Value | Means |
| --- | --- |
| `never` | The default. The agent writes all the code. Tommy writes none, and nothing asks him to |
| `second-use` | Tommy may write the second use of a newly taught pattern, kept small. How that fits a finished change is [open](#15-questions-decided) |

| Rule | Why |
| --- | --- |
| The file lives in his record repository, found as in [4.2](#42-finding-the-record-on-any-machine) | It follows him across machines and clients, as the record does, and it works without TJentic. TJ's personal layer ([4.4](#44-who-selects-the-plugin)) is per checkout and read only by TJ, so a plain client would never see it |
| A missing file, a missing key or an unreadable file means `never` | The default needs no file, so nothing has to be set up |
| A value the tool doesn't know is refused, naming `never` and `second-use` | A typo can't silently change who writes |
| It is not append-only. Git history keeps the earlier values | It is a choice, not evidence. Records are logs of facts |
| `learning verify` checks that `settings.toml` parses and its values are known, and does not read it as a record. `due` and `start` treat `settings` as a reserved name, not a subject | Every other `*.toml` at the root is a subject's record |
| Only Tommy changes it: `learning settings writes-code second-use` in his terminal, or an edit in Git. An agent's shell refuses, and no skill edits it | No agent decides it ([7.4](#74-who-writes-the-code), L7 in [7.6](#76-what-tjentic-adds)) |
| Learner commands ignore a key they don't know, with a warning, from build step 9d. `verify` fails it | The same tolerance as for maps and records ([3.5](#35-surviving-library-and-format-changes)) |
| He creates the file only once the marketplace pins [build step 9d](#11-build-steps), and the record's verify pin has moved | A tool before 9d reads every `*.toml` at the root as a record and would fail on it |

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
- A new machine needs `gh auth login` and uv, the same two that TJentic's sessions and every publisher's tools already need. The first `learn` or `tutor` in any session, in either client, then reads the same record. Nothing else is set up by hand.
- Two sessions can't overwrite each other: each write carries the file's blob SHA, and on a conflict the tool rebuilds the event from the newer record (agreed 29 Nov).
- New: the tool refuses to write to a record repository that isn't private, naming it. His answers record what he doesn't know yet.
- Tommy's repository is named `learning`, exists, and needs no other setup. Its verify workflow pins a learning-standards commit, which must move before the first `met` event is written ([running it](#12-running-it)).

**When the active account isn't his.** New. If the active `gh` account has no record for the subject, the tool looks under each other github.com account `gh` is signed in to (`gh auth status --json hosts`). `learning` is a common repository name, so an employer account could own one:

- A match is a **private** repository named `learning` that holds the subject's file, such as `rust.toml`. Anything else is skipped.
- Exactly one match is used, and the tool says which account it used. Two matches are refused, naming both, until `--record` picks one.
- `learning start` never searches. It writes only to the repository it is given.
- A token goes from `gh auth token --user` straight into the `GH_TOKEN` environment variable of the `gh` calls for that account. It never appears in an argument, a file, the output or the record. Today's tool "never handles a token"; with this, it still stores and shows none, and only moves one between two `gh` processes.

**Keeping private work out of the record.** New. Nothing from a private work repository, such as an employer's, should reach the record. The tool decides this itself, not from what the agent tells it:

- `met --where PATH` and a contextual question's `--from PATH` name a file or folder in the work. The tool reads that checkout's remote (the branch's upstream, else `origin`) and its commit, then asks GitHub for the repository. It records the `full_name` GitHub returns, so a renamed repository is recorded by its current name.
- It keeps `where` and accepts a contextual question only when GitHub says the repository is public. It fails closed: a 404, any error, `internal` visibility, no remote or no Git checkout all count as private. A private repository's `met` drops `where`, and `ask` refuses the contextual question, so `tutor` asks the map's own question instead.
- `ask` refuses a contextual question that has no `--from`.
- What this can't guard: the text of a question and of his answer. A bank question can still draw an answer that describes employer code, and a contextual question's wording is the agent's. `tutor` reminds him that his answer is saved to his record, and nothing checks it.

### 4.3 How a skill runs the tool

Recommended: the tool ships beside the skills, and a skill runs it by its path with exported constraints: `uvx --constraints <tool>/constraints.txt --from <tool> learning`, where `<tool>` is `../../../tool` from the skill.

- The tool is then at the same commit as the skills, and py-fsrs at exactly `uv.lock`'s version on every machine.
- The dev plugin already ships `plugins/dev/scripts/conventions.py` and runs it from the installed plugin in both clients, so a plugin's own files are there to run. That precedent is one file with no dependencies; this tool is a package with three, so build step 3a is a spike (below).
- `uv export` writes `constraints.txt`, and CI fails when it differs from the lock, as the guidance convention asks of a generated copy.
- Publisher and record CI keep `uv tool run --from "git+…@COMMIT#subdirectory=plugins/learning/tool"`. From a terminal, Tommy runs the same with `@main`, which is never older than a session's pin. It resolves py-fsrs afresh, which can change only what it displays: no schedule is stored ([3.5](#35-surviving-library-and-format-changes)).

The spike, build step 3a, checks the commands on a scratch branch with `CLAUDE_CONFIG_DIR` and `CODEX_HOME` pointed at empty folders:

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
- Recommended: keep the shared selection now, and move it to the personal layer once TJ reads it. Decided by Tommy, 30 Nov 2026 ([15](#15-questions-decided)).

---

## 5. The tool

### 5.1 Its language

Recommended: keep Python on py-fsrs. It exists with 130 passing tests, `uvx` runs it on Linux and Windows with no install, and TJentic's core rebuild keeps Python in publishers' scripts. A Rust port can wait: an agent would write it, and nothing about tomorrow needs it.

<details>
<summary>Which languages were compared?</summary>

| Option | For | Against | Decision |
| --- | --- | --- | --- |
| Python on py-fsrs, as built | Exists with 130 passing tests on Linux and Windows. `uvx` runs it with no install. TJentic's core rebuild keeps Python in publishers' scripts. py-fsrs is the most depended-on maintained scheduler in Python | Tommy is learning Rust, not Python | Recommended |
| Rust on the fsrs crate, ported now | TJentic's language, and the crate Anki uses | Rewrites a working tool before he knows the concepts it needs. Every machine needs a release binary or a Rust toolchain, since `cargo install` compiles ndarray and rayon. Nothing would work tomorrow | Rejected |
| Rust, later, written by an agent | TJentic's language. Small, specified by its commands and the golden replay, and checkable | Costs a rewrite of a working tool. He would review it, not write it, so he needs the error-handling, traits and modules areas to read it | [Decided](#15-questions-decided) |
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

Every command is deterministic. The agent supplies only judgement: concept ids, a contextual question's text, which checks his answer met, whether a hint was given, the judge's model id, and the file where a concept was met. It passes his answer on standard input, so shell quoting can't change his text. The tool decides everything else, including which repository and commit a file belongs to. All output is JSON with `--json`, which now carries `"format": 1`, because TJ will read it.

| Command | Reads | Writes | State |
| --- | --- | --- | --- |
| `learning start SUBJECT OWNER/REPO[:PATH]` | The map | `<subject>.toml` with its header, in the repository given. Never searches. Refuses a public record repository, and the subject name `settings` ([3.6](#36-the-settings-file)) | Kept; the refusals are new |
| `learning next SUBJECT` | Map and record | Nothing | Kept; met concepts and what they need come before new ones ([3.4](#34-status-is-derived)) |
| `learning gaps SUBJECT CONCEPT...` | Map and record | Nothing. One action for each concept a change uses, and the warm-up list (below) | New |
| `learning met SUBJECT CONCEPT [--where PATH]` | Map, record, and the checkout and visibility of the work at `PATH` | One `met` event, or nothing when already met. Refuses an unknown id, naming it | New |
| `learning ask SUBJECT [--concept ID --question TEXT --from PATH]` | Map, record, and the checkout and visibility of the work at `PATH` | An `asked` event. Refuses while a question is open, and refuses a contextual question without `--from` or from a repository that isn't public | Kept; `--from` is new |
| `learning record SUBJECT ASK-ID --met IDS --missed IDS [--hinted] --judge MODEL < ANSWER` | The map at the question's commit, the record, and his answer on standard input | An `answered` event with the computed verdict | Kept; the answer moves from `--answer` to standard input |
| `learning record SUBJECT ASK-ID --skipped` | The record | A `skipped` event | Kept |
| `learning struggling SUBJECT CONCEPT` | Map and record | A `self-report` event, now with `map_commit` | Kept |
| `learning due [SUBJECT] [--limit N]` | Maps, records and the record's latest verify run | Nothing. Open questions, then due reviews within the daily budget (10). Now also says when the record's latest verify run failed, so a failure shows in his next session, not only in a GitHub email | Kept |
| `learning show SUBJECT [CONCEPT] [--areas]` | Map and record | Nothing. Now shows `met` and retired concepts | Kept |
| `learning map-moved SUBJECT OWNER/REPO:PATH` | The record and the map at the new location | A `map-moved` event. Refuses a map that lacks an id the record cites | New |
| `learning import SUBJECT FILE` | Map, record and a reviewed import file | One `imported` event per mapped concept, all in one write, so an import lands whole or not at all. Refuses a source already imported and a concept that has evidence, before writing anything | New |
| `learning check MAP.toml [--root DIR] [--previous OLD.toml]` | A local map | Nothing | Kept; `--previous` is new |
| `learning verify [--directory DIR]` | The record, each cited map and the record repository's `verify.toml` | Nothing. Now also checks `settings.toml` without reading it as a record, and checks `met`, `self-report` and `imported` ids, follows `map-moved`, and accepts a reverted break that `verify.toml` names ([12](#12-running-it)) | Kept |
| `learning settings [KEY [VALUE]]` | `settings.toml` in the record repository | With a value only: `settings.toml` with that key set, in one commit, or nothing when it already has that value, the default included. Otherwise it prints the key's value, or every setting, and whether each came from the file or the default. `due` and `verify` skip the file as a record | New. [3.6](#36-the-settings-file) |
| `learning --version` | Nothing | Nothing. Prints the tool's version and the py-fsrs version it runs | New |

With `LEARNING_READ_ONLY=1` in its environment, every command that writes refuses and says why, and the reading commands work. TJ sets it for agents' shells ([7.6](#76-what-tjentic-adds)).

`gaps` gives each concept it is given the first action that applies:

1. `review` when a review is due, whatever its status.
2. `introduce` when unseen.
3. `remind` when met or shaky.
4. `none` when fluent.

Only `introduce` concepts are taught in the lesson; the others only appear in it. Their prerequisites are not taught in the lesson either. Those without a `good` answer are listed once, in map order, as the warm-up, which `tutor` works through by `next` ([7.1](#71-the-procedure)). When more than three concepts say `introduce`, `gaps` adds a note to split them into chunks. An id the map lacks is reported, and the rest are still listed. With `--json`, each line is an object.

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
| Use when | Tommy asks to learn something or for a lesson on a finished change; an agent has finished and verified a change, to offer that lesson | He asks to be quizzed; a lesson chunk ends; a review is due outside a build; he says he is struggling |
| The agent judges | Which map concepts the code uses; how to bridge from C++ and C#, as the teaching guide directs; whether a concept the code uses is missing from the map | The wording and concept of a contextual question; whether each check is met in his words; whether a hint was given |
| It hands the tool | `settings`, `gaps` and `show` to read; `met` after introducing a concept | `next`, `ask`, `record`, `struggling` and `due` |
| It never | Records evidence, says a concept is learned, puts teaching into code comments, teaches unasked while an agent builds, teaches a prerequisite he didn't ask about, asks him to write code unless `settings` says `second-use`, or changes a setting | Records an answer he didn't give, passes a verdict, treats code as an answer, or asks unasked while an agent builds |

The rename uses the names TJentic's plan decided on 29 Nov. `learn` now writes a `met` event, so "explain" no longer describes it.

Two working rules carry over from TJ Agents' C++ and .NET `learning` skills, which said the same thing in both: teach in chat, not in the code; and once a pattern is taught, repeating it is the agent's boilerplate. Two more assumed he writes code, and apply only with `writes-code = "second-use"`: give the specification with any code handed to Tommy, and ask "you write it, or me?" when it could be his ([7.4](#74-who-writes-the-code)).

---

## 7. Teaching after implementation

### 7.1 The procedure

An agent writes TJentic's Rust, and Tommy learns from it once it is written. A lesson walks the finished change in *chunks*: each teaches at most three concepts and ends in one question. The diagram shows a lesson on the pull request that adds the `Lane` enum and its tests, with `writes-code = "never"`, the default ([7.4](#74-who-writes-the-code)).

```mermaid
sequenceDiagram
    autonumber
    actor T as Tommy
    participant B as Building agent
    participant A as Lesson agent
    participant L as learning tool
    participant R as Record repository
    T->>B: Build Lane and its tests
    B->>B: Writes and checks the code, and opens the pull request
    B->>T: Once checks pass, offers a lesson on it
    T->>A: In a new session, asks for the lesson
    A->>A: Reads the finished change
    A->>L: gaps for enums, result and unit-tests
    L-->>A: introduce all three, and a warm-up list
    A->>T: Introduces the three as one chunk, with the finished code
    A->>L: met for each, and where it appears
    L->>R: Appends met, which is not evidence
    A->>T: Offers one question about the chunk, or Skip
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

- **While the agent builds.** It doesn't teach, quiz or stop for learning. What he asks for himself, he still gets. The stops slow the build, lessons and follow-up questions fill the session's context, and core design code needs the agent focused on getting it right.
- **The offer.** The agent offers a lesson once the change is finished and verified. With pull requests, that is once the pull request is open with its checks passing, and it isn't merged until he declines the lesson or says he is done, so what he finds can still change the code.
- **A new session.** The lesson starts with fresh context and reads the finished change. The skill names no launcher: the offer gives the request that starts the lesson.
- **Concepts.** The agent names the concepts the change uses, by map id, and runs `learning gaps`. A concept that isn't in the map is explained anyway and named as missing from the map. It isn't recorded: `met` refuses an id the map lacks.
- **Taught, or only appearing.** At most three concepts are *taught* in a chunk: the `introduce` ones, each where it appears, with the finished code as the example, bridging from C++ and C# as the teaching guide directs. After teaching, `learn` runs `learning met` with the file. Every other concept in the code only *appears*: a `remind` concept, a fluent one or a prerequisite gets one sentence where it shows up. A fourth `introduce` concept goes into another chunk; `gaps` says so. The teaching guide's rule holds: an explanation short enough that he can answer a question about it straight away.
- **From the compiler.** The teaching guide starts from the compiler: read a real error with him, then state the rule. The agent has fixed its own errors before the lesson, so a taught concept whose `approach` names a characteristic error, such as `E0382` for a move, gets the smallest program that triggers it, which he runs with `cargo check` in a scratch package.
- **Prerequisites wait for the warm-up.** The lesson doesn't stop to teach `structs` or `option`. On his empty record, `next` then puts what the met concepts need first, so the warm-up asks about `cargo-basics`, `bindings` and onwards. The warm-up runs within the daily budget, so the nine prerequisites under the first change take two or three days, not ten minutes. For an `unseen` concept, `tutor` offers him a choice: answer now, or a lesson first. A question on something never taught is a lesson with a question in front of it: he can probably answer `structs` from C++, and will want the lesson for `borrowing`. An `again` answer is followed by the lesson.
- **The end of each chunk.** The agent has walked that part of the diff concept by concept, quoting the code as the language's code-excerpts convention says. It hands over to `tutor`, and goes on only as far as he wants.
- **Subagents don't teach.** Only a conversation Tommy talks to teaches and records. A subagent never runs `met`, `ask` or `record`.

### 7.2 When `tutor` checks him

| Moment | What happens | Why |
| --- | --- | --- |
| The end of each lesson chunk | One contextual question about a concept the chunk introduced, with Skip offered | Fresh, about his own project's code, and outside the build |
| The start of a session that isn't building | The warm-up: due reviews, then what `next` offers, within the daily budget, if he agrees | FSRS timing; a dropped question resurfaces first; what he met is checked before new material |
| Before he writes the second use of a pattern, only with `writes-code = "second-use"` | `gaps` on the concepts of what he will write: `introduce` ones are taught, `review` ones asked, and the warm-up list asked first | TJ Agents' rule: teach the gaps before the handoff, "not after I'm staring at a blank function" |
| When he asks, or says he is struggling | A question, or a `self-report` | His call |

Unasked, `tutor` never asks in the middle of a chunk or while an agent builds.

### 7.3 Code an agent wrote is never evidence

| Guard | Enforced by |
| --- | --- |
| No command accepts code, a commit, a pull request or a finished task as evidence | The tool: no such input exists |
| `met` sets status `met` and nothing else: no stability, no due date | The tool, with tests |
| `record` takes his answer text and the judged checks; the tool computes the verdict and refuses one supplied | The tool (agreed 29 Nov) |
| The answer is his own words | The skill's rule without TJ. With TJ, the answer is his turns as TJ received them, and an agent's shell can't write (L4, [7.6](#76-what-tjentic-adds)) |
| The record is only appended to | `learning verify` in the record's CI (agreed 29 Nov) |

With `writes-code = "never"`, he writes no code, so the question doesn't arise. With `second-use`, code he writes is not evidence either in this version: a question about it is, because his answer is his words ([15](#15-questions-decided)).

### 7.4 Who writes the code

Decided by Tommy on 30 Nov 2026: "nah i never wanna write code, we should have a configuration option same as toml for this stuff, but i dont want to write code, there should be an option just for learning without me writing code i wanna write fast". It replaces the earlier recommendation that he write the second use of each newly taught pattern.

Learning never requires him to write code. The agent writes all of it. He learns from a lesson on the finished change, at most three concepts per chunk, and from typed quiz answers, which stay the only evidence of what he knows.

Whether he writes any code is the `writes-code` setting in `settings.toml` ([3.6](#36-the-settings-file)):

| Value | The agent | Tommy |
| --- | --- | --- |
| `never`, the default | Writes every change without teaching, then offers a lesson on it ([7.1](#71-the-procedure)). Gives him no specification and asks nothing of him in the lesson except each debrief, which he can skip | Writes no code |
| `second-use` | Writes the change without teaching. In the lesson, offers the second use of a pattern it taught, kept small, with its specification: "you write it, or me?" Which code that is, once the change is finished, is [open](#15-questions-decided) | May write that second use. If he says "me", or says nothing, he writes nothing |

- **The tool and a skill read it. No agent decides it.** `learn` runs `learning settings writes-code --json` once at the start of a lesson and does what it prints. The `learning` tool reads `settings.toml` and decides the value. No other skill reads it: `tutor` asks the same questions either way. No agent changes it ([L7](#76-what-tjentic-adds)).
- **It never slows the coding.** A building agent neither reads the setting nor acts on it. With `never`, a lesson adds nothing: no offer to write, no specification and no wait. With `second-use`, the offer joins the debrief offer that ends a chunk, never comes in the middle of one, and an unanswered offer means he writes nothing. If the settings call fails, or its value is unknown, `learn` uses `never` and carries on.
- **The debrief stays skippable** with either value ([7.2](#72-when-tutor-checks-him)).
- **Code he writes is never evidence** ([7.3](#73-code-an-agent-wrote-is-never-evidence)).

### 7.5 In each client, with and without TJ

| | Claude Code without TJ | Codex without TJ | Either, with TJ |
| --- | --- | --- | --- |
| The plugin loads | From the project's `.claude/settings.json` | From `.codex/config.toml` | TJ loads the marketplace's pin and reloads it when the pin moves |
| A lesson is offered on a finished change | The agent follows `learn`, whose description names finishing a change in a project that selects learning | The same | Also L3: TJ makes the offer when a ready pull request's checks pass, and opens the lesson's session |
| The lesson knows what he has met | `learn` asks the tool | The same | Also L1 and L2: his statuses are in context from the lesson's start, and later the concepts in a Rust change that he hasn't met |
| `tutor` after a chunk | `tutor` offers the question and Skip through Claude's question picker | The same choice in chat | The same |
| Reviews due | When he asks, or the agent offers at the start of a session that isn't building | The same | Also L6: `tj status` shows reviews due |
| The answer is his | The skill's rule | The skill's rule | Also L4 |
| Subagents | The skill's rule | The skill's rule | Also L5 |

Without TJ, keeping the build free of teaching and offering the lesson depend on the agent following `learn`. That is the gap TJentic's principle names: a mistake TJ could prevent is TJ's to prevent.

### 7.6 What TJentic adds

These are acceptance cases for TJentic's plan, in the steps that build each control point. TJ reads the record only through `learning … --json`; it never keeps learning state of its own.

With TJ, writes move out of the agent's shell. TJ launches each agent shell with `LEARNING_READ_ONLY=1`, and gives the conversation Tommy talks to a learning tool of TJ's own, with `met`, `ask` and `record` actions, that runs `learning` itself. For `record`, the agent supplies the question's id, the checks it judged met and missed, and whether it hinted. TJ supplies the answer: Tommy's turns since the `ask`, exactly as TJ received them. Nothing is compared or normalised, because the agent never handles the text. A delegated child gets no learning tool. The variable guards against an agent's mistake, not an agent working round it, and every write is still a commit he can read.

| Case | Passes when |
| --- | --- |
| L1. Statuses in context | In a project that selects learning, the first model request of a lesson session that `tj claude` or `tj codex` opens holds his statuses for the project's subjects and his `writes-code` setting. A session that builds, and a project that doesn't select learning, get none |
| L2. Unmet concepts in a diff | A lesson session on a change to `.rs` files starts with each concept in the change that his record shows as unseen. A session that builds gets none. The concept detector is Rust in rust-standards, because a checker is written in the language it checks. Later than L1 |
| L3. A lesson offered on a finished change | In a learning project, a ready pull request whose checks pass offers one lesson, once per pull request, not once per push. Taking it opens a new session on the change, which offers one `tutor` debrief after each chunk. The pull request isn't merged until he declines the lesson or says he is done |
| L4. The answer is his | In `tj claude` and `tj codex`: after `ask`, the recorded `answer` equals his typed turns since then, byte for byte, even when the agent paraphrases them in its call. `learning record` run from the agent's shell is refused. A picker choice with no typed text records nothing, and the agent asks him to answer in his own words. Choosing Skip in the picker records `skipped` |
| L5. Subagents don't record | A child TJ delegates has no learning tool, and `learning met` from its shell is refused by the read-only variable |
| L6. Reviews in status | `tj status` shows how many reviews are due today, and when the record's latest verify run failed |
| L7. The setting is his alone | In `tj claude` and `tj codex`, `learning settings writes-code second-use` run from an agent's shell is refused, and TJ's learning tool has no settings action. A change he makes in his own terminal shows in the next lesson session's first request (L1) |

---

## 8. Tomorrow morning

Nothing in this design needs to be built first. [#5](https://github.com/tjentic/learning-standards/pull/5) and [#6](https://github.com/tjentic/learning-standards/pull/6), shipped on 30 Nov, changed today's skills so he pastes nothing. While an agent builds in a project that selects learning, it teaches and asks nothing he doesn't ask for. Once the change is finished and verified, `explain` offers a lesson, before the pull request merges. The lesson runs in a new session, in chunks of at most three concepts, in chat and with no prerequisite lessons, and `quiz` offers one debrief question after each chunk. The marketplace pin moves to #6 after it merges. Checked on 30 Nov:

- TJentic selects `learning@tjentic` ([tjentic#36](https://github.com/tjentic/tjentic/pull/36)), and the marketplace pins it at `3c627a9`, which has #5's `explain` and `quiz`, until #6's pin.
- His record repository exists with `rust.toml` started from rust-standards and no events.
- `learning next rust` runs through uvx and prints `cargo-basics`.
- uv and a signed-in gh are on his Linux machine.
- Neither skill asks him to write code, which is the default `writes-code = "never"`. The setting itself arrives in [build step 9d](#11-build-steps).

In the first session:

1. Start the session in the TJentic worktree as usual, with `tj claude` or `tj codex`. In Claude, typing `/learning:` lists `learning:explain` and `learning:quiz`; in Codex they are in the skill picker.
2. **Warm up.** Ask to be quizzed on Rust, and answer in your own words. A `good` answer unlocks the next concept, so what you already know passes quickly (agreed 29 Nov: no placement test). `cargo-basics`, `bindings` and `diagnostics` come first, which is close to what core step 2a needs underneath. Stop when you want to start building; the rest comes back tomorrow.
3. **Ask the agent to build the step.** It builds without teaching, and offers a lesson once the pull request is open with its checks passing. You write no code.
4. **Take the lesson in a new session,** with the request the offer gives. Answer or skip the question after each chunk, stop when you like and ask for any revision before the pull request merges. Declining the lesson lets it merge.
5. **At the end of the day,** ask for `learning show rust --areas`, and `learning due` to see what comes back tomorrow.

What doesn't work yet:

- Nothing records that he met a concept. A lesson doesn't teach a concept twice; a later lesson may teach it again. Say so and move on; only answers count.
- `quiz` follows the map's order, not TJentic's code, until `next` changes in [build step 6b](#11-build-steps).
- Concepts core step 2a uses but the map lacks, such as `TryFrom` and serde wire types, can be explained but not quizzed until [build step 1](#11-build-steps).

---

## 9. Legacy material

### 9.1 What carries over

| Legacy item | Decision | Why |
| --- | --- | --- |
| [learning:teaching](https://github.com/tj-agents/learning/blob/22d3ea2b9265ad7b9dd2b11070a38574c819af46/.agents/learning/policy/teaching/SKILL.md): guided delivery and study modes | Delivery mode is carried into `learn` as the default, `writes-code = "never"`. Study mode is kept only as the smaller `second-use` ([7.4](#74-who-writes-the-code)) | Its rule holds: "A delivery-mode explanation is a study lead, not proof of understanding" |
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
| Without TJ, the agent forgets to offer a lesson, or teaches while it builds | A change merges unexplained, or the build slows | `explain`'s description names finishing a change in a learning project and rules out unasked teaching during the build ([#6](https://github.com/tjentic/learning-standards/pull/6)); L3 makes the offer TJ's job |
| An offered lesson goes unanswered | The pull request stays open | Declining the lesson lets it merge |
| An agent changes who writes the code | It asks him to write code he chose not to, or stops writing | `settings` writes refuse in an agent's shell, no skill edits the file, and TJ's tool has no settings action (L7) |
| The settings file is missing, unreachable or wrong | `learn` stalls, or asks him to write code | A missing or unreachable file, and a value the tool doesn't know, mean `never` and `learn` carries on; a bad value is refused when set and flagged by `verify` |
| An agent records progress Tommy didn't make | False statuses | `met` is not evidence; `record` needs his answer and computes the verdict; L4; every event is a commit he can read |
| Teaching slows the build until he turns it off | No learning | Nothing is taught or asked unasked while the agent builds. The lesson has its own session, a daily review budget, Skip always offered, at most three taught concepts per chunk, and no step for writing code in the default ([7.4](#74-who-writes-the-code)) |
| The map lacks concepts TJentic uses | Nothing to record | Build step 1 adds those of core step 2a before it starts; later steps add theirs first; `gaps` names unknown ids |
| Due dates differ between machines | Two sessions disagree | Constraints, pinned parameters and the golden replay |
| The skills and the tool drift apart | A skill calls a command the tool lacks | The tool ships beside the skills; `--version` says what runs |
| A publisher adds a map field before learners' tools know it | Every learner's tool fails | Learner commands ignore unknown fields from build step 5, and a publisher adopts a field only once the marketplace pins a tool that reads it; `format` for real breaks |
| A session on the previous pin reads a newer record | It fails on an event kind it doesn't know | From build step 5, learner commands skip an unknown kind with a warning; step 6a merges only once the marketplace pins step 5 |
| A concept is removed from a map | Evidence orphaned | `[[retired]]` and `check --previous` |
| The record's verify pin is behind the tool | His record's CI fails after the first `met` | Build step 6a moves the pin before `met` is released; `due` and `tj status` say when the latest verify run failed |
| A commit breaks the record's history | Verify fails on every later run | A revert, and the pair named in `verify.toml` ([12](#12-running-it)) |
| The record outgrows 1 MB | The contents API returns no content | Reads use the raw media type, up to 100 MB ([3.3](#33-the-record)) |
| Work in a private repository, such as an employer's | Its code or paths reach his record | The tool reads the repository from the checkout and keeps `where` and contextual questions only when GitHub says it is public, failing closed ([4.2](#42-finding-the-record-on-any-machine)). Question and answer text stay unguarded |
| An employer account owns a repository named `learning` | The tool writes to the wrong record | Only a private `learning` holding the subject's file matches; two matches are refused |
| Shell quoting changes his answer | The record holds words he didn't write | The answer arrives on standard input |
| An import fails partway | Half an import, and a re-run refused | One write for the whole import |
| GitHub or `gh` is unavailable | Nothing can be recorded | The tool fails loudly and writes nothing; the open question resurfaces later (agreed 29 Nov). No offline mode |
| The record repository is made public | His answers are exposed | The tool refuses to write to it |
| TJ reads the JSON output | A change breaks TJ silently | The output carries `"format": 1`; a breaking change bumps it |
| A write is retried | A duplicate event | `met` and `import` write nothing the second time; `record` refuses a closed question |

---

## 11. Build steps

Each step is one pull request that leaves the tests passing, and each reaches learners when the marketplace pin moves. A step that adds a command changes the skills that call it in the same pull request, so no skill calls a command the tool at its pin lacks. Each step names the cases it must pass.

| # | Repository | Builds | Passes when |
| --- | --- | --- | --- |
| 0 | learning-standards | Shipped on 30 Nov: `explain` teaches at most three concepts at a time, with no prerequisite lessons ([#5](https://github.com/tjentic/learning-standards/pull/5)), in a lesson on the finished change, in a new session, and `quiz` offers one debrief per chunk ([#6](https://github.com/tjentic/learning-standards/pull/6)) | Their CI. The teaching itself is observed |
| 1 | rust-standards | The concepts core step 2a uses that the map lacks (below) | `learning check` passes in its CI; each new concept has two to four checks and a question; `learning show rust conversions` prints its checks against a scratch record |
| 2 | learning-standards | `explain` and `quiz` renamed to `learn` and `tutor`. Nothing else: they keep today's rules and call only commands that exist | The plugin check passes; `git grep -E 'learning:(explain\|quiz)'` finds nothing; fresh Claude and Codex sessions in a scratch repository that selects learning list `learning:learn` and `learning:tutor` and neither old name. Observed: asked "teach me borrowing", Claude loads `learn` |
| 3a | learning-standards | The [spike](#43-how-a-skill-runs-the-tool). No code moves | The tool runs from an installed plugin's folder in both clients on Linux and Windows, recorded in the pull request |
| 3b | learning-standards | The tool moved to `plugins/learning/tool/` with `constraints.txt` and `--version`; the skills run it from beside them | The skill runs the installed plugin's tool, and `learning --version` prints the py-fsrs version in `constraints.txt`; after `uv lock --upgrade-package fsrs`, CI fails until `constraints.txt` is regenerated; no skill contains `git+https` |
| 4 | learning-standards | FSRS-6's parameters passed explicitly, and a golden replay | A checked-in record of 12 answers replays to checked-in stabilities and due dates; changing one parameter fails the test; upgrading py-fsrs in the lock with identical output passes |
| 5 | learning-standards | Tolerant reading, and a map's `format` | `next` and `show` work on a record with an unknown event kind or field and warn naming it, and `verify` fails it; `next` works on a map with an unknown field and `check` fails it; a map with `format = 2` is refused with the plugin update named; a map without `format` reads as 1 |
| 6a | learning-standards and the record repository | The `met` event and status, and `learning met` without `--where`, which 9c adds; `learn` runs it after teaching. The record's verify pin moves first, and this merges only once the marketplace pins step 5 | `learning met rust newtypes` appends one event; a second call writes nothing and prints the first date; `show` says `met`; a met concept has no due date; an unknown id is refused, naming it; `verify` passes at the record's new pin; step 5's tool, as a session on the previous pin runs it, reads a record containing `met`, warns and still answers `next` |
| 6b | learning-standards | The new `next` order ([3.4](#34-status-is-derived)); `tutor` offers "answer now, or a lesson first" for an `unseen` concept | With only `newtypes` met, `next` offers `bindings`, not `cargo-basics`, and offers `newtypes` once its prerequisites are `good`; a due review still comes first; with nothing met, the order is today's |
| 7 | learning-standards | `learning gaps`, and `learn` calling it in each lesson | On an empty record, `gaps rust enums result unit-tests` gives those three `introduce` and lists the nine prerequisites from `cargo-basics` to `option` as the warm-up in map order, with no other `introduce`; a `good` answer on a prerequisite drops it from the warm-up; a fourth unseen concept adds the note to split; a due concept says `review` whether shaky or fluent; an unknown id is reported and the others are still listed |
| 8 | learning-standards | `[[retired]]`, `check --previous` and `map-moved` | Removing a concept fails `check --previous`; listing it as retired passes; a record citing it still verifies and `show` lists it as retired; a retired id can't be used again; `map-moved` to a copy of the map appends one event, later events use the new location and `verify` passes; a new location that lacks a cited id is refused |
| 9a | learning-standards and the record repository | Record safety: refusing a public record, `LEARNING_READ_ONLY`, the answer on standard input, records over 1 MB, reporting a failed verify run, and `verify.toml` | `start` and every write refuse a public record repository, naming it, and a private one works; with `LEARNING_READ_ONLY=1` every write refuses and every read works; an answer holding quotes, `$`, backticks and a newline is recorded byte for byte; a 2 MB record is read and takes a write; `due` reports a failed latest verify run; a reverted break named in `verify.toml` passes `verify` only when the restored version starts with the version before the break |
| 9b | learning-standards | The account search ([4.2](#42-finding-the-record-on-any-machine)) | With an active account that has no record, the tool finds it under another signed-in account and names that account; a public `learning`, or a private one without the subject's file, is skipped; two matches are refused, naming both; `start` never searches; the fake `gh` runner sees no token in any argument, and none reaches the output or a file |
| 9c | learning-standards | Private work repositories: `met --where PATH` and `ask --from PATH` | In a public repository's checkout, `where` holds GitHub's `full_name`, the 40-character commit and the path; for a private repository, a 404, a GitHub error, `internal` visibility, no remote or a folder outside Git, `met` writes no `where` and `ask` refuses the contextual question; `ask --question` without `--from` is refused; a bank question works everywhere |
| 9d | learning-standards and the record repository | The `writes-code` setting ([3.6](#36-the-settings-file)): `settings.toml`, `learning settings`, `verify`, `due` and `start` handling it, and `learn` reading it. The record's verify pin moves first, and he creates the file only once the marketplace pins this step. [Keep a record](../docs/keep-a-record/README.md) gains the file | With no file, `learning settings writes-code` prints `never` and says it is the default; `learning settings writes-code second-use` commits `settings.toml` once, and the same call again writes nothing; after that, `learning settings writes-code never` commits `never`, and with no file it writes nothing; each value reads back as set; any other value is refused, naming both; an unknown key is skipped with a warning by `settings` and `due`, and fails `verify`; `verify` and `due` pass on a record repository that holds `settings.toml` and do not list it as a subject; `start settings` is refused; with `LEARNING_READ_ONLY=1` a write refuses and a read works; `learn` uses `never` when the call fails. Observed, for each value: with `never`, the build has no stop for learning, and its lesson has no offer to write, no specification and no stop beyond each debrief offer, which Skip clears; with `second-use`, a lesson that taught a pattern offers the second use with its specification and "you write it, or me?", and "me" or no answer leaves him writing nothing |
| 10 | learning-standards, cpp-standards and the record repository | `learning import`, once cpp-standards has a map | The reviewed file appends one `imported` event per mapped concept, citing its source, in one commit; a second run writes nothing; a concept with evidence is refused before anything is written; a write that fails on a conflict leaves no `imported` event, and running it again imports everything; `verify` passes |
| 11 | tjentic | L1 to L7 added to the plan's Learning and tutoring section, linking this design | The section's next action points here, and each case sits in the step that builds its control point |

Cases marked *observed* depend on what a model does, such as which skill it loads or how much it teaches. They are run in a native session and recorded in the pull request, but a model's behaviour can't be made pass-or-fail, so they are evidence, not gates. Every other case is a deterministic test or a native check of what a client lists.

Step 0 has shipped. Steps 1 and 2 change no tool code and can land first. 3a comes before 3b, and 3b before 4 to 10. 5 comes before 6a, so that reverting 6a leaves a tool that skips `met`, and 6a merges only once the marketplace pins a commit with step 5, so no session meets a `met` event with a tool that can't skip it. 9d can land any time after 9a, which gives it `LEARNING_READ_ONLY`; until then `learn` offers him no code to write, which is the default. 9c can land any time after 3b; until then `met` records no `where`, and contextual questions are as unguarded as they are today. A person moves the marketplace's pins by hand today ([`2148fd5`](https://github.com/tjentic/marketplace/commit/2148fd510df411e2126d2ef7fbd2500da9c89e54)); TJentic's decision D7 proposes Renovate until TJ opens pin pull requests itself.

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
- **Order.** As in [build steps](#11-build-steps). Step 6a merges once the marketplace pins step 5, and moves the record repository's verify pin before `met` is released: by Renovate if it is enabled there, otherwise by the step's own pull request to the record repository. Step 9d needs the same move before `settings.toml` exists.
- **Who notices a failure.** A failed verify run in the record repository emails him, as GitHub does for a run his push started, and from step 9a `due` says so in his next session. A failed publisher check blocks that publisher's pull request.
- **Recovering a failed verify.** The record is append-only, so a commit that changed earlier text fails `verify` on every later run. If the commit is a tool bug or a hand edit, he reverts it with `git revert`, which restores the earlier text, and names both commits in the record repository's `verify.toml`. `verify` then accepts that pair only when the restored version starts with the version before the break, so no event is lost and the break stays in the history. If `verify` fails because its pin is behind the tool, the fix is the pin, not the record.
- **Rollback.** Revert the step's pull request and let the marketplace pin follow. Never edit the record to roll back: it keeps every event, and from step 5 the previous tool skips an event kind it doesn't know.

---

## 13. Python design checklist

The [Python design checklist](https://github.com/tjentic/python-standards/blob/583c211b24356017b4750e9fc858f5113a5d4951/plugins/python/skills/conventions/design-checklist/SKILL.md) applies to the tool. The Rust checklist doesn't: this design writes no Rust, and a port would answer it in its own design.

| Decision | Answer |
| --- | --- |
| Distribution | The existing `learning` distribution, a workspace member, moved to `plugins/learning/tool/` |
| Modules | `learning.events` gains `Met` and `MapMoved`; `learning.progress` gains the met status and the new `next` order; new `learning.gaps` owns the actions for a change's concepts and its warm-up list; new `learning.imports` owns the import file and its translation into events; new `learning.checkout` reads a work checkout's remote and commit; new `learning.settings` owns `settings.toml`: its format, its defaults and its validation; `learning.concepts` gains `Retired`, `format` and the comparison with a previous map. No bucket module |
| Public API | The `learning` command, its JSON output and the `LEARNING_READ_ONLY` variable. Nothing is imported by other packages |
| Entry point and I/O | `learning.cli:main` reads the arguments, standard input for `record`, `LEARNING_READ_ONLY` and the clock once, into its `Environment` and `Workspace.now`; `learning.github` is the only module that runs `gh`, and `learning.checkout` runs `git` on the work as `verify`'s `GitHistory` does on the record; importing a module does no I/O |
| Dependency direction | `concepts` and `events` ← `progress` ← `gaps` ← `commands` ← `cli`; `imports` uses `concepts` and `events`; `store` and `library` reach GitHub only through `github`; `commands` takes the work's repository from `checkout` and its visibility from `github`. No cycle |
| Records and values | Frozen pydantic dataclasses with `extra="forbid"`, as today: `Met` (concept, time, `map_commit`, optional `where`), `MapMoved` (location, time), `Retired` (id, reason), `ImportEntry` (legacy text, ids, verdict), `Gap` (concept, status, action), `Gaps` (gaps, warm-up ids, unknown ids, whether to split) and `Work` (GitHub's `full_name`, commit, path, visibility) and `Settings` (`writes_code`, `never` when absent). Each is checked where it is parsed |
| Closed choices | `Status` in `learning.verdict` gains `MET`; `EventKind` gains `MET` and `MAP_MOVED`; `NextKind` gains `MET` and `PREREQUISITE`, each with its heading on the member; a new `Action` enum (`introduce`, `remind`, `review`, `none`) does the same; a new `Visibility` enum (`public`, `private`, `internal`) parses GitHub's value, and only `PUBLIC` lets work text through; a new `WritesCode` enum (`never`, `second-use`) with its description on the member; the CLI's `Command` gains `MET`, `GAPS`, `IMPORT`, `MAP_MOVED` and `SETTINGS` |
| Protocols | The existing `GitHub` protocol gains repository visibility, the latest workflow run, the signed-in accounts and a raw read, and `InMemoryGitHub` implements them. A new `Checkout` protocol has the real `git` reader and an in-memory fake, because tests need work checkouts with every kind of remote |
| Dispatch | Replay's `singledispatch` gains a `Met` handler, `render`'s gains the new results, and `HANDLERS` gains `met`, `gaps`, `import` and `settings` |
| Behaviour owner | `ConceptMap.closure(ids)` returns the prerequisites in map order; `Progress.action(now)` gives a concept's action; `ImportFile.events(map, at)` builds the events; `Repository` carries its visibility |
| Open modelling choice | How learner commands read tolerantly. Recommended: a pre-pass over the parsed TOML that drops unknown event kinds and fields with a warning, so the models stay strict and `verify` uses them unchanged. The alternative, a second lenient model per event, doubles every event type |
| Exceptions | Under `LearningError`, each in the module that raises it: `UnknownFormatError` and `RemovedConceptError` (`concepts`); `PublicRecordError`, `ReadOnlyError` and `AmbiguousRecordError` (`store`); `PrivateSourceError` (`commands`); `SettingsError`, for an unknown key or value (`settings`); `AlreadyImportedError` and `ImportFileError` (`imports`). A malformed import file's pydantic error is translated with `raise ImportFileError(…) from error`, and a failed `git` call with `raise CheckoutError(…) from error`, which `commands` treats as private. Bad command-line input stays argparse's |
| Absence and failure | A concept already met, and a private repository's `where`, are normal outcomes, returned as such; every other failure is raised |
| Reporting | Unchanged: `main` prints one message and exits non-zero |
| Packages compared | No new package. py-fsrs, pydantic and tomlkit stay; [5.2](#52-spaced-repetition-libraries) has the scheduler survey; `uv export` writes the constraints |
| Tests | Each case in [build steps](#11-build-steps), in `tests/` mirroring its module, against `InMemoryGitHub` and the in-memory checkout with the clock passed in, named for the behaviour as `test_progress.py` does: for example `test_met_is_not_evidence`, `test_next_offers_what_a_met_concept_needs_first`, `test_gaps_lists_prerequisites_as_warm_up`, `test_import_writes_once`, `test_replay_matches_the_golden_fixture`, `test_read_only_refuses_every_write`, `test_record_reads_the_answer_from_stdin`, `test_where_is_dropped_unless_public` and `test_two_matching_records_are_refused`, `test_missing_settings_mean_never` and `test_unknown_writes_code_value_is_refused`. The golden replay is a checked-in fixture. Observed cases are recorded in the pull request |
| Toolchain | Python 3.12 unchanged. The workspace member path changes, and CI gains the constraints drift check |

---

## 14. Decisions

| Decision | Recommendation | Alternatives considered | Given up | State |
| --- | --- | --- | --- | --- |
| Skill names | `learn` and `tutor`, as TJentic's plan names them | Keep `explain` and `quiz` | One rename across skills and docs | Proposed |
| Recording exposure | A `met` event that is never evidence | Nothing recorded; counting merged code as knowledge | A status that says only "an agent showed him this" | Proposed |
| When it teaches | Never unasked while an agent builds. A lesson on the finished change, offered before it merges and given in a new session, with one debrief per chunk | Teaching before each piece of code and asking after it, as [#5](https://github.com/tjentic/learning-standards/pull/5) shipped | A concept explained while its code is being written | Decided by Tommy, 30 Nov 2026; shipped in the skills by [#6](https://github.com/tjentic/learning-standards/pull/6) |
| Teaching a change | Only the concepts its code uses, at most three taught per chunk, with prerequisites cleared in the warm-up. Shipped in today's skills by [#5](https://github.com/tjentic/learning-standards/pull/5) | Teach every unseen prerequisite first, as `explain` did; a placement test | The guarantee that every prerequisite is taught before it is used | Shipped 30 Nov in the skills; the tool's part proposed |
| What `next` checks first | Met concepts, then what they need, before anything new | The map's order alone | A strict path through the map | Proposed |
| Map versioning | Permanent ids, `[[retired]]`, tolerant reading, a map `format` and `map-moved` | Renaming ids with an alias table; relying on GitHub's redirect | Ever renaming an id | Proposed |
| Record versioning | No format number: new event kinds only, skipped by older tools | A header or a format-marker event | Changing an existing kind's meaning in place | Proposed |
| Surviving library changes | Pinned parameters, constraints and a golden replay | Storing schedules; trusting library defaults | A free py-fsrs upgrade: each needs the replay to pass | Proposed |
| The tool's language | Python on py-fsrs; the fsrs crate for any port | Rust now; `tj learn` inside TJ | A Rust tool until he can read it | Proposed, confirming 29 Nov |
| How skills run the tool | From beside them in the plugin, with constraints | The publisher's `main` through `uvx`, as today; PyPI with a version in each skill | A tool fix reaches sessions only when the marketplace pin moves | Proposed |
| Where the record lives and how it is found | `<login>/learning` through `gh`; then the one private `learning` holding the subject's file among his other signed-in accounts; reads by raw media type | A per-machine setting | Records under any other name, except with `--record` | Agreed 29 Nov; the account search and raw reads proposed |
| Private work repositories | The tool reads the work's repository from its checkout and keeps nothing from one that isn't public, failing closed | Trust what the agent names; record everything; a list of owners he trusts | Questions about employer code, which use the map's bank instead | Proposed |
| Carrying the C++ entries | After cpp-standards has a map, through a reviewed import file in one write | Import now against a draft map; drop them | Importing before the map exists | Wait agreed 29 Nov; method proposed |
| What TJ adds | L1 to L7 in TJentic's plan, with writes through TJ's tool | Hooks into each client | Nothing: TJ's principle rules out hooks | Proposed |
| Who writes the code | Tommy writes no code. A `writes-code` setting, default `never`, says whether he writes any. The other value, `second-use`, lets him write the second use of each newly taught pattern | The agent writes everything with no setting; Tommy writes each concept's first use | Practice at writing what he is taught, and under `second-use` some build speed | Decided by Tommy, 30 Nov 2026 ([7.4](#74-who-writes-the-code)) |
| Where the setting lives and who reads it | `settings.toml` in his record repository, read by `learning settings`, which `learn` runs | TJ's personal layer; a file on each machine; agent memory | Setting it for one checkout only | Proposed ([3.6](#36-the-settings-file)) |

---

## 15. Questions decided

Each question carries the recommendation an independent review made. On 30 Nov 2026 Tommy accepted each as recommended, and answered "who writes the code" with his own decision. Later that day he moved teaching out of the build, which replaces the answer on how often `tutor` asks.

- **Decided (Tommy, 30 November 2026):** Who writes the code? He writes none by default, and `writes-code` in `settings.toml` says otherwise ([7.4](#74-who-writes-the-code)). His words: "nah i never wanna write code, we should have a configuration option same as toml for this stuff, but i dont want to write code, there should be an option just for learning without me writing code i wanna write fast".
- **Decided (Tommy, 30 November 2026):** Placement test? None: keep "no placement test" (29 Nov). The warm-up does the same job over the first days, driven by the code.
- **Decided (Tommy, 30 November 2026):** When does an agent teach? Not while it builds: the stops slow the build, lessons and follow-up questions fill the session's context, and core design code needs the agent focused on getting it right. He wants the complete change to read and ask to revise, so the agent offers a lesson once it is finished ([7.1](#71-the-procedure)).
- **Decided (Tommy, 30 November 2026):** How often may `tutor` interrupt? Never unasked while an agent builds. In a lesson, once per chunk, with Skip offered. It replaces one question per piece of code, which [#5](https://github.com/tjentic/learning-standards/pull/5) shipped.
- **Decided (Tommy, 30 November 2026):** Daily budget? Start at 5 while the warm-up backlog exists, then the tool's 10.
- **Decided (Tommy, 30 November 2026):** With `second-use`, does code he writes himself count as evidence? No. Questions about it do. It matters only if he chooses `second-use`.
- **Decided (Tommy, 30 November 2026):** Where is the plugin selected? Keep `learning@tjentic` in TJentic's shared settings now, and move it to his personal layer once TJ reads that layer.
- **Decided (Tommy, 30 November 2026):** Port the tool to Rust? Later, written by an agent, once his record shows the errors, traits and modules areas as fluent, so he can read what it wrote.
- **Decided (Tommy, 30 November 2026):** Renovate and D7? Approve both: Renovate on the record repository, so its verify pin moves without a hand edit, and TJentic's D7, so the marketplace's pins, which steps 5 and 6a wait on, move too.
- **Decided (Tommy, 30 November 2026):** Private repositories? Record nothing from them, including ones he owns, until he has one he wants questions about.

Still open:

- [ ] With `second-use`, which second use does he write, now that the agent finishes the change before the lesson? Settle it before [build step 9d](#11-build-steps) (owner: Tommy)

---

## 16. Status and change log

<details>
<summary>Changes to the approach</summary>

| Date | Change |
| --- | --- |
| 29 Nov 2026 | Agreed and built: `explain` and `quiz`, the TOML map and event log, FSRS through py-fsrs, the record found through `gh`, six decisions ([#1](https://github.com/tjentic/learning-standards/pull/1) to [#3](https://github.com/tjentic/learning-standards/pull/3)) |
| 30 Nov 2026 | Proposed: the page moves to `docs/design/learning-system/`; `learn` and `tutor`; the `met` event and status; the new `next` order; `gaps` with its warm-up list, `met`, `map-moved`, `import` and `--version`; teaching only what a piece's code uses, shipped in the skills by #5; map versioning and a map `format`, with no record format; raw reads for records over 1 MB; answers on standard input; the tool beside the skills with constraints and pinned parameters; the work's repository read from its checkout, and nothing kept from one that isn't public; the record found under one other signed-in `gh` account; `LEARNING_READ_ONLY`; `verify.toml` for a reverted break; teaching during implementation; TJ's cases L1 to L6; the C++ import method; the library survey repeated with Rust candidates |
| 30 Nov 2026, decided by Tommy | He writes no code. A `writes-code` setting in `settings.toml`, `never` by default, replaces the proposal that he write the second use of each new pattern; `second-use` keeps that proposal as an option. Changed: [3.6](#36-the-settings-file), [7.4](#74-who-writes-the-code), the Rust port and the evidence questions, the decisions, and build step 9d, which adds `learning settings`; L7 added |
| 30 Nov 2026, decided by Tommy | He accepted every remaining recommendation in [15](#15-questions-decided) as recommended: no placement test, one debrief per piece, a daily budget of 5 then 10, no evidence from code he writes, the plugin selected in shared settings for now, the Rust port later and by an agent, Renovate and D7, and nothing recorded from private repositories |
| 30 Nov 2026, decided by Tommy | An agent no longer teaches while it builds. It offers a lesson on the finished change, before it merges, given in a new session with one debrief per chunk of at most three taught concepts; shipped in the skills by [#6](https://github.com/tjentic/learning-standards/pull/6). Changed: [7](#7-teaching-after-implementation), [tomorrow morning](#8-tomorrow-morning), build steps 0, 2, 7 and 9d, and L1, L2, L3, L5 and L7 |

</details>

Not verified: how either client invokes the renamed skills, running the tool from an installed plugin's folder (build step 3a), the fsrs crate replaying the golden fixture, Codex's skill picker with these names, the account search with two signed-in `gh` accounts (its flags exist in gh 2.106), and writing a record over 1 MB through the contents API, whose reference states no limit. Code read on 30 Nov 2026: learning-standards at `f348edc`, rust-standards at `263f041`, TJentic `main` at `648f0a4` and its `docs/core-design` branch at `81f7428`, and the legacy sources at the SHAs linked above.

---

## Glossary

| Term | Meaning |
| --- | --- |
| Concept map | A language publisher's `concepts.toml`: concepts in teaching order, with prerequisites, checks and questions |
| Check | One rubric point the agent judges as met or missed |
| Evidence | An `answered`, `imported` or `self-report` event. Only evidence moves a concept past `met` |
| Met | An agent introduced the concept to him. Not evidence |
| Lesson | A walk through a finished change, in its own session |
| Chunk | A part of a lesson: at most three taught concepts and one question |
| Verdict | `good`, `hard` or `again`, computed from the judged checks |
| Status | `unseen`, `met`, `shaky` or `fluent`, derived by replaying the record |
| Record | His append-only event log for one subject |
| Golden replay | A checked-in record whose derived schedules a test compares with checked-in values |
| `writes-code` | His setting for whether he writes any code: `never`, the default, or `second-use` |

Sources, read 30 Nov 2026: [TJentic plan, Learning and tutoring](https://github.com/tjentic/tjentic/blob/648f0a485bcbb4b3359a840fd83553a9a21c2e55/plans/migration/PLAN.md#learning-and-tutoring); [TJentic vision and principles](https://github.com/tjentic/tjentic/blob/81f742870e957ac693cd8d2d48485f7047233ebd/docs/vision/README.md) and [core design](https://github.com/tjentic/tjentic/blob/81f742870e957ac693cd8d2d48485f7047233ebd/docs/architecture/README.md) on `docs/core-design`; [migration sources](https://github.com/tjentic/tjentic/blob/81f742870e957ac693cd8d2d48485f7047233ebd/plans/migration/SOURCES.md); the [Rust concept map](https://github.com/tjentic/rust-standards/blob/263f0415132214dea3b9444e835e6e10d102e045/standards/guide/concepts.toml) and [teaching guide](https://github.com/tjentic/rust-standards/blob/263f0415132214dea3b9444e835e6e10d102e045/standards/guide/teaching.md); [tj-agents/learning](https://github.com/tj-agents/learning/tree/22d3ea2b9265ad7b9dd2b11070a38574c819af46); [tj-agents/cpp](https://github.com/tj-agents/cpp/tree/5b116c470c951760f668825814cef0a5df11d763); tj-agents/dotnet at `8aadd89` (private); [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs); [fsrs-rs](https://github.com/open-spaced-repetition/fsrs-rs); the registries and repositories in [5.2](#52-spaced-repetition-libraries).
