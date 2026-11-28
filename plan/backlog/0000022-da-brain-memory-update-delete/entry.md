---
title: "Backlog Entry: 0000022 - da-brain memory update and delete"
summary: "Add core API routes and MCP tools to change or remove a stored memory."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000022 - da-brain memory update and delete

**Source feature:** 0000007-da-brain-core

**Source phase:** P2

**Deferral source:** deliberate scope decision

**Date filed:** 2026-11-28

---

## Problem

The core API has no route to update or delete a memory. The human can save a wrong or outdated memory and cannot correct it through Claude. The only fix is to edit `brain.db` and the vault file by hand. The `memories.updated_at` column equals `created_at` for every row until updates exist. The decision sits in `plan/current/scope.md` under "Out of Scope".

## Suggested Action

Add `PATCH` and `DELETE` routes for `/v1/memories/{id}` that go through the journal and the single writer. Add matching MCP tools. Keep the vault file and the search indexes in step with the database. Deleting a memory needs a migration proposal if it changes the schema, and the human must approve it.

## Why Deferred

Release 1 stores and searches memories. Correction needs its own design for the journal, the vault, and the chunk and vector rows that belong to a memory.
