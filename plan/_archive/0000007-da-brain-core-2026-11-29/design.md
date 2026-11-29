# Design - 0000007-da-brain-core

## Feature
- Problem: Claude forgets each session's requests, answers, and decisions, and the human has no store of them on their own machine.
- Adoption mode: greenfield
- Feature ID: 0000007-da-brain-core
- Version: 0.1.0
- Discovery: see `plan/current/discovery.md` (raw discovery findings. Do not embed them here. This document records confirmed decisions only)

## Product Layer
- User stories:
  - US-001: As the human, I add prototypes as `src/{id}/` and `docs/{id}/`, so that each prototype stays self-contained.
  - US-002: As a Claude user, I tell Claude to save a fact, so that a later session can find it.
  - US-003: As a Claude user, I have da-brain store each request and answer with a session id and tags, so that I lose nothing.
  - US-004: As a Claude user, I let Claude search my past memories and interactions by meaning and keyword, so that it knows my context.
  - US-005: As a Claude user, I let Claude read my last 10 memories and active projects first, so that it starts with context.
  - US-006: As the human, I read my memories as Markdown files in Obsidian, so that I can browse them.
  - US-007: As the human, I connect da-brain to Claude Desktop and Claude Code with copy-ready config, so that setup takes minutes.
  - US-008: As a Claude Code user, hooks log every turn, so that capture does not depend on the model.
- Acceptance criteria confirmed: 15 (AC-1 to AC-15 in `plan/current/feature-brief.md`)
- Constraints: runs on macOS with no Docker. One paid service, Azure OpenAI embeddings. No credentials in code, config, tests, or logs.
- Integrations: Claude Desktop (MCP over stdio), Claude Code (MCP over stdio and hooks), Azure OpenAI embeddings (HTTPS with Entra ID)

## Architecture Layer
- Latency target: deferred by the human on 2026-11-28. Recorded in scope.
- Availability target: not applicable. A local process for one person.
- Scalability target: one person, about 10,000 interactions and memories
- Durability target: 0 lost and 0 duplicated writes across a forced stop. A test queues 1,000 writes, stops the core with `SIGKILL`, restarts it, and finds exactly 1,000 distinct rows.
- Security: local auth by file permissions. The core API listens only on a Unix socket at mode `0600`, with no TCP port. The socket sits in `~/.da-brain/` at mode `0700`. Azure OpenAI auth uses Entra ID through `azure-identity` from the human's `az login`, with no API key. Data classification: personal and confidential.
- Data privacy: no regulated data expected. Text goes to Azure OpenAI for embedding only. Logs hold ids, timings, and errors, never request or output text. `.gitignore` excludes `brain.db`, `vault/`, and the journal. Data stays until the human deletes it.
- Observability: standard defaults. Structured logs to stderr with ids and timings. A warning names `az login` when Azure auth fails.
- Cost boundary: Azure OpenAI embeddings, estimated under $2 a month at heavy use

## Engineering Layer
- Stack: Python 3.12+ with `uv`, SQLite with FTS5 and `sqlite-vec`, plain `sqlite3`, Azure OpenAI, GitHub Actions. No frontend, ORM, or IaC. Build target: local.
- Components:
  - da-brain: one component with three layers. The core service owns the data. The MCP adapter and the hook client are thin clients of the core API.
- Layers inside da-brain:
  - Core service: Starlette and uvicorn on a Unix socket. CRUD API, journaled write queue, single writer thread, lifecycle lock, startup repair.
  - Storage interface: schema, migrations with a `schema_version` table, and all SQL.
  - Hybrid search: FTS5 rank and `sqlite-vec` rank, merged by reciprocal rank fusion, with citations.
  - Embedder interface: Azure OpenAI `text-embedding-3-small` backend through the `openai` SDK, and a fake backend for tests. Long texts split into overlapping chunks. Each vector stores its model name.
  - Vault writer: Markdown with YAML frontmatter through `python-frontmatter`. Writes and repairs files from the database.
  - MCP adapter: `MCPServer` (formerly FastMCP) over stdio and streamable HTTP. Tools `save_memory`, `log_interaction`, `search_brain`. Resource `brain://recent-context`. Starts the core when none runs.
  - Hook client: called by Claude Code `UserPromptSubmit` and `Stop` hooks. Logs each turn and always exits 0.
- Data ownership: da-brain core service -> `brain.db`, the write journal, and `vault/`. No other process writes them.
- Deployment: a local process on the human's Mac, started on demand by the MCP adapter. The data folder is `~/.da-brain/`, which `DA_BRAIN_HOME` overrides. An optional `launchd` agent file starts it at login.
- API versioning: the core API paths start with `/v1/`

