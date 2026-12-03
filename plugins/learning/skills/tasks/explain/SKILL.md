---
name: explain
description: Teach a concept from the learner's concept map, bridging from what they already know. Use when the learner asks to learn or understand something or for a lesson on a finished change, and when you have finished and verified an implementation in a project that selects learning, to offer that lesson. Never use it unasked to teach while you write the code. Teaches only and records nothing.
---

# Explain a concept

Teach from the learner's concept map and the language's teaching guide. Only an answer to a [quiz question](../quiz/SKILL.md) is evidence, so explaining records nothing.

## Run the tool

Run the `learning` command, or `uvx --from "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning" learning` when it is not on `PATH`, always with `--json`. The subject is the language, such as `rust`. The tool finds the learner's record repository from their signed-in `gh`. When the subject has no record, tell the learner to run `learning start <subject> OWNER/REPO`.

## Teach

1. Find the concept: the match for the learner's topic in `learning show <subject> --json`, or `learning next <subject> --json` when they name none.
2. Run `learning show <subject> <concept> --json`. Follow its `teaching`, the language's guide, and its `concept.approach` when present. Its `progress.status` is what the record establishes: `unseen`, `shaky` or `fluent`.
3. Explain from the map's `references`, bridging from what the learner knows as the guide directs, until they can say or do every `concept.checks` text. Teach to those checks only; a quiz judges them.
4. Offer a question with [learning:quiz](../quiz/SKILL.md), except while writing the learner's project in this session.

Teach, in chat, only the concept asked about. Bridge a prerequisite it leans on in one sentence from what the learner knows, and teach it only when they ask; `learning next` brings it up in its turn.

## While you write code

Keep a session that writes the learner's project on the implementation. Teach or quiz there only when the learner asks, which works at any time in any session.

Offer one lesson on the implementation once it is finished and verified, and, in a project with pull requests, its pull request is open with checks passing. Merge only after the learner declines the lesson or says they are done with it. Name the change in the offer, with the request that starts the lesson in a new session, such as "Teach me the change in <pull request URL>". Give the lesson in the building session only when the learner asks.

## Lesson on a finished change

Read the finished change first.

1. Name the map concepts its code uses, by id from `learning show <subject> --json`, and read each one's status with `learning show <subject> <id> --json`.
2. Teach, in chunks of at most three, the concepts the record shows `unseen` or `shaky` and any `fluent` one whose review is due (`learning due --json`), by steps 2 and 3 of [Teach](#teach), with the change's code as the example.
3. Name every other concept in one sentence where it appears: a `fluent` one not due, one already taught in this conversation, or a prerequisite.
4. Explain a concept the code uses that the map lacks, and say it can't be quizzed yet.
5. Between chunks, hand over to [learning:quiz](../quiz/SKILL.md) for one debrief question the learner can skip. Go only as far as the learner wants.

## The record

Use only the tool's read commands. `learning:quiz` owns `learning ask`, `learning record` and `learning struggling`, so hand a learner who says they are struggling to it. Change the record repository only through the tool, and give a concept's status only as the tool prints it.
