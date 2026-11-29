---
title: "Postmortem: 2026-11-29 - Build log check flags the P1 manifest"
summary: "A blameless record of why a failure got through earlier phases, and the actions that close the gap."
status: "closed"
---
# Postmortem: 2026-11-29 - Build log check flags the P1 manifest

> Path: `plan/postmortems/2026-11-29-build-log-check-p1-manifest.md`. Written by `ravintio-postmortem`.

**Trigger:** Blocked stop
**Feature:** 0000007-da-brain-core
**Date:** 2026-11-29

## Summary

Ship stopped because `build-log-check.mjs` reported that P2 started after its first artefact commit. The commit was the P1 component manifest, so the report was a false positive.

## Timeline

| Time | Event | Evidence |
|------|-------|----------|
| 2026-11-28T14:38:56Z | P1 committed the planned component manifest | commit `01298e5` |
| 2026-11-28T14:39 | P1 closed | `plan/current/build-log.md`, `Complete: P1` line |
| 2026-11-28T14:40:13Z | P2 opened its block | `plan/current/build-log.md`, P2 `Start` row |
| 2026-11-29T09:47 | Check 10 flagged the P2 start, and ship stopped | `plan/current/build-log.md`, `Blocked:` line |
| 2026-11-29T09:50 | The human chose to note the false positive and ship | `plan/current/build-log.md`, `Resolved:` line |

First missed chance to catch it: P1. The plan skill and check 10 disagree on which phase owns `src/{id}/component.yml`, and no check ran the build-log check before ship.

## 5 whys

1. Why did ship stop? Check 10 reported a P2 start later than the first P2 artefact commit.
2. Why did it see a P2 artefact before P2? It counts any path outside `plan/` and `docs/` as P2 work.
3. Why was a path outside those folders committed in P1? The plan skill makes P1 write `src/{id}/component.yml` for a new component.
4. Why do the two rules disagree? Check 10 assigns paths by folder, and the plan skill assigns the manifest by phase. No test covers a new-component run.
5. Why did it reach ship? The build-log check runs only at ship, so nothing flagged it during P1 or P2.

**Gap:** check 10 in `ravintio-zero/scripts/build-log-check.mjs` assigns `src/` paths to P2, against the plan skill's P1 manifest rule.

## Actions

| Type | Action | Status | Owner | Lives in | Verified by | Ref |
|------|--------|--------|-------|----------|-------------|-----|
| corrective | Note the false positive in the build log with the commit as evidence, as the human decided | done | the agent | `plan/current/build-log.md` | review of the build report | `3ea689a` |
| preventive | Report check 10 upstream, so it treats the P1 manifest as P1 work | filed | the human | `plan/backlog/0000034-pack-build-log-check-p1-manifest/entry.md` | the pack's build-log check tests | 0000034 |
| detective | none, because ship ran the check as designed and caught the mismatch before the archive | none | the agent | `ravintio-zero/scripts/build-log-check.mjs` | P4 Step 3 | none |
