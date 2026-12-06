# da-brain scope

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

The authoritative scope is `plan/_archive/0000007-da-brain-core-2026-11-29/scope.md` for release 0.1.0 and `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/scope.md` for release 0.2.0. This file states what the code delivers.

## Delivered in release 0.1.0

- The core service: a Unix socket API, a journaled write queue, one writer thread, a lock file, start on demand, and startup repair.
- The SQLite schema with FTS5 and `sqlite-vec`, with a `schema_version` table.
- Hybrid search by reciprocal rank fusion, with citations.
- The embedder interface with an Azure OpenAI backend and a fake backend.
- The Markdown vault with repair from the database.
- The MCP adapter over stdio, and over streamable HTTP on `127.0.0.1`.
- The hook client for `UserPromptSubmit` and `Stop`.
- Claude Desktop and Claude Code config, chat instructions, and the Mac run guide.
- An offline test suite and a GitHub Actions workflow.

## Delivered in release 0.2.0

- The extractor thread in the core. It extracts memories, entities, and relations with `claude-haiku-5-5`, drops duplicates at cosine 0.92, and journals one `extraction` entry for each interaction (REQ-001).
- The key provider: the macOS Keychain first, then `ANTHROPIC_API_KEY` (REQ-002).
- The pause on a missing key, a bad key, or a credit error, with a retry after one hour (REQ-002).
- The entity graph and `expand` and `hops` on `GET /v1/search` and `search_brain` (REQ-003).
- The `da-brain` command with `ask` on `claude-opus-5-5` and `status` (REQ-004).
- The `extraction` counts on `GET /v1/health` (REQ-004).
- `ruff` in the dev dependencies, with a CI step (REQ-005).
- The `version-files.txt` and `ravintio.yml` pipeline fixes (REQ-006).
- Schema version 2, with the backup `brain.db.v1.bak` before an upgrade (REQ-007).
- The setting `DA_BRAIN_EXTRACTOR`, which turns the extractor off.

## Out of scope

| Item | Where it goes |
|------|---------------|
| Cloud hosting and remote auth | Release 3, backlog entry 0000006 |
| Backup and restore | Backlog entry 0000012 |
| Reading vault edits back into the database | Not planned. The database is the source of truth. |
| Updating or deleting a memory | Backlog entry 0000022 |
| Extracting again from an interaction marked `failed` | Backlog entry 0000046 |
| Editing or merging entities by hand | Not planned |
| Room for expanded results when direct hits fill the limit | Backlog entry 0000042 |
| Medium security findings S-001 to S-003 | Backlog entries 0000026 to 0000028 |
| A `launchd` agent that starts the core at login | Not planned. The adapter starts the core on demand. |
| Windows support | Not planned. The core needs Unix sockets and `fcntl`. |
| The Keychain on Linux | Linux and CI use `ANTHROPIC_API_KEY`. |

## Deferred

| Item | Note |
|------|------|
| Latency target | The human deferred it on 2026-11-28. See backlog entry 0000023. |
| Remote access | claude.ai web and mobile chat cannot reach the brain until release 3. |

## Not mirrored to the vault

The vault holds memories only. Interactions live in `brain.db` and do not get a Markdown file. Entities and relations live in `brain.db` only.
