---
title: "Backlog Entry: 0000028 - da-brain untrusted memory labels"
summary: "Label stored text as untrusted when the tools return it to Claude."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000028 - da-brain untrusted memory labels

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-28

---

## Problem

Security finding S-003. `search_brain` and `brain://recent-context` return stored text with no label (`src/da-brain/da_brain/search.py`, `src/da-brain/da_brain/mcp_server.py`). A memory that holds instructions could steer a later session, a stored prompt injection.

## Suggested Action

Wrap returned text in a clear marker that marks it as stored user data, not instructions. Add a test with an injection string.

## Why Deferred

One person writes and reads the brain, so the source of stored text is the human's own sessions. The label needs care so it does not harm search quality.
