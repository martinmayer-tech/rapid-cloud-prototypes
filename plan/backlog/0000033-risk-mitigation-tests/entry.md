---
title: "Backlog Entry: 0000033 - Tests for risk register mitigations"
summary: "Check that each mitigation the risk register promises has a test."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000033 - Tests for risk register mitigations

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-29

---

## Problem

The risk register promised a log line for the `sqlite-vec` fallback (R-001) and log hygiene (R-006). No test covered the fallback log or the MCP adapter's stderr. P3 found both gaps only by running the software.

## Suggested Action

In P1, map each risk mitigation that code delivers to a requirement or a named test. Add a consistency check that flags a mitigation with no test.

## Why Deferred

The change touches the plan skill and the consistency check, which belong to the pack.
