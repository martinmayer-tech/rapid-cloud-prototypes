---
title: "Scope - da-brain memory capture"
summary: "Defines explicit boundaries of what is in scope and out of scope."
status: "active"
version: "0.2.0"
---
# Scope - da-brain memory capture

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Version:** 0.2.0

## In Scope

- Background extractor in the core on `claude-haiku-5-5`, with deduplication at cosine 0.92 and a journaled `extraction` entry (REQ-001).
- Key provider through the macOS Keychain, with an `ANTHROPIC_API_KEY` fallback (REQ-002).
- Credit and key pause, with one retry an hour at most (REQ-002).
- Entities, memory links, and relations, plus `expand` and `hops` on `search_brain` and `GET /v1/search` (REQ-003).
- CLI `da-brain ask` on `claude-opus-5-5` and `da-brain status` (REQ-004).
- Extraction counts on `GET /v1/health` for `da-brain status` (REQ-004).
- `ruff` in the dev dependencies, a project config, and a CI step (REQ-005).
- The `version-files.txt` and `ravintio.yml` fixes (REQ-006).
- Schema version 2, additive, with an automatic `brain.db.v1.bak` backup (REQ-007).
- Run guide, data contract, interface contract, and component manifest updates for the above.

## Out of Scope

- Medium security findings S-001 to S-003. Entries 0000026 to 0000028.
- Remote brain and cloud hosting. Entry 0000006, release 3.
- Backup and restore beyond the one-off upgrade copy. Entry 0000012.
- Updating or deleting a stored memory. Entry 0000022.
- Re-extracting an interaction marked `failed`. No story asks for it.
- Editing or merging entities by hand.
- A `launchd` agent that keeps the core running between sessions.

## Deferred

- Latency target, as in release 1. It blocks nothing.