## Component Paths
- src/da-brain/
- docs/da-brain/
- ravintio-overrides/instructions/
- ./product.yml
- .github/workflows/
- plan/state/

## Scope
- In:
  - `product.yml` and the prototype layout instruction (AC-1)
  - The first prose baseline and the backlog index commit (AC-2)
  - Core service, write queue, journal, and lifecycle (AC-3, AC-13 to AC-15)
  - Schema, hybrid search, embedder interface, and vault (AC-4 to AC-7, AC-12)
  - MCP adapter over stdio and streamable HTTP (AC-8)
  - Claude Desktop and Claude Code config, Claude Code hooks, a project-instructions snippet for chat, and a Mac run guide (AC-9)
  - Tests with a fake embedder and a CI workflow (AC-10, AC-11)
- Out:
  - Memory extraction with Claude Haiku 5.5 (release 2, entry 0000004)
  - Entity graph and the CLI wrapper (release 2, entry 0000004)
  - Cloud hosting and remote auth (release 3, entry 0000006)
  - Backup and restore (entry 0000012)
  - Syncing vault edits back into the database
- Deferred:
  - Latency target. Blocks nothing. A later release may add a benchmark.
  - Remote access. Blocks claude.ai web and mobile chat until release 3.
  - Memory extraction. `log_interaction` stores pairs but extracts no memories until release 2.

## Assumptions
- One person uses one brain - impact if wrong: concurrent writers from several people would need auth and per-user data
- The human has an Azure subscription, a `text-embedding-3-small` deployment, and a role that allows calls. Impact if wrong: semantic search stays off. Keyword search still works.
- The `mcp` SDK installs Starlette and uvicorn - impact if wrong: they become direct dependencies, which the approved list already covers
- `sqlite-vec` loads in the `uv`-managed Python on macOS - impact if wrong: fall back to cosine similarity in Python behind the same search interface

## Risks
- `sqlite-vec` extension loading fails on the Mac Python build - likelihood: medium, impact: medium. Mitigation: `uv`-managed Python, then the Python fallback.
- The release fills its 8-point budget exactly - likelihood: high, impact: medium. Mitigation: the optional `launchd` file and the streamable HTTP transport are the first items to defer.
- Azure OpenAI is unreachable or the login has expired - likelihood: medium, impact: low. Mitigation: rows store without vectors and fill in later.
- Chat capture depends on Claude choosing to call `log_interaction` - likelihood: high, impact: medium. Mitigation: Claude Code hooks, plus instructions for chat.
- Vault files synced to iCloud or Obsidian Sync leave the Mac - likelihood: medium, impact: medium. Mitigation: the run guide warns about it.

## Dependencies
- Upstream: Azure OpenAI service, Claude Desktop, Claude Code
- Downstream: release 2 (entry 0000004) and release 3 (entry 0000006) reuse the storage, embedder, and core interfaces
- Approved dependencies: `uv`, `mcp` (with its Starlette and uvicorn), `sqlite-vec`, `python-frontmatter`, `openai`, `azure-identity`, `pytest`, GitHub Actions, Azure OpenAI service

## Active Skills
None

## Skill Map
| Requirement | Best-fit Skill | Rationale |
|-------------|----------------|-----------|
| US-001 - repo scaffold (AC-1, AC-2) | ravintio-implement | Config and docs with a file check, no TDD loop needed beyond one test |
| US-002 - save memory (AC-4) | ravintio-test-writer, ravintio-implementer | New behaviour through the TDD loop |
| US-003 - log interaction (AC-5, AC-13) | ravintio-test-writer, ravintio-implementer | Queue and journal behaviour needs failing tests first |
| US-004 - search (AC-6, AC-12) | ravintio-test-writer, ravintio-implementer | Ranking and repair rules need fixed-data tests |
| US-005 - recent context (AC-7) | ravintio-test-writer, ravintio-implementer | Small resource with one test |
| US-006 - vault (AC-4, AC-12) | ravintio-test-writer, ravintio-implementer | File output and repair need tests |
| US-007 - Claude config and run guide (AC-8) | ravintio-implement | Smoke test plus docs |
| US-008 - hooks (AC-9) | ravintio-test-writer, ravintio-implementer | Hook script tested with a sample payload |
| Durability and lifecycle (AC-3, AC-14, AC-15) | ravintio-test-writer, ravintio-refactor | Process tests, then cleanup of the core service |
| CI (AC-10, AC-11) | ravintio-validate-and-accept | Checked in CI at P3 |

## Repo Instructions
None

## Confirmation
Human confirmed this design before proceeding: yes // Date and Time confirmed: 28 NOV 2026 @ 02:34 PM UTC
