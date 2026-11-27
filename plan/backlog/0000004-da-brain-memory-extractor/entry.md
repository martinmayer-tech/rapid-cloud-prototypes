---
title: "Backlog Entry: 0000004 - da-brain memory extractor"
summary: "Extract novel memories from each interaction with Claude Haiku 5.5, plus an SDK wrapper."
status: "open"
priority: "high"
theme: "da-brain"
---
# Backlog Entry: 0000004 - da-brain memory extractor

**Source feature:** none (human request)

**Source phase:** none (human request)

**Deferral source:** human request

**Date filed:** 2026-11-27

---

## Problem

Logged interactions hold facts, preferences, decisions, and entities, but nothing turns them into searchable memories.

## Suggested Action

- Extractor on the official `anthropic` Python SDK with model `claude-haiku-5-5`. It returns atomic memories through structured outputs.
- Deduplicate against stored memories by embedding similarity and store only novel items.
- `log_interaction` starts extraction in the background and returns at once.
- A CLI and API wrapper on the Anthropic SDK: it retrieves context with `search_brain`, asks Claude, then logs the pair.
- Tests stub the Claude call. No test needs `ANTHROPIC_API_KEY`.

Done when a test logs an interaction with a stubbed extractor and finds only the novel memories stored.

## Why Deferred

Charted as step 3 of initiative 0000001.
