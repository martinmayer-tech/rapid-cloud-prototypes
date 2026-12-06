---
title: "Backlog Entry: 0000049 - Give each batch reviewer the whole changed path"
summary: "Cross-unit gaps surfaced only when one reviewer read the full path from input to storage."
status: "open"
priority: "medium"
theme: "pipeline"
---
# Backlog Entry: 0000049 - Give each batch reviewer the whole changed path

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P4

**Deferral source:** retrospective action

**Date filed:** 2026-12-06

---

## Problem

Source: `plan/retrospectives/0000037-da-brain-memory-capture-2026-12-06.md`. The batch 3 reviewer read U5, U6, and U8 together. It found two prompt-injection gaps and three extraction loss paths that crossed unit lines, such as the writer leaving an interaction `pending`. Each unit's own TDD track had passed.

## Suggested Action

Change the improvement loop in the implement skill. Each batch reviewer gets the data path the batch touches, from input to storage to output.

## Why Deferred

The change alters a pack skill, so the human must agree to it before a run uses it.
