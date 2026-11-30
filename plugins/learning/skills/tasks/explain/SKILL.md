---
name: explain
description: Teach a concept from the learner's concept map, bridging from what they already know. Use when the learner asks to learn or understand something, and whenever you are about to write code in a project that selects learning, to teach the concepts that piece of code uses before you write it. Teaches only and records nothing.
---

# Explain a concept

Teach from the learner's concept map and the language's own teaching guide. This skill never writes: only an answer to a [quiz question](../quiz/SKILL.md) is evidence, so finishing an explanation proves nothing and records nothing.

## Run the tool

The tool is the `learning` command. If it is not on `PATH`, run it with
`uvx --from "git+https://github.com/tjentic/learning-standards#subdirectory=packages/learning" learning`. Always pass `--json`. The subject is the language, such as `rust`. The tool finds the learner's record repository from their signed-in `gh`.

If the tool says the subject has no record, tell the learner it needs `learning start <subject> OWNER/REPO`. Do not create it for them.

## Teach

1. Find the concept. When the learner names a topic, run `learning show <subject> --json` and pick the concept that matches. When they only say they want to learn, run `learning next <subject> --json`.
2. Run `learning show <subject> <concept> --json`. Its `teaching` is the language's teaching guide and its `concept.approach`, when present, says how to teach this concept. Follow both. Its `progress.status` is what the record establishes: `unseen`, `shaky` or `fluent`.
3. Explain from the map's `references`, bridging from what the learner already knows as the teaching guide directs. Make every `concept.checks` text something the learner can now say or do. Those checks are what a quiz will judge, so teach to them and do not add others.
4. Offer a question with [learning:quiz](../quiz/SKILL.md). Do not ask one, judge an answer or give a status here.

Teach the concept asked about, not its prerequisites. Where the explanation leans on one, bridge it in a sentence from what the learner knows and teach it only if they ask. `learning next` brings each prerequisite up in the quiz in its turn. Why: on an empty record, teaching every `unseen` prerequisite first put about ten lessons, from `bindings` to `result`, before the concept that was asked about. Source: Tommy, 2026-11-30.

## While you write code

Write the learner's project one piece at a time, and teach each piece before you write it. A piece is what you write between two check-ins with the learner, such as one type and its tests.

1. Name the map concepts the piece's code will use, by id from `learning show <subject> --json`, and read each one's status with `learning show <subject> <id> --json`.
2. Teach the ones the record shows as `unseen` or `shaky`, and any `fluent` one whose review is due (`learning due --json`), by the steps above, with the code you are about to write as the example. Teach at most three in a piece; if more need teaching, split the piece. Why: an explanation has to be short enough that the learner can answer a question about it straight away. Source: Tommy, 2026-11-30.
3. Every other concept in the code only appears: name it in one sentence where it shows up. That covers a `fluent` concept whose review isn't due, a concept you already taught in this conversation, and a prerequisite. Don't stop the piece to teach a prerequisite. Why: the record shows nothing until the learner answers a question, so without this rule every piece would teach again what the last one taught, and stop for basics the quiz covers. Source: Tommy, 2026-11-30.
4. Teach in chat, never in code comments. Why: a comment becomes part of the project and outlives the lesson. Source: TJ Agents' C++ and .NET `learning` skills.
5. Name any concept the code uses that the map lacks. Explain it anyway, and say it can't be quizzed yet.
6. Write the piece. Then walk the learner through the change concept by concept, and hand over to [learning:quiz](../quiz/SKILL.md) for one debrief question.

## Never

- Edit, create or delete a file in the record repository.
- Run `learning ask`, `learning record` or `learning struggling`. If the learner says they are struggling with a concept, hand over to `learning:quiz`, which owns recording.
- Tell the learner a concept is learned. Only the tool's status says so.
