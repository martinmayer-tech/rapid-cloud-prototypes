---
title: "Postmortem: 2026-11-29 - P3 rework on lint and log hygiene"
summary: "A blameless record of why a failure got through earlier phases, and the actions that close the gap."
status: "closed"
---
# Postmortem: 2026-11-29 - P3 rework on lint and log hygiene

> Path: `plan/postmortems/2026-11-29-p3-rework-lint-and-log-hygiene.md`. Written by `ravintio-postmortem`.

**Trigger:** P2 self-correction
**Feature:** 0000007-da-brain-core
**Date:** 2026-11-29

## Summary

P3 reworked REQ-004 and REQ-009 in three cycles. It fixed lint findings, search text in the MCP adapter's stderr, and a missing fallback log line. It also fixed a core start that a module in the caller's folder could shadow. Each defect sat in code that P2 had marked green.

## Timeline

| Time | Event | Evidence |
|------|-------|----------|
| 2026-11-28T15:12:40Z | P2 closed with 252 tests passing | `plan/current/build-log.md`, `Complete: P2` line |
| 2026-11-28T15:14:53Z | Cycle 1 fixed 12 lint findings | commit `11992cd` |
| 2026-11-28T15:17:10Z | Cycle 2 fixed search text in the adapter's stderr, found by running the software | commit `67ca834` |
| 2026-11-28T15:22:43Z | Cycle 3 added the fallback log line and the safe core start, from the security review | commit `6728a6c` |

First missed chance to catch it: P1. The plan declared no linter, and mapped no risk mitigation to a test.

## 5 whys

1. Why did P3 rework passing code? P3 found defects that no P2 test covered.
2. Why did no test cover them? The tests checked behaviour through the API, not lint, log output from libraries, or how the process starts.
3. Why not lint? The stack declaration in `plan/current/design.md` named no linter, so P2 had no lint step.
4. Why not the log line and the stderr? The risk register promised them, but P1 mapped no risk mitigation to a requirement or test.
5. Why does P1 allow that? The plan skill requires tests for requirements, not for mitigations in the risk register.

**Gap:** the plan phase does not trace risk mitigations to tests, and the stack had no declared linter.

## Actions

| Type | Action | Status | Owner | Lives in | Verified by | Ref |
|------|--------|--------|-------|----------|-------------|-----|
| corrective | Fix the lint findings, the stderr leak, the fallback log, and the core start | done | the agent | `src/da-brain/da_brain/` | 255 tests and `ruff check` | `11992cd`, `67ca834`, `6728a6c` |
| preventive | Trace each code mitigation in the risk register to a test at P1 | filed | the human | `plan/backlog/0000033-risk-mitigation-tests/entry.md` | the consistency check | 0000033 |
| detective | Run `ruff` in P2 and CI for Python prototypes | filed | the human | `plan/backlog/0000032-python-lint-in-the-stack/entry.md` | the CI lint step | 0000032 |
