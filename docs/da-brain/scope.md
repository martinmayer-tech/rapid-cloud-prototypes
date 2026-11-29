# da-brain scope

**Component:** da-brain
**Feature:** 0000007-da-brain-core

The authoritative scope is `plan/_archive/0000007-da-brain-core-2026-11-29/scope.md`. This file states what the code delivers.

## Delivered

- The core service: a Unix socket API, a journaled write queue, one writer thread, a lock file, start on demand, and startup repair.
- The SQLite schema with FTS5 and `sqlite-vec`, with a `schema_version` table.
- Hybrid search by reciprocal rank fusion, with citations.
- The embedder interface with an Azure OpenAI backend and a fake backend.
- The Markdown vault with repair from the database.
- The MCP adapter over stdio, and over streamable HTTP on `127.0.0.1`.
- The hook client for `UserPromptSubmit` and `Stop`.
- Claude Desktop and Claude Code config, chat instructions, and the Mac run guide.
- An offline test suite and a GitHub Actions workflow.

## Out of scope

| Item | Where it goes |
|------|---------------|
| Memory extraction with a model, the entity graph, and the CLI wrapper | Release 2, backlog entry 0000004 |
| Cloud hosting and remote auth | Release 3, backlog entry 0000006 |
| Backup and restore | Backlog entry 0000012 |
| Reading vault edits back into the database | Not planned. The database is the source of truth. |
| Updating or deleting a memory | Backlog entry 0000022 |
| A `launchd` agent that starts the core at login | Not planned. The adapter starts the core on demand. |
| Windows support | Not planned. The core needs Unix sockets and `fcntl`. |

## Deferred

| Item | Note |
|------|------|
| Latency target | The human deferred it on 2026-11-28. See backlog entry 0000023. |
| Remote access | claude.ai web and mobile chat cannot reach the brain until release 3. |
| Memory extraction | `log_interaction` stores pairs. No memories come from them until release 2. |

## Not mirrored to the vault

The vault holds memories only. Interactions live in `brain.db` and do not get a Markdown file.
