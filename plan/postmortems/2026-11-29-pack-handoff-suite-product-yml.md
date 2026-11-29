---
title: "Postmortem: 2026-11-29 - Pack handoff suite fails after product.yml"
summary: "A blameless record of why a failure got through earlier phases, and the actions that close the gap."
status: "closed"
---
# Postmortem: 2026-11-29 - Pack handoff suite fails after product.yml

> Path: `plan/postmortems/2026-11-29-pack-handoff-suite-product-yml.md`. Written by `ravintio-postmortem`.

**Trigger:** Blocked stop
**Feature:** 0000007-da-brain-core
**Date:** 2026-11-29

## Summary

The P3 clean-clone pack suite showed `test-0000493-req-004-handoff-text.sh` as a new failure. P3 stopped until the human accepted it as inherited.

## Timeline

| Time | Event | Evidence |
|------|-------|----------|
| 2026-11-27T02:44:46Z | The baseline pack run started with no `product.yml` in the repo | `plan/current/build-log.md`, P0 baseline line |
| 2026-11-28T14:44:24Z | U1 added `product.yml` at the repo root | commit `5b87fb2` |
| 2026-11-28T15:13:00Z | The P3 clean-clone pack run started | `plan/current/build-log.md`, P3 block |
| 2026-11-28T15:26:58Z | The baseline check flagged the suite as new, and P3 stopped | `plan/current/build-log.md`, `Blocked:` line |
| 2026-11-29T09:32:43Z | The human accepted the suite as inherited | `plan/current/build-log.md`, `Resolved:` line |

First missed chance to catch it: U1 in P2. The execution plan's Test impact scan had no cause for a new repo-root file, so no suite ran after `product.yml` landed.

## 5 whys

1. Why did P3 stop? A pack suite failed that the baseline did not list.
2. Why did it fail? `repo_root` now found `product.yml`, so the suite compared `src/ravintio-zero/` with `ravintio-zero/`, and only one tree exists here.
3. Why did it pass before? With no `product.yml`, both paths were empty and the compare matched by accident.
4. Why did P2 not see it? The Test impact scan lists causes such as hook changes and path moves, but no cause for a new file at the repo root.
5. Why does that matter? A suite that keys on a repo-root marker changes behaviour when that marker appears. The pack's two-tree suite also lacks a guard for consumer repos.

**Gap:** the Test impact causes list has no entry for new repo-root marker files, and the two-tree suite has no consumer-repo guard.

## Actions

| Type | Action | Status | Owner | Lives in | Verified by | Ref |
|------|--------|--------|-------|----------|-------------|-----|
| corrective | Record the suite as inherited in `plan/current/baseline-failures.md`, as the human decided | done | the agent | `plan/current/baseline-failures.md` | `baseline-failures.mjs check` | `9d557ee` |
| preventive | Report the suite upstream, so it skips when `src/ravintio-zero/` is absent | filed | the human | `plan/backlog/0000031-pack-handoff-test-needs-source-tree/entry.md` | the pack suite in this repo | 0000031 |
| detective | none, because the P3 clean-clone baseline compare caught the failure as designed, before ship | none | the agent | `ravintio-zero/scripts/baseline-failures.mjs` | P3 | none |
