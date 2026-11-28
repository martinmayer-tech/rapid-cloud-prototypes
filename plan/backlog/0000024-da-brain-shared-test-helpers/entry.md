---
title: "Backlog Entry: 0000024 - da-brain shared test helpers"
summary: "Move the duplicated core start and stop helpers in the da-brain tests into one shared module."
status: "open"
priority: "low"
theme: "da-brain"
---
# Backlog Entry: 0000024 - da-brain shared test helpers

**Source feature:** 0000007-da-brain-core

**Source phase:** P2

**Deferral source:** tech debt

**Date filed:** 2026-11-28

---

## Problem

Several test files start and stop a real core process with their own helper code. `tests/test_client.py`, `tests/test_mcp.py`, and `tests/test_hook.py` each carry a copy of the code that finds and stops stray cores. `tests/test_durability.py` has its own `start_core` fixture. A change to the start logic, such as a new environment variable, needs an edit in each file.

## Suggested Action

Move the helpers into `tests/conftest.py` or a `tests/helpers.py` module and import them. Keep each test file's own fixtures for data. Run the whole suite to confirm no test changes behaviour.

## Why Deferred

Separate units wrote the files in parallel. A shared module would have tied them together mid-run. The duplication does not affect behaviour.
