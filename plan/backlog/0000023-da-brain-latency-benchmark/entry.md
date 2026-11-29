---
title: "Backlog Entry: 0000023 - da-brain latency benchmark"
summary: "Set a latency target for da-brain and add a benchmark that measures it."
status: "open"
priority: "low"
theme: "da-brain"
---
# Backlog Entry: 0000023 - da-brain latency benchmark

**Source feature:** 0000007-da-brain-core

**Source phase:** P2

**Deferral source:** deliberate scope decision

**Date filed:** 2026-11-28

---

## Problem

The design has no latency target, and no test measures how long a search or a write acknowledgement takes. The human deferred the target on 2026-11-28 (`plan/current/design.md`, `plan/current/scope.md`, NFR-005). The test suite checks that a write returns `202` while a test holds the writer back, but it records no timings.

## Suggested Action

Agree targets for `search_brain` and for the `202` reply, with a brain of about 10,000 rows. Add a benchmark under `src/da-brain/tests/` that uses the fake embedder and reports the 50th and 95th percentile. Check the Python fallback table `chunk_vec_py` too, because it scans every vector.

## Why Deferred

The human chose to defer it. Nothing blocks on it, and one person on one Mac sees no load.
