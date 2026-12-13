# Add a language

A language publisher teaches its language by adding two files and a CI step. The learning plugin and tool are generic, so no learning code is written per language.

## Write the concept map

Create `standards/guide/concepts.toml` in the publisher. List concepts in teaching order: every concept's prerequisites come earlier in the file.

```toml
subject = "rust"
teaching = "standards/guide/teaching.md"
references = ["The Rust Programming Language (the Book)"]

[areas]
ownership = "Ownership, borrowing and lifetimes"

[[concept]]
id = "borrowing"
title = "Shared and exclusive references"
area = "ownership"
requires = ["drop"]
approach = "Let the compiler reject a push while a reference is held (E0502) before stating the rule."
checks = [
  { id = "rule", text = "Any number of &T, or exactly one &mut T, at a time" },
  { id = "no-dangling", text = "A reference cannot outlive the value it points to" },
]
questions = ["Why can't you push to a Vec while holding a reference to its first element?"]
```

| Field | Meaning |
| --- | --- |
| `subject` | A lowercase slug, which names the record file (`rust.toml`) |
| `teaching` | The path of the language's teaching guide, from the repository root |
| `references` | Books and tools the lesson draws on |
| `areas` | The skill-tree rows, as `id = "title"` |
| `id` | A stable lowercase slug. The record cites it, so never reuse one |
| `requires` | Concept ids that must come earlier in the file |
| `approach` | Optional. How to teach this concept in this language |
| `checks` | Two to four rubric points. The agent judges each as met or missed |
| `questions` | A small bank of questions. At least one |

The rubric is the contract: a question tests understanding only through its checks, so write each as one thing the learner can be seen to say.

## Write the teaching guide

Create the file `teaching` names. It holds everything that is true of teaching this language to this learner and not to one concept: which comparisons to draw, which compiler messages and tools to show, the usual misconceptions and the house conventions to teach to. The tool hands it to the skills with every lesson and question. [The Rust teaching guide](https://github.com/tommystandards/rust-standards/blob/main/standards/guide/teaching.md) is an example.

## Check it in CI

Run `learning check` in the publisher's workflow. It reports unique ids, known prerequisites, no cycles, teaching order, two to four checks per concept, at least one question per concept and an existing teaching guide. Replace `COMMIT` with the full SHA of the learning-standards commit to run.

```yaml
      - uses: astral-sh/setup-uv@1c37ad07a6a961277cf70c0d37d6f313000f5884
      - run: uv tool run --isolated --python 3.12 --from "git+https://github.com/tommystandards/learning-standards.git@COMMIT#subdirectory=packages/learning" learning check standards/guide/concepts.toml
```

Run the same command locally from the publisher's root. A learner then starts the subject with `learning start <subject> OWNER/REPO`, as [Keep a record](../keep-a-record/README.md) shows.
