# Learning standards

Learn a programming language with an agent that teaches from a concept map, quizzes against a rubric, and keeps a record in which no one can set a status by hand.

```mermaid
flowchart TB
    T((Learner)):::outside -->|1 asks to learn or to be quizzed| A[Claude Code or Codex]:::outside
    subgraph LS[learning plugin]
        E[explain skill]:::inside
        Q[quiz skill]:::inside
        C[learning tool]:::inside
    end
    A -->|2 loads| E
    A -->|2 loads| Q
    E -->|3 reads statuses and the next concept| C
    Q -->|4 opens a question, then records the judged answer| C
    C -->|5 replays answers for each schedule| F[fsrs library]:::outside
    C -->|6 reads maps and teaching guides| M[(Concept maps in language publishers)]:::outside
    C -->|7 appends events through gh| R[(Record repository)]:::outside
    classDef inside fill:#1F6FEB,stroke:#0B3D91,color:#FFFFFF
    classDef outside fill:#F2CC60,stroke:#9A6700,color:#1F2328
```

| # | What moves |
| --- | --- |
| 1 | The learner asks, then answers in their own words |
| 2 | The client loads `learning:explain` or `learning:quiz` from the installed plugin |
| 3 | `explain` reads and never writes |
| 4 | `quiz` asks, judges each checklist point and records the answer |
| 5 | The tool derives status and schedule by replaying the record through FSRS |
| 6 | Each language publisher owns its `standards/guide/concepts.toml` and `teaching.md` |
| 7 | One commit per event, in the learner's private repository `<you>/learning` |

Try it against the Rust map, in any directory with [uv](https://docs.astral.sh/uv/) and a signed-in [gh](https://cli.github.com/):

```sh
gh repo create learning --private
uvx --from "git+https://github.com/tommystandards/learning-standards#subdirectory=packages/learning" \
  learning start rust tommystandards/rust-standards
uvx --from "git+https://github.com/tommystandards/learning-standards#subdirectory=packages/learning" \
  learning next rust
```

The second command commits `rust.toml` to your private `learning` repository and prints `Started rust in rust.toml: 24 concepts from tommystandards/rust-standards:standards/guide/concepts.toml`. The third prints the first concept, its checks and how Rust is taught.

[Keep a record](docs/keep-a-record/README.md) · [Enable the plugin](docs/enable-plugin/README.md) · [Add a language](docs/add-a-language/README.md) · [Read the design](designs/learning-system.md)

## Commands

All output is JSON with `--json`, which the skills always pass.

| Command | Use it for |
| --- | --- |
| `learning start SUBJECT OWNER/REPO[:PATH]` | Begin a subject's record from a publisher's map |
| `learning next SUBJECT` | The open question, else the most overdue review, else the next unlocked concept |
| `learning ask SUBJECT [--concept ID --question TEXT]` | Open a question |
| `learning record SUBJECT ASK-ID --answer TEXT --met IDS --missed IDS [--hinted] --judge MODEL` | Close a question with the judged checks |
| `learning record SUBJECT ASK-ID --skipped` | Close a question without evidence |
| `learning struggling SUBJECT CONCEPT` | Record that the learner is struggling |
| `learning due [SUBJECT] [--limit N]` | List open questions and the reviews left in today's budget |
| `learning show SUBJECT [CONCEPT] [--areas]` | Statuses, one concept's lesson and evidence, or a table by area |
| `learning check MAP.toml [--root DIR]` | Validate a concept map in a publisher's CI |
| `learning verify [--directory DIR]` | Validate a record repository in its CI |

## Contribute

Run these from the checkout.

```sh
uv sync --locked
uv run --locked ruff format --check
uv run --locked ruff check
uv run --locked mypy
uv run --locked pytest
uv build --all-packages
```
