---
title: "Backlog Entry: 0000029 - da-brain request resource limits"
summary: "Bound request bodies, JSON depth, the write queue, and query terms."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000029 - da-brain request resource limits

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-28

---

## Problem

Security findings S-004 to S-007. The core reads a whole request body before any size check (`src/da-brain/da_brain/core.py`), and a 150 MB body raised memory to 510 MB. Deep JSON gives a bare 500 from a RecursionError. The queue and journal have no bound. A 660-term query held the storage lock for 1.3 seconds.

## Suggested Action

Reject bodies above about 1 MB from the Content-Length header and a streamed count. Catch RecursionError as a 422. Cap the journal and return 503 when full. Cap query terms at about 64.

## Why Deferred

Only local processes of the same user can reach the core, so these limit accidents more than attacks. Each limit needs a test.
