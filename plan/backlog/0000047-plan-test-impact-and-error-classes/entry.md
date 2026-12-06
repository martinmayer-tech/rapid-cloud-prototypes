---
title: "Backlog Entry: 0000047 - Plan test impact for component tests and API error classes"
summary: "P1 missed two facts that P2 then reworked: a pinned health test and the transient API errors."
status: "open"
priority: "medium"
theme: "pipeline"
---
# Backlog Entry: 0000047 - Plan test impact for component tests and API error classes

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P2

**Deferral source:** postmortem action

**Date filed:** 2026-12-05

---

## Problem

Source: `plan/postmortems/2026-12-05-p2-rework-error-classes-and-pinned-health.md`. Two P2 reworks traced back to P1:

- REQ-001 sent every API error outside the credit cases to `failed`. A 408 or a plain 429 after the SDK retries then lost the interaction for good.
- The `## Test impact` table listed pack suites only. It missed `tests/test_core.py`, which pins the exact `/v1/health` body that REQ-003 changes.

## Suggested Action

Add two prompts to the plan skill's execution plan step:

- For each changed response shape, grep the component's own tests for exact-body assertions. Name each file in `## Test impact` and in a unit's writes.
- For each external API call, list its error classes: credit, auth, transient after retries, and permanent. Give each one an outcome in the requirement.

## Why Deferred

The change alters a pack skill, so the human must agree to it before a run uses it.
