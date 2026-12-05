---
title: "Requirement: REQ-003 - Entity graph and expanded search"
summary: "Entities and relations store with normalised names, and search can expand through shared entities."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-003 - Entity graph and expanded search

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-003
**Priority:** must-have

## User Story

As a Claude user, I let Claude find memories linked through shared entities, so that related context surfaces.

## Functional Requirements
- The extraction schema returns entities per memory, each with `name` and `type`. The types are `person`, `project`, `tool`, `organisation`, `place`, and `other`.
- It returns relations as subject, predicate, and object names.
- A normalised name is lower case, with edge whitespace removed and inner whitespace collapsed to one space. An entity stores once per normalised name, keeping the first spelling and type.
- Each memory links to its entities in `memory_entities`. A relation stores once per subject, predicate, and object, with `source_memory_id`.
- `GET /v1/search` gains `expand` (boolean, default false) and `hops` (1 to 3, default 2). The core checks `hops` whenever a request sends it, even with `expand` false. With `expand` true, the core runs hybrid search first. A breadth-first walk then follows memory to entity to memory links, up to `hops` steps from each memory hit. It runs one query per hop and keeps a visited set.
- Each expanded result carries `hops` (its distance) and `via` (the names of the shared entities on the path). Expanded memories rank after the direct hits, by distance and then importance. The total stays within `limit`.
- The MCP tool `search_brain` gains `expand` and `hops` and passes them on.
- Every search result carries `origin`. The value is `saved` for a saved memory, `extracted` for an extractor memory, and `logged` for an interaction (S-015, 4280202).
- Recent context leaves out extracted memories with category `preference` or `decision`, so planted text cannot pass as a confirmed preference. Each remaining memory carries `origin` (S-015).
- The MCP adapter prefixes each memory snippet from `search_brain` with `(extracted, unverified) ` or `(saved) `. Each `brain://recent-context` line carries the same label (S-015).

## Acceptance Criteria
- [ ] AC-1: Normalised entities and relations (brief AC-5)
  - Given extractions that name "Azure  OpenAI" and "azure openai"
  - When both store
  - Then one entity row exists, with the first spelling
  - And both memories link to it, and each relation stores once
- [ ] AC-2: Two-hop expansion (brief AC-6)
  - Given memory A links to entity X, memory B links to X and Y, and memory C links to Y only
  - And only A matches the query
  - When `search_brain` runs with `expand` true and `hops` 2
  - Then C is in the results with `hops` 2 and `via` naming X and Y
  - And with `expand` false, C is absent
- [ ] AC-3: Hops bound
  - Given the same data
  - When `hops` is 0 or 4
  - Then the core returns `422` naming the `hops` field

## Dependencies
- REQ-001 for extraction output.
- REQ-007 for the graph tables.
