---
title: "Backlog Entry: 0000048 - Re-rate carried security findings when a feature automates their path"
summary: "P1 kept a carried finding at medium after the feature made it automatic, and P3 rated it high."
status: "open"
priority: "medium"
theme: "pipeline"
---
# Backlog Entry: 0000048 - Re-rate carried security findings when a feature automates their path

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P3

**Deferral source:** postmortem action

**Date filed:** 2026-12-05

---

## Problem

Source: `plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md`. Release 1 left finding S-003 open as backlog 0000028, rated medium. Release 2 added an extractor that turns any logged text into stored memories without review. P1 carried the risk as R-022 at medium and kept the fix deferred. The P3 security review rated the same path high as S-015 and stopped the run.

## Suggested Action

Add a plan skill step for each open security finding that a feature touches:

- Name the finding and the new path the feature adds to it.
- Re-rate likelihood and impact with that path in place.
- If the rating rises to high, put the mitigation in scope or ask the human to accept the risk at P1.

## Why Deferred

The change alters a pack skill, so the human must agree to it before a run uses it.
