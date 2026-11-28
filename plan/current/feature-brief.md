---
title: "Feature Brief - da-brain core"
summary: "Scaffold the prototype repo and build a local MCP second brain for Claude Desktop and Claude Code."
status: "approved"
version: "0.1.0"
---
# Feature Brief - da-brain core

**Feature ID:** 0000007-da-brain-core

> Built by the orchestrator from backlog entries 0000002, 0000003, and 0000005, which the human picked on 2026-11-27. The source brief is the human's "AI second brain" plan.

## Business Goal

Claude forgets each session's requests, answers, and decisions. The human wants a second brain that stores them on their own machine, at no running cost. Done means it connects to Claude and a test proves it stores data.

## Features

| Feature | User Stories | Priority | Wave |
|---------|-------------|----------|------|
| Repo scaffold | As the human, I add prototypes as `src/{id}/` and `docs/{id}/`, so that each prototype stays self-contained | must-have | 1 |
| Save a memory | As a Claude user, I tell Claude to save a fact, so that a later session can find it | must-have | 1 |
| Log an interaction | As a Claude user, my request and Claude's answer are stored with a session id and tags, so that nothing is lost | must-have | 1 |
| Search the brain | As a Claude user, Claude searches past memories and interactions by meaning and by keyword, so that it answers with my context | must-have | 1 |
| Recent context | As a Claude user, Claude reads my last 10 memories and active projects at the start of a session, so that it starts with context | should-have | 1 |
| Markdown vault | As the human, I read my memories as Markdown files in Obsidian, so that I can browse and edit them | should-have | 1 |
| Claude integration | As the human, I connect da-brain to Claude Desktop and Claude Code with copy-ready config, so that setup takes minutes | must-have | 1 |
| Automatic capture | As a Claude Code user, hooks log every turn, so that capture does not depend on the model | should-have | 1 |

## Waves

| Wave | Features Included | Ships When |
|------|-------------------|------------|
| 1 | All features above | This release |
| 2 | Memory extractor, entity graph, CLI wrapper (entry 0000004) | Next release |
| 3 | Remote brain on Azure or AWS (entry 0000006) | Release after |

## Target Architecture

### Components

| Component | Type | New or Existing | Responsibility |
|-----------|------|-----------------|---------------|
| da-brain | component-pack (Python package with an MCP server) | new | Stores, searches, and exposes memories and interactions |

### Data Ownership

| Data Store | Owner Component | Shared With |
|------------|----------------|-------------|
| SQLite database `brain.db` | da-brain | none |
| Markdown vault `vault/` | da-brain | The human reads it in Obsidian |

### Integration Points

| From | To | Method | Contract |
|------|-----|--------|----------|
| Claude Desktop | da-brain | MCP over stdio | Tools `save_memory`, `log_interaction`, `search_brain`. Resource `brain://recent-context`. |
| Claude Code | da-brain | MCP over stdio | Same as above |
| Claude Code hooks | da-brain | Script that calls the core | Logs each turn |
| Remote clients (release 3) | da-brain | MCP over streamable HTTP | Same tools, behind auth |

## Stack

| Concern | Decision |
|---------|----------|
| Language | Python 3.12 or later |
| Runtime | CPython, managed by `uv` |
| Framework | Official `mcp` SDK (FastMCP). Starlette and uvicorn for the core API, from the `mcp` dependency tree. |
| Frontend | none |
| Database | SQLite with FTS5 and `sqlite-vec` |
| Embeddings | `Embedder` interface. Backend: Azure OpenAI `text-embedding-3-small` (option C), through the official `openai` Python SDK. Auth uses Entra ID through `azure-identity`, from the human's `az login` on the Mac. No API key. Endpoint and deployment name come from the environment. Long texts split into overlapping chunks. Each vector stores its model name. Tests use a fake embedder. |
| ORM | none, plain `sqlite3` |
| Testing | `pytest` |
| IaC | none in this release |
| Cloud | none in this release |
| Compute | local process |
| CI | GitHub Actions |
| Build target | local |

## Scope Boundaries

### In Scope
- `product.yml` and a repo instruction for the prototype layout.
- The first prose baseline, so the backlog index can commit.
- SQLite schema, hybrid search, and the Markdown vault.
- MCP server with three tools and one resource, over stdio and streamable HTTP.
- Claude Desktop and Claude Code config, Claude Code hooks, and a Mac run guide.
- Tests, including a stdio smoke test, and a CI workflow.

