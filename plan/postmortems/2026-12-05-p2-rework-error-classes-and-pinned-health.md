---
title: "Postmortem: 2026-12-05 - P2 rework on error classes and a pinned health test"
summary: "A blameless record of why a failure got through earlier phases, and the actions that close the gap."
status: "open"
---
# Postmortem: 2026-12-05 - P2 rework on error classes and a pinned health test

> Path: `plan/postmortems/2026-12-05-p2-rework-error-classes-and-pinned-health.md`. Written by `ravintio-postmortem`.
> Blameless: a cause names a gap in a process, check, standard, or tool. Never name a person or an agent.
> Copy no credential from a log. Name the file and the line instead.

**Trigger:** P2 self-correction
**Feature:** 0000037-da-brain-memory-capture
**Date:** 2026-12-05

## Summary

P2 reworked two requirements. Under REQ-001, a 408 or a plain 429 after the SDK retries marked an interaction `failed` for good. Under REQ-009, a release 1 test pinned the old `/v1/health` body and failed once health gained `extraction`. P2 fixed both before P3, and the run lost no data.

## Timeline

| Time | Event | Evidence |
|------|-------|----------|
| 2026-11-29T21:43:59Z | P1 wrote REQ-001: any API error outside the credit cases sets `failed` | commit `02895bf`, `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/requirements/req-001-memory-extractor.md` |
| 2026-11-29T21:44:46Z | P1 wrote the execution plan. `## Test impact` lists pack suites only, and U7's writes omit `tests/test_core.py` | commit `7505802`, `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/execution-plan.md` |
| 2026-12-05T10:57:44Z | U5 built the extractor to REQ-001 as written | commit `e4f852f` |
| 2026-12-05T11:00:29Z | A review found the 408 and 429 loss path. REQ-001, ADR-0008, and the code now leave the interaction `pending` | commit `47bae36`, build-log `Rework: REQ-001` line |
| 2026-12-05T11:05:27Z | U7 added `extraction` to health. `test_req_009_health_reports_schema_and_pending_writes` failed | commit `f64cfe5`, `src/da-brain/tests/test_core.py` |
| 2026-12-05T11:09:56Z | The test now expects the extraction counts | commit `51e0283`, build-log `Rework: REQ-009` line |

First missed chance to catch it: P1. The requirement and the test impact table could have named both facts before any code existed.

## 5 whys

1. Why did P2 rework two requirements? The code followed the plan, and the plan was wrong in two places.
2. Why was the plan wrong? REQ-001 gave every non-credit API error one outcome. The test impact table did not list component tests that pin a changed response body.
3. Why did P1 miss them? The plan skill asks for a test impact table, but its prompts point at pack suites and fixtures. Nothing asks for the error classes of an external API.
4. Why did no P1 check catch it? The plan gate checks structure and prose, not whether a changed response shape meets an exact-body test.
5. Why does that matter? The plan skill has no step that maps API error classes or greps component tests for a changed response.

**Gap:** the plan skill's execution plan step has no prompt for API error classes or for component tests that pin a changed response body.

## Actions

| Type | Action | Status | Owner | Lives in | Verified by | Ref |
|------|--------|--------|-------|----------|-------------|-----|
| corrective | Leave 408 and plain 429 `pending`, and update the pinned health test | done | the agent | `src/da-brain/da_brain/extractor.py`, `src/da-brain/tests/test_core.py` | `tests/test_extractor.py`, full suite 451 passed | `47bae36`, `51e0283` |
| preventive | Add plan skill prompts for API error classes and for exact-body tests of a changed response | filed | the human | `plan/backlog/0000047-plan-test-impact-and-error-classes/entry.md` | review of the next execution plan | 0000047 |
| detective | The per-batch improvement review ran in this run and caught the REQ-001 gap before P3 | done | the agent | `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md` | the `Improve:` and `Rework:` lines | `47bae36` |
