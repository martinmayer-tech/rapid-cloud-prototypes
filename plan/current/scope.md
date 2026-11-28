---
title: "Scope - da-brain core"
summary: "Defines explicit boundaries of what is in scope and out of scope."
status: "active"
version: "0.1.0"
---
# Scope - da-brain core

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Version:** 0.1.0

## In Scope

- `product.yml`, the prototype layout instruction, the first prose baseline, and the backlog index commit (REQ-001).
- The da-brain core service: CRUD API on a Unix socket, journaled write queue, single writer, lock file, start on demand, and startup repair (REQ-009).
- SQLite schema with FTS5 and `sqlite-vec`, migrations through a `schema_version` table, owned by the core service.
- MCP adapter over stdio, plus streamable HTTP on `127.0.0.1` for local tests: `save_memory`, `log_interaction`, `search_brain`, and `brain://recent-context` (REQ-002 to REQ-005).
- Hybrid search by reciprocal rank fusion, with citations (REQ-004).
- Embedder interface with an Azure OpenAI backend through Entra ID, and a fake backend for tests (REQ-004, REQ-010).
- Markdown vault with YAML frontmatter, and repair from the database (REQ-006).
- Claude Desktop and Claude Code config, `src/da-brain/CLAUDE.md`, chat instructions, and the Mac run guide (REQ-007).
- Claude Code hook client for `UserPromptSubmit` and `Stop` (REQ-008).
- Offline test suite and a GitHub Actions workflow (REQ-010).

## Out of Scope

- Memory extraction with Claude Haiku 5.5, the entity graph, and the CLI wrapper. Release 2, entry 0000004.
- Cloud hosting on Azure and remote auth. Release 3, entry 0000006.
- Backup and restore. Entry 0000012.
- Syncing vault edits back into the database. The database stays the source of truth.
- Updating or deleting a stored memory through the API.
- A `launchd` agent that starts the core at login. The design marks it optional. The adapter starts the core on demand.

## Deferred

- Latency target. Deferred by the human on 2026-11-28. It blocks nothing. A later release may add a benchmark.
- Remote access. Blocks claude.ai web and mobile chat until release 3.
- Memory extraction. `log_interaction` stores pairs but extracts no memories until release 2.
