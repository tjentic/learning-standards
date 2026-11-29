---
name: explain
description: Teach a concept from the learner's concept map, bridging from what they already know. Use when the learner asks to learn or understand something, or before a task that needs concepts they have not yet shown. Teaches only and records nothing.
---

# Explain a concept

Teach from the learner's concept map and the language's own teaching guide. This skill never writes: only an answer to a [quiz question](../quiz/SKILL.md) is evidence, so finishing an explanation proves nothing and records nothing.

## Run the tool

The tool is the `learning` command. If it is not on `PATH`, run it with
`uvx --from <plugin root>/packages/learning learning`, where the plugin root is two directories above the folder that holds this `SKILL.md`. Always pass `--json`. The subject is the language, such as `rust`. The tool finds the learner's record repository from their signed-in `gh`.

If the tool says the subject has no record, tell the learner it needs `learning start <subject> OWNER/REPO`. Do not create it for them.

## Teach

1. Find the concept. When the learner names a topic, run `learning show <subject> --json` and pick the concept that matches. When they only say they want to learn, run `learning next <subject> --json`.
2. Run `learning show <subject> <concept> --json`. Its `teaching` is the language's teaching guide and its `concept.approach`, when present, says how to teach this concept. Follow both. Its `progress.status` is what the record establishes: `unseen`, `shaky` or `fluent`.
3. Check each id in `concept.requires` with `learning show <subject> <id> --json`. Teach any prerequisite that is `unseen` or `shaky` first, by this same procedure.
4. Explain from the map's `references`, bridging from what the learner already knows as the teaching guide directs. Make every `concept.checks` text something the learner can now say or do. Those checks are what a quiz will judge, so teach to them and do not add others.
5. Offer a question with [learning:quiz](../quiz/SKILL.md). Do not ask one, judge an answer or give a status here.

## Before a task

When a task needs several concepts, name each one from the map, check its status, and teach the `unseen` and `shaky` ones before starting the task. Skip a `fluent` concept unless its review is due (`learning due --json`).

## Never

- Edit, create or delete a file in the record repository.
- Run `learning ask`, `learning record` or `learning struggling`. If the learner says they are struggling with a concept, hand over to `learning:quiz`, which owns recording.
- Tell the learner a concept is learned. Only the tool's status says so.