### Out of Scope
- Memory extraction with Claude (release 2).
- Entity graph (release 2).
- CLI and API wrapper on the Anthropic SDK (release 2).
- Cloud hosting and auth (release 3).
- Backup and restore (entry 0000012).

### Deferred
- Remote access blocks claude.ai web and mobile chat until release 3.
- `log_interaction` stores the pair but extracts no memories until release 2.

## Non-Functional Requirements

| NFR | Target | Measurement |
|-----|--------|-------------|
| Latency | Deferred by the human on 2026-11-28 | none. A later release may add a benchmark. |
| Durability | 0 lost and 0 duplicated writes | A test queues 1,000 writes, stops the core with `SIGKILL` part-way, restarts it, and finds exactly 1,000 distinct rows |
| Availability | Local process. Not applicable. | none |
| Throughput | Single user | none |
| Security | Data classed personal and confidential. Text goes to Azure OpenAI for embedding only. Data folder mode `0700`, socket mode `0600`, no TCP port, no text in logs, data excluded from git. | Tests check modes and the absence of a TCP listener. Review checks logs and `.gitignore`. |

## Constraints and Assumptions

### Constraints
- Runs on macOS with no Docker.
- One paid service: Azure OpenAI embeddings, estimated under $2 a month at heavy use.
- No credentials in code, config, tests, or logs.

### Assumptions
- One person uses one brain.
- The human has an Azure subscription with access to Azure OpenAI and a `text-embedding-3-small` deployment. The human's Entra ID account holds the role that allows calls to it.
- The human runs the Claude Desktop check on a Mac after the release.

## Scenario Paths

**Happy path:**

> Claude calls `search_brain`, answers, then calls `log_interaction`. The pair lands in SQLite and stays searchable.

**First-run path:**

> The first start creates the data folder, the database, the schema, and the vault. Embedding needs Azure OpenAI. Offline, rows store without vectors, keyword search works, and the writer fills the vectors once the service answers.

**Error / sad path:**

> - Bad tool input returns an MCP tool error and stores nothing.
> - A failed embedding stores the row with no embedding. Keyword search still finds it, and the next start fills the embedding.
> - A failed vault write keeps the row. The database is the source of truth, and the next start writes missing vault files.
> - A failed hook logs to stderr and exits 0, so it never blocks a Claude Code turn.

**Cross-session continuity:**

> - One core service owns `brain.db`. MCP adapters and hooks call its CRUD API over a Unix socket.
> - The API journals each write, queues it, and returns `202` with a queue id. One writer thread embeds and stores each item.
> - At start, the writer replays uncommitted journal entries. A request id makes each replay store one row.
> - Each write runs in one SQLite transaction with write-ahead logging, so a crash leaves a row whole or absent.

## Acceptance Criteria

- [ ] AC-1: `product.yml` declares `id: "rapid-cloud-prototypes"`, and `ravintio-overrides/instructions/prototype-layout.md` sets `src/{id}/`, `docs/{id}/`, and `docs/{id}/migrations/`.
- [ ] AC-2: `plan/backlog/index.md` commits with no prose hook breach, once the first prose baseline exists.
- [ ] AC-3: The first start creates the data folder, `brain.db`, the schema, and `vault/`. A second start changes nothing.
- [ ] AC-4: `save_memory` stores a row and writes one vault `.md` file with YAML frontmatter that Obsidian can read.
- [ ] AC-5: `log_interaction` stores the request, the output, a session id, a timestamp, tags, and an embedding.
- [ ] AC-6: `search_brain` returns ranked results from memories and interactions. Each result cites its type, id, and timestamp. An exact keyword match ranks in the top 3.
- [ ] AC-7: `brain://recent-context` returns the last 10 memories and the memories with category `project`.
- [ ] AC-8: A smoke test starts the server over stdio as a subprocess, logs an interaction, and finds it with `search_brain`.
- [ ] AC-9: Given a sample Claude Code hook payload, the hook script logs one interaction.
- [ ] AC-10: The tests run with no network access. They use a fake embedder. One optional marked test calls Azure OpenAI when its settings exist.
- [ ] AC-11: A GitHub Actions workflow runs the da-brain tests on every PR (checked in CI).
- [ ] AC-12: After a failed embedding or a failed vault write, the next start fills the embedding and writes the vault file.
- [ ] AC-13: With the writer busy, a write returns `202` and a queue id, then becomes searchable.
- [ ] AC-14: Every queued write survives a forced stop and restart of the core service exactly once.
- [ ] AC-15: An MCP adapter starts the core service when none runs, and a second core refuses to start.
