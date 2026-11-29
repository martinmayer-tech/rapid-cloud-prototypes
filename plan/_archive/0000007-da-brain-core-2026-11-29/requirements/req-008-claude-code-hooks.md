---
title: "Requirement: REQ-008 - Claude Code capture hooks"
summary: "A hook client logs each Claude Code turn and never blocks it."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-008 - Claude Code capture hooks

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-008
**Priority:** should-have

## User Story

As a Claude Code user, hooks log every turn, so that capture does not depend on the model.

## Functional Requirements
- The console script `da-brain-hook` reads a Claude Code hook payload as JSON on stdin.
- On `UserPromptSubmit`, it saves the prompt and session id to `pending/{session_id}.json` in the data folder.
- On `Stop`, it reads the pending prompt, reads the last assistant message from the payload's `transcript_path`, and calls `POST /v1/interactions` with both.
- It starts the core if none runs, as the MCP adapter does.
- On any error it writes one line to stderr and exits 0.
- `docs/da-brain/claude-code-hooks.json` holds the `hooks` settings snippet for the human to merge.

## Acceptance Criteria
- [ ] AC-1: One turn logged (brief AC-9)
  - Given a running core and a sample transcript file
  - When `da-brain-hook` receives a `UserPromptSubmit` payload, then a `Stop` payload for the same session
  - Then one `interactions` row holds the prompt and the last assistant message
- [ ] AC-2: Hook never blocks
  - Given no core can start, or the payload is not JSON
  - When `da-brain-hook` runs
  - Then it exits 0 within 5 seconds and writes one line to stderr

## Dependencies
- REQ-003, REQ-009

## Input Validation

- [ ] Input source: hook stdin fields `hook_event_name`, `session_id`, `prompt`, and `transcript_path`
- [ ] Allowed character pattern: `session_id` matches `[A-Za-z0-9_.:-]{1,128}`. `transcript_path` must be an absolute path to an existing regular file.
- [ ] maximum length: 1 MB of stdin. The hook reads the last 2 MB of the transcript only.
- [ ] Failure behaviour: exit with code 0 and one stderr line
- [ ] Logging policy: raw value not logged. The stderr line names the error class only.
