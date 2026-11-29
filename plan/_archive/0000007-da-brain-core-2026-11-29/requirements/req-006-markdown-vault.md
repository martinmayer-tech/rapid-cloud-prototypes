---
title: "Requirement: REQ-006 - Markdown vault"
summary: "Mirror each memory to an Obsidian-readable Markdown file, and repair missing files from the database."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-006 - Markdown vault

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-006
**Priority:** should-have

## User Story

As the human, I read my memories as Markdown files in Obsidian, so that I can browse them.

## Functional Requirements
- After it stores a memory, the writer writes `vault/memories/{category}/{date}-{id}.md` under the data folder.
- The file starts with YAML frontmatter holding `id`, `category`, `tags`, `created_at`, `updated_at`, `importance_score`, and `source_interaction_id`. The body is the memory content.
- The writer writes to a temporary name and renames it, so a reader never sees half a file.
- The database is the source of truth. At start, the writer writes any vault file that is missing for a stored memory.
- A vault write failure keeps the row and logs a warning.

## Acceptance Criteria
- [ ] AC-1: Vault file written (brief AC-4, vault part)
  - Given a running core
  - When a test saves a memory
  - Then one `.md` file exists for it, and `python-frontmatter` loads its frontmatter with the memory's id, category, and tags
- [ ] AC-2: Missing vault file repaired (brief AC-12, vault part)
  - Given a stored memory whose vault file a test deleted
  - When the core restarts
  - Then the file exists again with the same frontmatter and body

## Dependencies
- REQ-009 (core service), REQ-002
