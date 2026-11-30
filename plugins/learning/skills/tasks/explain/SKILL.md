---
name: explain
description: Teach a concept from the learner's concept map, bridging from what they already know. Use when the learner asks to learn or understand something or for a lesson on a finished change, and when you have finished and verified an implementation in a project that selects learning, to offer that lesson. Never use it unasked to teach while you write the code. Teaches only and records nothing.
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
4. Offer a question with [learning:quiz](../quiz/SKILL.md), unless you are writing the learner's project in this session. Do not ask one, judge an answer or give a status here.

Teach the concept asked about, not its prerequisites. Where the explanation leans on one, bridge it in a sentence from what the learner knows and teach it only if they ask. `learning next` brings each prerequisite up in the quiz in its turn. Why: on an empty record, teaching every `unseen` prerequisite first put about ten lessons, from `bindings` to `result`, before the concept that was asked about. Source: Tommy, 2026-11-30.

Teach in chat, never in code comments. Why: a comment becomes part of the project and outlives the lesson. Source: TJ Agents' C++ and .NET `learning` skills.

## While you write code

While you write the learner's project, don't teach, quiz or stop for learning: keep the session on the implementation. A request the learner makes to have something explained or to be quizzed still works, at any time and in any session. Why: learning stops slow the build, lessons and follow-up questions fill the building session's context, and core design code needs your whole attention on getting it right. Source: Tommy, 2026-11-30.

When the implementation is finished and verified, offer the learner one lesson on it. In a project that uses pull requests, offer it once the pull request is open with its checks passing, and don't merge it until the learner declines the lesson or says they are done with it. Why: they get the complete change to read, and what they find can still change the code. Source: Tommy, 2026-11-30.

The lesson runs in a new session with fresh context that reads the finished change, never in the session that built it unless the learner asks for it there. In the offer, name the change and give the request that starts the lesson in a new session, such as "Teach me the change in <pull request URL>". Why: the lesson stays out of the building session's context and works from the change as it is. Source: Tommy, 2026-11-30.

## Lesson on a finished change

Read the finished change first.

1. Name the map concepts its code uses, by id from `learning show <subject> --json`, and read each one's status with `learning show <subject> <id> --json`.
2. Walk the change in chunks of at most three concepts to teach: those the record shows as `unseen` or `shaky`, and any `fluent` one whose review is due (`learning due --json`). Teach them by steps 2 and 3 of [Teach](#teach), with the change's code as the example. Why: an explanation has to be short enough that the learner can answer a question about it straight away. Source: Tommy, 2026-11-30.
3. Every other concept in the code only appears: name it in one sentence where it shows up. That covers a `fluent` concept whose review isn't due, a concept you already taught in this conversation, and a prerequisite. Don't stop the lesson to teach a prerequisite. Why: the record shows nothing until the learner answers a question, so without this rule every chunk would teach again what the last one taught, and stop for basics the quiz covers. Source: Tommy, 2026-11-30.
4. Name any concept the code uses that the map lacks. Explain it anyway, and say it can't be quizzed yet.
5. After a chunk, never in the middle of one, hand over to [learning:quiz](../quiz/SKILL.md) for one debrief question, which the learner can skip. Go on only as far as the learner wants. Why: a question waits until its explanation is complete, and the learner decides how much to learn from a change. Source: Tommy, 2026-11-30.

## Never

- Edit, create or delete a file in the record repository.
- Run `learning ask`, `learning record` or `learning struggling`. If the learner says they are struggling with a concept, hand over to `learning:quiz`, which owns recording.
- Tell the learner a concept is learned. Only the tool's status says so.
