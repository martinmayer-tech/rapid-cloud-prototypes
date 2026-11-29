---
title: "Requirement: REQ-006 - Pipeline fixes"
summary: "The version check ignores the vendored pack, and PR checks re-run when a PR description changes."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-006 - Pipeline fixes

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-006
**Priority:** must-have

## User Story

As the human, I get a version check that ignores the vendored pack, and PR checks that re-run on description edits.

## Functional Requirements
- `ravintio-zero/version-files.txt` drops the line `ravintio-zero/component.yml`. `ravintio-zero/component.yml` keeps `version: "0.152.0"`.
- The `pull_request` trigger in `.github/workflows/ravintio.yml` lists `edited` beside its existing types.
- The text of backlog entry 0000036 states the fix, so the pack source can adopt it.

## Acceptance Criteria
- [ ] AC-1: Version check passes (brief AC-9)
  - Given the release 2 tree with product version 0.2.0
  - When `node ravintio-zero/scripts/version-files.mjs check` runs
  - Then it exits 0
  - And `ravintio-zero/component.yml` holds `0.152.0`
- [ ] AC-2: Edited PRs re-run checks (brief AC-10)
  - Given `.github/workflows/ravintio.yml`
  - When a test parses its `on.pull_request.types`
  - Then the list holds `edited`

## Dependencies
- None
