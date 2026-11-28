---
title: "Requirement: REQ-003 - Log an interaction"
summary: "The log_interaction tool stores a request and answer pair through the queued core API."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-003 - Log an interaction

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-003
**Priority:** must-have

## User Story

As a Claude user, I have da-brain store each request and answer with a session id and tags, so that I lose nothing.

## Functional Requirements
- The MCP tool `log_interaction(request, output, tags, session_id)` calls `POST /v1/interactions`. `session_id` is optional. The adapter fills it with a per-process id when absent.
- The core journals the write, enqueues it, and returns `202` with a queue id, before any embedding.
- The writer stores an `interactions` row with `id`, `session_id`, `timestamp`, `user_request`, `assistant_output`, `tags`, and embeddings for its chunks.
- `GET /v1/queue/{id}` reports `queued`, `stored`, or `failed` for a queue id.

## Acceptance Criteria
- [ ] AC-1: Interaction stored (brief AC-5)
  - Given a running core
  - When `log_interaction` runs with a request, an output, tags, and a session id
  - Then one `interactions` row holds all four values, a UTC timestamp, and at least one embedding after the queue drains
- [ ] AC-2: Write queued while the writer is busy (brief AC-13)
  - Given a core whose writer a test hook holds
  - When `log_interaction` runs
  - Then the call returns `202` and a queue id within 1 second
  - And `search_brain` finds the interaction after the test releases the writer

## Dependencies
- REQ-009 (core service)

## Input Validation

- [ ] Input source: MCP tool arguments, or the hook client's payload (REQ-008)
- [ ] Allowed character pattern: any UTF-8 text for `request` and `output`. Tags as in REQ-002. `session_id` matches `[A-Za-z0-9_.:-]{1,128}`.
- [ ] maximum length: 200,000 characters each for `request` and `output`. Longer input fails validation.
- [ ] Failure behaviour: return a tool error that names the field. Store nothing.
- [ ] Logging policy: raw value not logged. Logs hold the queue id, session id, and lengths only.
