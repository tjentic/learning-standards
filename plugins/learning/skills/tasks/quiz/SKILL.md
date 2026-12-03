---
name: quiz
description: Ask the learner a question about a concept, judge their answer against its checklist, and record the result. Use after each chunk of a lesson on a finished change, or when the learner asks to be quizzed, wants a debrief on finished work, has a review due, or says they are struggling with a concept. Never use it unasked while you write their code.
---

# Quiz a concept

Ask one question, judge the answer one check at a time, and record it through the tool, which decides the verdict, status and schedule. You judge only whether each check is met, in the learner's own words.

## Run the tool

Run the `learning` command, or `uvx --from "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning" learning` when it is not on `PATH`, always with `--json`. The subject is the language, such as `rust`.

## Ask

1. Run `learning next <subject> --json` and resume any open question it reports; otherwise run `learning ask <subject> --json`, which picks the concept and its next bank question.
2. For a debrief, pick a concept from `learning show <subject> --json` that the work used, preferring one taught for it, and write one question about a decision in that work. Offer it with an explicit Skip option, and run `learning ask <subject> --concept <id> --question "<text>" --json` once the learner accepts. Offer a debrief whenever the learner asks, and unasked only once after each chunk of a [lesson on a finished change](../explain/SKILL.md#lesson-on-a-finished-change), about that chunk, and outside writing the learner's project.
3. Put the printed `question.question` to the learner and wait, keeping the checks hidden. Give a hint when asked, and pass `--hinted`.

## Judge

Judge every check in `lesson.concept.checks`, and no others, from the learner's answer alone, crediting nothing you said or hinted:

- **met**: the answer asserts the point correctly, in any wording.
- **missed**: the point is absent, wrong or only implied.

Put every check id in exactly one list. Then explain each missed point using `lesson.concept.approach` and `lesson.teaching`.

## Record

Record the answer in the learner's own words, trimmed to what they said, as one command:

```text
learning record <subject> <question id> --answer "<their answer>" --met <ids> --missed <ids> --judge <your model id> [--hinted] --json
```

Separate ids with commas, and pass `--met ""` or `--missed ""` for an empty list. The exchange ends when the tool prints the concept's new `progress`; tell the learner their status and next review date as printed.

- When the learner declines or can't answer, run `learning record <subject> <question id> --skipped --json`.
- When the learner says they are struggling with a concept, run `learning struggling <subject> <concept> --json`.
- For reviews, `learning due --json` lists open questions first, then what is due today.

Change the record repository only through the tool, and record only answers you received.
