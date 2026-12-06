---
title: "Requirement: REQ-007 - Schema version 2 upgrade"
summary: "The core backs up a version 1 brain and upgrades it to schema version 2 with every row intact."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-007 - Schema version 2 upgrade

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-007 (gap added from AC-12 and the first-run scope path)
**Priority:** must-have

## User Story

As the human, I start release 2 on my 0.1.0 brain, so that my stored data carries over and gets extracted.

## Functional Requirements
- `Storage.migrate()` applies the approved proposal `docs/da-brain/migrations/proposed-schema-v2-extraction-and-graph.md` in one transaction when `schema_version` holds only 1.
- Before it applies version 2 to an existing file, the core copies `brain.db` to `brain.db.v1.bak` with the SQLite backup API, at mode `0600`. It never overwrites an existing backup.
- A new brain gets versions 1 and 2 at once, with no backup. A second start changes nothing.
- Existing interactions get `extraction_status` `pending`.

## Acceptance Criteria
- [ ] AC-1: Upgrade keeps every row (brief AC-12)
  - Given a version 1 `brain.db` built by the 0.1.0 schema, with interactions, memories, chunks, and vectors
  - When the release 2 core starts
  - Then `schema_version` holds 1 and 2, and each table holds the same rows as before
  - And every interaction has status `pending`, and `brain.db.v1.bak` exists at mode `0600`
- [ ] AC-2: Idempotent and new brains
  - Given an upgraded brain, and an empty data folder
  - When the core starts twice
  - Then no table changes on the second start, the new brain gets no backup, and the backup is never overwritten

## Dependencies
- None
