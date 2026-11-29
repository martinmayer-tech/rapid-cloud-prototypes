---
title: "ADR 0005: da-brain hybrid search by rank fusion"
summary: "da-brain merges FTS5 and sqlite-vec ranks with reciprocal rank fusion at k = 60."
status: "accepted"
component: "da-brain"
version: "0.1.0"
---
# ADR-0005 - da-brain hybrid search by rank fusion

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Component:** da-brain
**File:** `docs/adr/0005-da-brain-hybrid-search.md`
**Date:** 2026-11-28

## Context

The brief asks for hybrid search across memories and interactions. FTS5 scores keyword matches with BM25. `sqlite-vec` scores vectors by distance. The two scores use different scales.

## Decision

- Run an FTS5 query and a `sqlite-vec` nearest-neighbour query, each for up to 50 candidates across memories and interactions.
- Merge by reciprocal rank fusion: each result scores the sum of `1 / (60 + rank)` over the lists it appears in.
- Collapse chunks to their parent row, keeping the best rank.
- Return the top `limit` results with `type`, `id`, `timestamp`, a snippet, and the fused score.
- If the query embedding fails, return keyword results only, marked `vector: false`.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| Weighted sum of normalised scores | Tunable | Needs weights that drift with data | Rank fusion needs no tuning |
| Vector search only | One query | Misses exact names and codes | The brief asks for hybrid search |
| Keyword search only | No embeddings | Misses meaning | The brief asks for hybrid search |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Defines the search ranking |

## Consequences

**Positive:**
- No weights to tune, and both kinds of match surface.
- Search degrades to keyword results when Azure is down.

**Negative:**
- Fused scores have no absolute meaning, so a cut-off by score is not possible.

**Risks:**
- A result strong in one list but absent from the other can rank below expectations. REQ-004 AC-1 pins an exact keyword match in the top 3.

## Related ADRs

- 0001 - depends-on: FTS5 and `sqlite-vec`
- 0004 - related-to: the query embedding

## Supersedes

- None

## Superseded By

- None
