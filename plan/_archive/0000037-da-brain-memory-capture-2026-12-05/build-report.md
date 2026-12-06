---
title: "Build Report - 0000037-da-brain-memory-capture"
summary: "Build assessment for the da-brain 0.2.0 run, from the archived build log."
---
# Build Report - 0000037-da-brain-memory-capture

**Run speed:** standard
**Run mode:** autonomous

## Phases

| Phase | Wall clock (minutes) | Agents | Tier | Parallel batches |
|-------|----------------------|--------|------|------------------|
| P0 Discovery | 121 | 0 | primary | 0 |
| P1 Plan | 8 | 0 | primary | 0 |
| P2 Implement | 34 | 11 | primary and cheaper | 5 |
| P3 Validate and Accept | 41 | 5 | primary and cheaper | 2 |
| P4 Ship | 0 at Step 3, before the archive | 0 | primary | 0 |

The P3 wall clock ends before the S-015 decision. The wait for the human after that stop falls between the P3 and P4 blocks. The run spanned two days, with a break between P1 and P2.

## Parallelism

- P2 ran the execution plan's five batches. Each code unit ran as one TDD-track agent. One reviewer ran per batch, and two docs agents ran side by side for U9.
- P2 started U8 one batch early, a recorded departure.
- P3 ran execution verification, the security review, and the docs edit pass as three agents, beside the clean-clone pack suite.
- P1 and P4 ran in sequence, with no agents.

## Self-corrections

| Rework | Check | Avoidable |
|--------|-------|-----------|
| REQ-001 | The batch 3 review found that a 408 or a plain 429 marked an interaction `failed` for good | Yes. P1 gave every non-credit API error one outcome. |
| REQ-009 | A release 1 health test pinned the old body | Yes. The test impact table listed pack suites only. |
| REQ-003 | Security finding S-015, a high stop | Yes. P1 kept a carried finding at medium after extraction made it automatic. |

The batch 3 review also drove eight improvement fixes, among them two prompt-injection gaps and three extraction loss paths. These count as improvements, not reworks.

## Improvement suggestions

- P0: none.
- P1: list each external API's error classes, grep component tests for changed response bodies (entry 0000047), and re-rate open findings a feature touches (entry 0000048).
- P2: give each batch reviewer the whole changed path, because the cross-unit gaps surfaced there.
- P3: run `pip-audit` with a standing permission, so the dependency audit does not depend on a session decision.
- P4: check 10 of `build-log-check.mjs` still misreads the P1 manifest (entry 0000034).

## Postmortems

- `plan/postmortems/2026-12-05-p2-rework-error-classes-and-pinned-health.md`
- `plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md`
- `plan/postmortems/2026-11-29-build-log-check-p1-manifest.md`, cited again for the P4 stop

## Inherited failures

The pack suite fails 78 suites on the base commit. `baseline-failures.md` in this folder lists each one. All come from the vendored pack, not from da-brain.

- Two expected failures from REQ-006, accepted in Q-001: `test-0000378-req-001-version-files.sh` and `test-0000420-req-001-optional-version-files.sh`. The pack source needs the same `version-files.txt` fix (R-017).
- Offer: one backlog entry per inherited suite. Most are pack self-tests that need the pack's source tree or `pwsh`, so one upstream report covers them better.

## Build log check

`build-log-check.mjs` reports one finding: check 10 sees a late P2 start. The human accepted it as a false positive on 2026-12-06 (entry 0000034).

## Workflow governance

| Metric | Value | Threshold | Result |
|--------|-------|-----------|--------|
| Rework loops per requirement (highest) | 1 (REQ-001) | 2 | ok |
| `Blocked:` stops | 2 | 1 | breach |
| Mid-pipeline design changes | 0 | 1 | ok |
| Human corrections at gates | 0 | 2 | ok |
| Longest CI run (seconds) | 0 | 420 | ok |

Breaches: 1. The gate reports and does not block. Counts come from marker lines only.

## Dispatch by class and tier

| Class | Tier | Units | Rework |
|-------|------|-------|--------|
| code | primary | 7 | 0 |
| config | inline | 1 | 0 |
| content | inline | 1 | 0 |
| docs | primary | 1 | 0 |
| unclassified | unclassified | 0 | 3 |

Retrospective: plan/retrospectives/0000037-da-brain-memory-capture-2026-12-06.md
