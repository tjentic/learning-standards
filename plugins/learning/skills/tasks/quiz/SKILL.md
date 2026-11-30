---
name: quiz
description: Ask the learner a question about a concept, judge their answer against its checklist, and record the result. Use after each chunk of a lesson on a finished change, or when the learner asks to be quizzed, wants a debrief on finished work, has a review due, or says they are struggling with a concept. Never use it unasked while you write their code.
---

# Quiz a concept

Ask one question, judge the answer one checklist point at a time, and record it through the tool. The tool decides the verdict, the status and the schedule. Your judgement is only whether each point is met, in the learner's own words.

## Run the tool

The tool is the `learning` command. If it is not on `PATH`, run it with
`uvx --from "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning" learning`. Always pass `--json`. The subject is the language, such as `rust`.

## Ask

1. Run `learning next <subject> --json`. If it reports an open question, resume that question; the tool refuses a new one until it is closed. Otherwise run `learning ask <subject> --json`, which picks the concept and its next bank question.
2. For a debrief, choose a concept from `learning show <subject> --json` that the work actually used, preferring one taught for it, and write one question about a decision in that work. Offer it with an explicit Skip option, and run `learning ask <subject> --concept <id> --question "<text>" --json` only once the learner accepts. Offer one debrief after each chunk of a [lesson on a finished change](../explain/SKILL.md#lesson-on-a-finished-change), about that chunk, and whenever the learner asks for one. Unasked, never offer one in the middle of a chunk, more than one for a chunk, or any while you write the learner's project. Why: one question straight after an explanation checks it, a skipped question costs nothing, and a question during the build stops it. Source: Tommy, 2026-11-30.
3. Put the printed `question.question` to the learner and wait. Do not teach, hint or reveal the checks first. If they ask for a hint, give one and remember to pass `--hinted`.

## Judge

`lesson.concept.checks` is the rubric. Judge every check, and no others, from the learner's answer alone:

- **met** means the answer asserts the point correctly, in any wording.
- **missed** means it is absent, wrong or only implied. Credit nothing the learner did not say, and nothing you said or hinted.

Every check id goes in exactly one of the two lists. The tool rejects missing, unknown or repeated ids.

Then explain each missed point, using `lesson.concept.approach` and `lesson.teaching`.

## Record

Run the tool as one command with the learner's answer in their own words, trimmed to what they said:

```text
learning record <subject> <question id> --answer "<their answer>" --met <ids> --missed <ids> --judge <your model id> [--hinted] --json
```

Separate ids with commas, and pass `--met ""` or `--missed ""` for an empty list. Never pass a verdict: the tool computes it. The exchange ends only when the tool prints the concept's new `progress`. Tell the learner their status and the date of the next review.

- If the learner declines or cannot answer, run `learning record <subject> <question id> --skipped --json`. A skip is not evidence.
- If the learner says they are struggling with a concept, run `learning struggling <subject> <concept> --json`.
- For reviews, `learning due --json` lists open questions first, then what is due today.

## Never

- Edit, create or delete a file in the record repository. The record is append-only, and the tool's CI flags a hand edit.
- Record an answer you did not receive, or record that something was taught or a task finished.
- State a status or a due date the tool did not print.
