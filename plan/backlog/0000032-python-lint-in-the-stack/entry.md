---
title: "Backlog Entry: 0000032 - Python lint in the stack"
summary: "Declare a Python linter, so lint runs in P2 and CI."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000032 - Python lint in the stack

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-29

---

## Problem

The da-brain stack declared no linter. P3 ran `ruff` through `uvx` and found 12 findings in code that P2 had marked green. CI runs only `pytest`.

## Suggested Action

Add `ruff` as a dev dependency with a project config, and run `uv run ruff check` in `.github/workflows/da-brain.yml`. This needs the human to approve `ruff` as a new dependency.

## Why Deferred

Adding `ruff` is a new dependency, and the approved list does not hold it.
