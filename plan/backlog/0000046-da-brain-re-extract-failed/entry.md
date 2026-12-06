---
title: "Backlog Entry: 0000046 - Re-extract failed da-brain interactions"
summary: "An interaction marked failed never gets another extraction."
status: "open"
priority: "low"
theme: "da-brain"
---
# Backlog Entry: 0000046 - Re-extract failed da-brain interactions

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P2

**Deferral source:** out of scope

**Date filed:** 2026-12-05

---

## Problem

The extractor marks an interaction `failed` after a refusal, a schema failure, or a non-credit 4xx. The writer does the same for an extraction it cannot store. Nothing sets the status back to `pending`. A later model or a fixed bug cannot recover those memories. The story map puts re-extraction out of scope for 0.2.0.

## Suggested Action

Add a CLI or MCP action that sets chosen `failed` interactions back to `pending`. Log the count only.

## Why Deferred

The 0.2.0 scope excludes it, and the failed count in health shows the size of the gap first.
