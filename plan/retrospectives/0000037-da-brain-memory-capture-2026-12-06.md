---
title: "Retrospective: 2026-12-06 - da-brain memory capture"
summary: "A blameless review of a finished run or initiative, and the changes it files."
status: "open"
---
# Retrospective: 2026-12-06 - da-brain memory capture

> Path: `plan/retrospectives/0000037-da-brain-memory-capture-2026-12-06.md`. Written by `ravintio-retrospective`.
> Blameless: a cause names a gap in a process, check, standard, or tool. Never name a person or an agent.
> Copy no credential from a log. Name the file and the line instead.

**Mode:** run
**Subject:** 0000037-da-brain-memory-capture
**Date:** 2026-12-06

## Summary

da-brain 0.2.0 shipped background extraction, an entity graph, a CLI, a linter, and two pipeline fixes. P2 and P3 together took 75 minutes of wall clock, with three reworks and two stops.

## What helped

- The execution plan's five batches let P2 run code units side by side, with one TDD-track agent each (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, P2 block).
- The per-batch review caught a hub-entity blow-up and eight cross-unit gaps before P3 (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, `Improve:` lines).
- The P3 security review traced a new path to an old finding and stopped the run on S-015 before ship (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/security-report.md`).
- Stub clients and `DA_BRAIN_EXTRACTOR=off` let P3 verify all 17 criteria with no key and no spend (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/verification-report.md`).

## What slowed the work

- P1 left three gaps that P2 and P3 reworked: API error classes, a pinned health test, and a carried security rating (`plan/postmortems/2026-12-05-p2-rework-error-classes-and-pinned-health.md`, `plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md`).
- Check 10 of the build-log check stopped ship again on the P1 manifest, as in 0.1.0 (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, `Blocked: P4` line, entry 0000034).
- The session permission check refused `pip-audit`, so the run shipped without a known-CVE scan (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, P3 dependency audit line).
- Docs drifted from code in ten places, found only at U9 (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, P2 `Deviation:` lines).

## Keep

- One reviewer per batch, reading several units together (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, `Improve: U5, U6, U8` line).
- Stub-model verification against the real core (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/verification-report.md`).

## Change

- Give each batch reviewer the whole changed data path (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, `Improve: U5, U6, U8` line).
- Make the dependency audit independent of a session permission decision (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/build-log.md`, P3 dependency audit line).
- List API error classes and pinned response tests at P1, and re-rate carried findings (both postmortems above).

## Actions

| Change | Owner | Lives in | Verified by | Filed as |
|--------|-------|----------|-------------|----------|
| Batch reviewer reads the whole changed path | the human | `ravintio-zero/skills/ravintio-implement` | review of the next P2 build log | 0000049, source this retrospective |
| Standing permission or CI step for `pip-audit` | the human | `.claude/settings.json` or `.github/workflows/da-brain.yml` | a P3 audit line with a result | 0000050, source this retrospective |
| P1 error classes and pinned response tests | the human | `ravintio-zero/skills/ravintio-plan` | review of the next execution plan | 0000047 |
| P1 re-rates carried security findings | the human | `ravintio-zero/skills/ravintio-plan` | review of the next risk register | 0000048 |
| Check 10 treats the P1 manifest as P1 work | the human | `ravintio-zero/scripts/build-log-check.mjs` | the pack's build-log check tests | 0000034 |
