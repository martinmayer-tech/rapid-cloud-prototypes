---
title: "Backlog Entry: 0000034 - Build log check counts the P1 manifest as P2 work"
summary: "Check 10 of build-log-check flags a P1 component manifest commit as a late P2 start."
status: "open"
priority: "low"
theme: "pack-upstream"
---
# Backlog Entry: 0000034 - Build log check counts the P1 manifest as P2 work

**Source feature:** 0000007-da-brain-core

**Source phase:** P4

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-29

---

## Problem

The plan skill tells P1 to write `src/{component-id}/component.yml` for a new component. Check 10 of `ravintio-zero/scripts/build-log-check.mjs` counts any path outside `plan/` and `docs/` as a P2 artefact. In 0000007, P1 committed the manifest at 14:38:56 (`01298e5`), and P2 started at 14:40:13. The check reported a late P2 start that did not happen.

## Suggested Action

Report it to the RAVINTIO Zero pack upstream. Check 10 should treat `src/*/component.yml` as a P1 artefact, or skip commits made before the P1 `Complete:` line.

## Why Deferred

The fix is a pack edit, outside this repo's component paths. On 2026-11-29 the human chose to note the false positive and ship.
