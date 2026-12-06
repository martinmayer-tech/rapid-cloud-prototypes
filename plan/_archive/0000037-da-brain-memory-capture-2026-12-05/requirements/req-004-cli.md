---
title: "Requirement: REQ-004 - da-brain CLI"
summary: "da-brain ask answers a question with brain context on Opus 5.5, and da-brain status shows extraction counts."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-004 - da-brain CLI

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-004
**Priority:** should-have

## User Story

As the human, I ask a question from the terminal and get an answer that uses my brain.

## Functional Requirements
- A console script `da-brain` has two subcommands: `ask QUESTION` and `status`.
- `ask` starts the core if needed and calls `/v1/search` with `limit` 5 and `expand` true.
- It sends the question and the results to `claude-opus-5-5`, with the results labelled as stored data.
- The request uses `thinking` `{type: "adaptive"}`, effort `medium`, and streaming with the final message.
- It turns on server-side fallbacks: beta `server-side-fallback-2026-07-01` with `fallbacks` `"default"`.
- It prints the answer text, a `Sources:` line with the ids of every search result, and a `Model:` line to stdout.
- It then logs the question and answer through `POST /v1/interactions`, with tag `cli` and session id `cli-{date}`.
- Exit codes:
  - 0: an answer
  - 1: any other error, including a usage error
  - 2: a missing key
  - 3: a credit error, as REQ-002 defines it
  - 4: a refusal after fallbacks
  - 5: the core is unavailable
- If the log write fails after an answer, the CLI warns on stderr and still exits 0.
- Each failure prints one line to stderr that names the cause and never the key.
- `status` prints the schema version, counts of `pending`, `paused`, `failed`, and `done` interactions from `/v1/health`, and whether a key exists, as `key: present` or `key: missing`.

## Acceptance Criteria
- [ ] AC-1: Ask answers and logs (brief AC-7)
  - Given a core with stored memories and a stub Claude client that returns an answer
  - When `da-brain ask "what stack does da-brain use"` runs
  - Then the stub receives the top results as context and the model `claude-opus-5-5`
  - And stdout holds the answer, the exit code is 0, and one interaction tagged `cli` stores
- [ ] AC-2: Clear failures (brief AC-8)
  - Given a missing key, a stub credit error, and a stub refusal
  - When `da-brain ask` runs once for each
  - Then the exit codes are 2, 3, and 4, each stderr line names its cause
  - And no interaction stores
- [ ] AC-3: Status
  - Given interactions in each status and no key
  - When `da-brain status` runs
  - Then it prints each count and `key: missing`, and exits 0

## Dependencies
- REQ-002 for the key provider and the credit error test.
- REQ-003 for expanded search.
