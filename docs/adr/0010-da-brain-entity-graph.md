---
title: "ADR 0010: da-brain entity graph in SQLite"
summary: "The core owns entity, link, and relation tables in brain.db and expands search with a breadth-first walk up to 3 hops."
status: "accepted"
component: "da-brain"
version: "0.2.0"
---
# ADR-0010 - da-brain entity graph in SQLite

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Component:** da-brain
**File:** `docs/adr/0010-da-brain-entity-graph.md`
**Date:** 2026-11-29

## Context

US-003 asks Claude to find memories linked through shared people, projects, and tools. The graph is small: one person, about 10,000 interactions. ADR-0002 names the core service as owner of every table in `brain.db`.

## Decision

- Add `entities`, `memory_entities`, and `relations` to `brain.db`, as the approved schema v2 proposal sets out.
- The core service owns the new tables. No other process writes them. This extends ADR-0002.
- Entities key on a normalised name. The first spelling and type stay.
- `GET /v1/search` and `search_brain` gain `expand` (default false) and `hops` (1 to 3, default 2).
- Expansion walks breadth-first from the memory hits through `memory_entities`. It runs one query per hop and keeps a visited set, so a hub entity cannot multiply the paths. Each memory keeps its first path. A single `WITH RECURSIVE` query grew exponentially through a hub, so the walk replaced it in P2.
- Expanded memories rank after direct hits, by hop count and then importance, within `limit`.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| A graph database such as Kuzu or Neo4j | Rich queries | A new dependency and a second store | Not on the approved list, and SQLite handles the size |
| JSON entity lists on each memory | No new tables | Slow joins and no shared entity rows | Expansion needs an index on entity |
| Embedding-only similarity | Nothing new to store | Misses links that share a name but not meaning | US-003 asks for shared entities |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Three tables, storage methods, a search option, and an MCP parameter |

## Consequences

**Positive:**
- One file holds all data, so backup and ownership stay in one place.
- Expansion is off by default, so release 1 search results do not change.

**Negative:**
- Normalised names merge different things with the same name.

**Risks:**
- A dense graph slows expansion (R-021).

## Related ADRs

- ADR-0002 - extends
- ADR-0005 - extends
