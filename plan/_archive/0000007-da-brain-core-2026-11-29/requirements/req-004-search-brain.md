---
title: "Requirement: REQ-004 - Search the brain"
summary: "Hybrid keyword and vector search over memories and interactions, with citations."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-004 - Search the brain

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-004
**Priority:** must-have

## User Story

As a Claude user, I let Claude search my past memories and interactions by meaning and keyword, so that it knows my context.

## Functional Requirements
- The MCP tool `search_brain(query, limit)` calls `GET /v1/search`. `limit` defaults to 10, with a maximum of 50.
- The core ranks FTS5 matches and `sqlite-vec` nearest neighbours separately, then merges them by reciprocal rank fusion with `k = 60`.
- Each result holds `type` (`memory` or `interaction`), `id`, `timestamp`, a text snippet, and the fused score.
- A row with no embedding still appears through keyword search.
- If the embedder fails for the query, the core returns keyword results only and marks the response `vector: false`.
- At start, the writer embeds every chunk that lacks an embedding.

## Acceptance Criteria
- [ ] AC-1: Ranked results with citations (brief AC-6)
  - Given a brain seeded with 50 fixed memories and interactions through the fake embedder
  - When `search_brain` runs with a word that appears exactly in one memory
  - Then that memory ranks in the top 3
  - And every result has a type, id, and timestamp
- [ ] AC-2: Keyword search without vectors
  - Given the embedder fails for every call
  - When a test saves a memory and searches for one of its words
  - Then the search returns the memory with `vector: false`
- [ ] AC-3: Missing embeddings filled at start (brief AC-12, embedding part)
  - Given a stored row with no embedding because the embedder failed
  - When the core restarts with a working embedder
  - Then the row has an embedding and vector search finds it

## Dependencies
- REQ-009 (core service), REQ-002, REQ-003
