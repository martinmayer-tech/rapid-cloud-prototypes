---
title: "Requirement: REQ-002 - Save a memory"
summary: "The save_memory tool stores a memory through the core API and mirrors it to the vault."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-002 - Save a memory

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-002
**Priority:** must-have

## User Story

As a Claude user, I tell Claude to save a fact, so that a later session can find it.

## Functional Requirements
- The MCP tool `save_memory(content, category, tags)` calls `POST /v1/memories` on the core API.
- `category` is one of `fact`, `preference`, `project`, or `decision`. `tags` is a list of strings and may be empty.
- The core journals the write and returns `202` with a queue id. The tool returns the queue id.
- The writer stores a `memories` row with `id`, `created_at`, `updated_at`, `category`, `content`, `source_interaction_id`, `importance_score`, and chunk embeddings.
- `source_interaction_id` is null for a direct save. `importance_score` defaults to 0.5.
- The writer then writes one vault file for the memory (see REQ-006).

## Acceptance Criteria
- [ ] AC-1: Memory stored (brief AC-4)
  - Given a running core with an empty brain
  - When `save_memory` runs with content "Use SQLite", category `decision`, and tags `["da-brain"]`
  - Then one `memories` row holds that content, category, and tag after the queue drains
- [ ] AC-2: Bad input rejected
  - Given a running core
  - When `save_memory` runs with an empty content or the category `other`
  - Then the tool returns an error that names the field
  - And no row and no journal entry exist for the call

## Dependencies
- REQ-009 (core service), REQ-006 (vault)

## Input Validation

- [ ] Input source: MCP tool arguments from the Claude client
- [ ] Allowed character pattern: any UTF-8 text for `content`. Tags match `[a-z0-9][a-z0-9-]{0,49}` after lower-casing. Other tags fail validation.
- [ ] maximum length: 32,000 characters for `content`, 20 tags. Longer input fails validation.
- [ ] Failure behaviour: return a tool error that names the field. Store nothing.
- [ ] Logging policy: raw value not logged. Logs hold the queue id and field name only.
