---
title: "Backlog Entry: 0000042 - Leave room for graph expansion in search"
summary: "A working embedder fills the search limit with direct hits, so expansion adds nothing."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000042 - Leave room for graph expansion in search

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P2

**Deferral source:** discovered mid-flight

**Date filed:** 2026-12-05

---

## Problem

`hybrid_search` fills `limit` with direct hits first. Expansion only fills the room left over. Vector search has no similarity cutoff. With a working embedder and at least `limit` chunks, every search returns `limit` direct hits and no expanded ones. `da-brain ask` searches with `limit=5` and `expand=true`, so it rarely sees a linked memory. The batch 3 reviewer found this. The tests cover expansion only through a failed embedder.

## Suggested Action

Pick one of these and record it in an ADR:

- Reserve a share of `limit` for expanded hits, such as 2 of 5.
- Drop direct hits below a similarity floor before expansion runs.
- Let the CLI ask for a larger limit and trim after ranking.

## Why Deferred

REQ-003 states the current rule. A change alters the search contract, so the human should choose the rule.
