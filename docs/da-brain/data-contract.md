---
title: "Data Contract: da-brain"
summary: "Defines the precise schema and relationships of data owned by this component."
status: "draft"
version: "0.2.0"
---
# Data Contract - da-brain

**Skill:** [implement](../../.claude/skills/ravintio-implement/SKILL.md) (updated via migration proposals)
**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture
**Owner:** da-brain core service (ADR-0002)
**Schema Version:** 2 from release 0.2.0 (M-002). Release 0.1.0 holds version 1.

> This is the authoritative schema definition for this component's data. All times are UTC ISO-8601 text. All ids are UUID text.

## Tables

### interactions

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| id | TEXT | no | | PK, UUID |
| request_id | TEXT | no | | unique |
| session_id | TEXT | no | | |
| timestamp | TEXT | no | | |
| user_request | TEXT | no | | |
| assistant_output | TEXT | no | | |
| tags | TEXT | no | `'[]'` | JSON array of tags |
| extraction_status | TEXT | no | `'pending'` | `pending`, `done`, `paused`, or `failed`. Version 2. |

**Indexes:**
- `ux_interactions_request_id` unique on `request_id`
- `ix_interactions_timestamp` on `timestamp`
- `ix_interactions_extraction_status` on `extraction_status` (version 2)

### memories

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| id | TEXT | no | | PK, UUID |
| request_id | TEXT | no | | unique |
| created_at | TEXT | no | | |
| updated_at | TEXT | no | | |
| category | TEXT | no | | check in `fact`, `preference`, `project`, `decision` |
| content | TEXT | no | | |
| source_interaction_id | TEXT | yes | NULL | FK to `interactions.id` |
| importance_score | REAL | no | 0.5 | check between 0 and 1 |
| tags | TEXT | no | `'[]'` | JSON array of tags |

**Indexes:**
- `ux_memories_request_id` unique on `request_id`
- `ix_memories_created_at` on `created_at`
- `ix_memories_category` on `category`

**Relationships:**
- many to one with `interactions` via `source_interaction_id`

### chunks

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| id | INTEGER | no | | PK, autoincrement |
| owner_type | TEXT | no | | check in `memory`, `interaction` |
| owner_id | TEXT | no | | id of the owning memory or interaction |
| seq | INTEGER | no | | 0 for the first chunk |
| text | TEXT | no | | |
| model | TEXT | yes | NULL | embedding model name. NULL until embedded. |

**Indexes:**
- `ux_chunks_owner` unique on `owner_type`, `owner_id`, `seq`
- `ix_chunks_unembedded` on `id` where `model IS NULL`

### chunk_fts (FTS5 virtual table)

External-content FTS5 index over `chunks.text`, with `content_rowid = id`. Triggers keep it in step with `chunks`.

### chunk_vec (`sqlite-vec` vec0 virtual table)

| Column | Type | Constraints |
|--------|------|-------------|
| rowid | INTEGER | equals `chunks.id` |
| embedding | float[1536] | one row once a chunk has an embedding |

### chunk_vec_py (fallback only)

The core creates this table in place of `chunk_vec` only when the `sqlite-vec` extension fails to load (risk R-001). It holds `chunk_id INTEGER PRIMARY KEY` and `embedding BLOB`, and search computes cosine distance in Python.

### entities (version 2)

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| id | INTEGER | no | | PK, autoincrement |
| name | TEXT | no | | The first spelling seen |
| normalized_name | TEXT | no | | unique. Lower case, edge whitespace removed, inner whitespace collapsed. |
| type | TEXT | no | | `person`, `project`, `tool`, `organisation`, `place`, or `other` |

### memory_entities (version 2)

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| memory_id | TEXT | no | | FK to `memories.id` |
| entity_id | INTEGER | no | | FK to `entities.id` |

**Keys and indexes:**
- Primary key on `memory_id` and `entity_id`
- `ix_memory_entities_entity` on `entity_id`

### relations (version 2)

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| id | INTEGER | no | | PK, autoincrement |
| subject_entity_id | INTEGER | no | | FK to `entities.id` |
| predicate | TEXT | no | | A short verb phrase |
| object_entity_id | INTEGER | no | | FK to `entities.id` |
| source_memory_id | TEXT | no | | FK to `memories.id` |

**Keys and indexes:**
- Unique on `subject_entity_id`, `predicate`, and `object_entity_id`
- `ix_relations_subject` on `subject_entity_id`
- `ix_relations_object` on `object_entity_id`

### schema_version

| Column | Type | Nullable | Default | Constraints |
|--------|------|----------|---------|------------|
| version | INTEGER | no | | PK |
| applied_at | TEXT | no | | |

## Files

| Path | Content |
|------|---------|
| `journal/{time_ns}-{request_id}.json` | One accepted write that the writer has not stored yet. The 20-digit zero-padded `time_ns` prefix makes file-name order equal arrival order. A write the writer cannot store moves to `journal/failed/`. |
| `vault/memories/{category}/{date}-{id}.md` | One memory as Markdown with YAML frontmatter |
| `pending/{session_id}.json` | The hook client's last prompt for a session. Owned by the hook client. |
| `brain.db.v1.bak` | A copy of a version 1 `brain.db`, taken once before the upgrade to version 2. Mode `0600`. The core never overwrites it. |

## Invariants

- Only the core service writes `brain.db`, `journal/`, and `vault/` (ADR-0002).
- Each `request_id` appears in at most one row across `interactions` and `memories`.
- A journal file exists only for a `request_id` with no stored row, apart from the moment between commit and delete.
- Every chunk with a non-null `model` has exactly one `chunk_vec` row, or one `chunk_vec_py` row in fallback mode.
- `memories.updated_at` equals `created_at` until a later release adds updates.
- Every memory has a vault file, after startup repair.
- An `extraction` journal entry for an interaction uses request id `uuid5(interaction_id, "extraction")`, so each interaction stores its memories once.
- An interaction has status `done` only in the transaction that stores its extracted memories.
- Every memory from an extraction has a non-null `source_interaction_id`.
- Each `normalized_name` appears in one `entities` row.

## Deviation from the brief

The brief put an `embedding` column on `interactions` and `memories`. Long texts split into chunks (ADR-0004), so embeddings live in `chunks` and `chunk_vec`, one per chunk.

## Migration History

| ID | Version | Description | Status | Destructive |
|----|---------|------------|--------|------------|
| M-001 | 1 | Initial schema | applied | no |
| M-002 | 2 | Extraction status and entity graph. Proposal: `docs/da-brain/migrations/proposed-schema-v2-extraction-and-graph.md` | approved | no |
