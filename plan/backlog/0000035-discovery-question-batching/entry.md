---
title: "Backlog Entry: 0000035 - Batch independent discovery questions"
summary: "Ask independent P0 design questions together, so discovery takes fewer turns."
status: "open"
priority: "medium"
theme: "pipeline"
---
# Backlog Entry: 0000035 - Batch independent discovery questions

**Source feature:** 0000007-da-brain-core

**Source phase:** P4

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-29

---

## Problem

Source: `plan/retrospectives/0000007-da-brain-core-2026-11-29.md`. P0 for 0000007 took 2,084 minutes of wall clock. The pack rule asks one question per reply. Many questions did not depend on each other, such as the latency target, the security defaults, and the run speed. The human also asked several side questions, which the single-question flow then had to repeat.

## Suggested Action

Add a repo instruction that lets P0 send independent closed decisions as one multi-question prompt, with each decision still confirmed by name. Keep single questions for decisions that depend on an earlier answer.

## Why Deferred

The change alters the coaching rule, so the human must agree to it before a run uses it.
