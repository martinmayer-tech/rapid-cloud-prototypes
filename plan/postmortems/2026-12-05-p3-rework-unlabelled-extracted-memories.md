---
title: "Postmortem: 2026-12-05 - P3 rework on unlabelled extracted memories"
summary: "A blameless record of why a failure got through earlier phases, and the actions that close the gap."
status: "open"
---
# Postmortem: 2026-12-05 - P3 rework on unlabelled extracted memories

> Path: `plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md`. Written by `ravintio-postmortem`.
> Blameless: a cause names a gap in a process, check, standard, or tool. Never name a person or an agent.
> Copy no credential from a log. Name the file and the line instead.

**Trigger:** Blocked stop
**Feature:** 0000037-da-brain-memory-capture
**Date:** 2026-12-05

## Summary

The P3 security review stopped the run on S-015, a high finding. Extracted memories reached search and recent context with no label, so planted text could steer later sessions. The human chose to mitigate, and P3 reworked REQ-003 before ship.

## Timeline

| Time | Event | Evidence |
|------|-------|----------|
| 2026-11-28T14:36:48Z | Release 1 left S-003 open as backlog 0000028, rated medium | commit `bc6e15b`, `plan/backlog/0000028-da-brain-untrusted-memory-labels/entry.md` |
| 2026-12-05T10:41:12Z | P1 carried the risk as R-022 at medium and left the MCP side to 0000028 | commit `d6ec809`, `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/risk-register.md` R-022 row |
| 2026-12-05T10:57:44Z | U5 added the extractor, which stores memories from any logged text | commit `e4f852f` |
| 2026-12-05T11:23:41Z | The security review rated the path high as S-015 | commit `21b67f3`, `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/security-report.md` |
| 2026-12-05T11:24:13Z | P3 stopped for the human | build-log `Blocked: P3` line |
| 2026-12-05T11:50:25Z | The human chose option 1, origin labels | build-log `Resolved: P3` line |
| 2026-12-05T11:56:28Z | Results carry `origin`, and recent context drops extracted preferences and decisions | commit `4280202` |

First missed chance to catch it: P1. The risk register could have re-rated R-022 once the extractor made the path automatic.

## 5 whys

1. Why did P3 stop? The security review found an unmitigated high finding, S-015.
2. Why was it unmitigated at P3? No requirement asked for provenance labels, and the fix stayed deferred to 0000028.
3. Why did no requirement ask for them? P1 carried R-022 at the medium rating that release 1 gave S-003.
4. Why did the rating stay at medium? The extractor raised the likelihood, but P1 has no step to re-rate a carried finding when a feature changes its path.
5. Why is there no such step? The plan skill reviews new risks, not open findings that a feature makes worse.

**Gap:** the plan skill has no step to re-rate an open security finding when a feature automates its path.

## Actions

| Type | Action | Status | Owner | Lives in | Verified by | Ref |
|------|--------|--------|-------|----------|-------------|-----|
| corrective | Label each result with `origin`, mark extracted memories unverified, and keep extracted preferences and decisions out of recent context | done | the agent | `src/da-brain/da_brain/search.py`, `src/da-brain/da_brain/storage.py`, `src/da-brain/da_brain/mcp_server.py`, `src/da-brain/da_brain/cli.py` | `tests/test_origin.py`, full suite 456 passed | `4280202` |
| preventive | Add a plan skill step that re-rates each open security finding a feature touches | filed | the human | `plan/backlog/0000048-plan-rerate-carried-security-findings/entry.md` | review of the next risk register | 0000048 |
| detective | The P3 security review traced the new path and stopped the run before ship | done | the agent | `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/security-report.md` | the `Blocked: P3` line | `21b67f3` |
