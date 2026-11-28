---
title: "Backlog Entry: 0000025 - da-brain Azure login log hint"
summary: "Make the core log name az login when Azure sign-in fails, as the design says."
status: "open"
priority: "low"
theme: "da-brain"
---
# Backlog Entry: 0000025 - da-brain Azure login log hint

**Source feature:** 0000007-da-brain-core

**Source phase:** P2

**Deferral source:** tech debt

**Date filed:** 2026-11-28

---

## Problem

`plan/current/design.md` says a warning names `az login` when Azure auth fails. Risk R-004 repeats this. The code does not. The writer logs `event=embedding_failed` with counts only (`src/da-brain/da_brain/writer.py`), and no code path writes the words `az login`. The human must read the run guide to learn that an expired login stops vectors.

## Suggested Action

When `AzureEmbedder` fails at sign-in, raise an `EmbeddingError` subclass for auth. Let the writer log a warning with a fixed hint that names `az login`. Keep request text out of the line.

## Why Deferred

Rows still store, and keyword search still works after the login expires. The run guide covers the fix. The change touches the embedder and the writer, so it needs its own tests.
