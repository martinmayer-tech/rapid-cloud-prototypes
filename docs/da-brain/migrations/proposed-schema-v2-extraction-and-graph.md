---
title: "Migration proposal: schema v2, extraction status and entity graph"
summary: "Additive change from schema version 1 to 2 for da-brain release 2."
status: "approved"
---
# Migration proposal: schema v2, extraction status and entity graph

**Component:** da-brain
**Feature:** 0000037-da-brain-memory-capture
**From:** schema version 1 (release 0.1.0)
**To:** schema version 2
**Kind:** additive. The change drops, renames, and retypes nothing.

## Changes

### New column on `interactions`

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| extraction_status | TEXT | no | `'pending'` | `pending`, `done`, `paused`, or `failed` |

Existing rows get `pending`, so the extractor processes them once after the upgrade.

### New table `entities`

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| id | INTEGER | no | PK, autoincrement |
| name | TEXT | no | the first spelling seen |
| normalized_name | TEXT | no | unique, lower case with single spaces |
| type | TEXT | no | `person`, `project`, `tool`, `organisation`, `place`, or `other` |

### New table `memory_entities`

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| memory_id | TEXT | no | FK to `memories.id` |
| entity_id | INTEGER | no | FK to `entities.id` |

Primary key on both columns.

### New table `relations`

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| id | INTEGER | no | PK, autoincrement |
| subject_entity_id | INTEGER | no | FK to `entities.id` |
| predicate | TEXT | no | a short verb phrase |
| object_entity_id | INTEGER | no | FK to `entities.id` |
| source_memory_id | TEXT | no | FK to `memories.id` |

Unique on subject, predicate, and object.

### Indexes

- `ix_interactions_extraction_status` on `interactions(extraction_status)`.
- `ix_memory_entities_entity` on `memory_entities(entity_id)`.
- `ix_relations_subject` and `ix_relations_object`.

## Application

`Storage.migrate()` applies version 2 in one transaction when `schema_version` holds only 1. A new brain gets both versions at once. A second start changes nothing.

## Rollback

Restore `brain.db` from a copy taken before the upgrade. The core takes that copy automatically, as `brain.db.v1.bak`, before it applies version 2.

## Approval

Status: approved by the human on 2026-11-29 in P0 of 0000037.
