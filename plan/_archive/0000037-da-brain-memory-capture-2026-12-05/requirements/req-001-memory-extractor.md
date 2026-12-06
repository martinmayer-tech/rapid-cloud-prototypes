---
title: "Requirement: REQ-001 - Background memory extractor"
summary: "The core extracts memories from each logged interaction with Haiku 5.5, deduplicates them, and stores each extraction once."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-001 - Background memory extractor

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-001
**Priority:** must-have

## User Story

As a Claude user, I have my interactions turned into memories in the background, so that the brain learns from every session.

## Functional Requirements
- A new interaction stores with `extraction_status` `pending`. `POST /v1/interactions` returns `202` without waiting for extraction.
- An extractor thread in the core takes `pending` interactions, oldest first, one at a time.
- It calls `claude-haiku-5-5` with structured output (`output_config.format`) and `output_config.effort` `low`.
- The JSON schema returns up to 10 memories, plus entities and relations (REQ-003).
- Each memory has `content`, a `category`, and an `importance_score` from 0 to 1. The categories are `fact`, `preference`, `project`, and `decision`.
- It drops a candidate whose embedding has cosine similarity of 0.92 or more to a stored memory or to an earlier candidate. When the embedder fails, it drops a candidate whose normalised text (lower case, single spaces, no edge punctuation) matches a stored memory.
- It journals one `extraction` entry per interaction, with request id `uuid5(interaction_id, "extraction")`.
- The writer stores an `extraction` entry in one transaction: the memories with `source_interaction_id`, their chunks, entities, relations, and the status `done`. It then writes one vault file per memory.
- A refusal (`stop_reason` `refusal`), output that fails the schema, or another non-credit 4xx other than 401 and 403 sets the status `failed` and logs `extraction_failed`.
- A 401 or 403 means a bad or revoked key. The extractor pauses every pending interaction, as for a missing key (REQ-002).
- A connection error, a timeout (408), a rate limit (429), or a 5xx after the SDK retries leaves the status `pending`. The extractor tries again on a later pass.
- `extraction_done` logs the interaction id and the memory count only.

## Acceptance Criteria
- [ ] AC-1: One extraction per interaction (brief AC-1)
  - Given a core with a stub Claude client that returns two novel memories
  - When the hook logs one interaction
  - Then the stub receives one call
  - And two memories store with `source_interaction_id`, a category, and a vault file
  - And the interaction's status is `done`
- [ ] AC-2: Duplicates never store (brief AC-2)
  - Given a stored memory and a fake embedder that scores a candidate at cosine 0.92 to it
  - When the extractor processes that candidate
  - Then no new memory stores
  - And a candidate at cosine 0.91 stores
- [ ] AC-3: Logging never waits, loses nothing, and doubles nothing (durability NFR)
  - Given a stub client that blocks for 5 seconds, or one that raises an error
  - When a client logs an interaction, and a `SIGKILL` stops the core after the journal write
  - And the core restarts
  - Then the `202` returns before the stub finishes
  - And the interaction stays stored
  - And each extracted memory stores exactly once

## Dependencies
- REQ-002 for the key and the pause rules.
- REQ-003 for the entity and relation storage.
- REQ-007 for the `extraction_status` column.
