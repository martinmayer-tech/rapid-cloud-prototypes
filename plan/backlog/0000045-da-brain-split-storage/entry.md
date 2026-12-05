---
title: "Backlog Entry: 0000045 - Split da-brain storage.py"
summary: "storage.py holds 684 lines, over the 300-line guideline."
status: "open"
priority: "low"
theme: "da-brain"
---
# Backlog Entry: 0000045 - Split da-brain storage.py

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P2

**Deferral source:** tech debt

**Date filed:** 2026-12-05

---

## Problem

`src/da-brain/da_brain/storage.py` holds 684 lines. The code quality standard sets a guideline of 300. Release 0.2.0 added the schema upgrade, extraction status, dedupe lookups, and the graph walk to the one class.

## Suggested Action

Split the module by concern while keeping one `Storage` facade:

- schema and migration
- interactions and extraction status
- memories and dedupe
- entity graph and expansion

## Why Deferred

A split touches every storage test and adds no behaviour. It fits a refactor-only feature better than a release.
