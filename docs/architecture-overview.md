# Architecture Overview

> Living document. Reflects current system state. Updated after every pipeline run.
> Do not archive this file. Update it in place.

Last updated: 0000037-da-brain-memory-capture

## System Summary

This repository holds rapid prototypes. The first one, da-brain, is a local second brain for Claude. It stores requests, answers, and memories on the human's Mac. Claude Desktop and Claude Code search them over MCP. A background extractor turns each logged interaction into memories and links them through shared entities. The `da-brain` command answers questions from the terminal.

## Components

| Component | Type | Purpose | Status |
|-----------|------|---------|--------|
| da-brain | component-pack | Stores and searches Claude requests, answers, and memories. Has four layers: the core service, the MCP adapter, the hook client, and the CLI. | active |

## Communication Patterns

```mermaid
flowchart LR
    CD[Claude Desktop] -->|stdio| M[da-brain-mcp]
    CC[Claude Code] -->|stdio| M
    CC -->|hooks| H[da-brain-hook]
    T[Terminal] --> L[da-brain CLI]
    M -->|HTTP on core.sock| C[da-brain-core]
    H -->|HTTP on core.sock| C
    L -->|HTTP on core.sock| C
    C -->|SQL| D[(brain.db)]
    C -->|files| V[vault and journal]
    C -->|HTTPS, Entra ID| A[Azure OpenAI]
    X[extractor thread] -.->|inside the core| C
    X -->|HTTPS, API key| API[Claude API]
    L -->|HTTPS, API key| API
    C -->|security command| K[macOS Keychain]
```

The core API listens on a Unix socket at mode `0600`. No TCP port opens. Each write goes to a journal file first. One writer thread then embeds and stores it.

An extractor thread runs inside the core. It takes interactions with extraction status `pending`, oldest first. It calls `claude-haiku-5-5` with structured output, drops duplicate candidates, and journals one `extraction` entry per interaction. The writer stores the memories, entities, relations, and the `done` status in one transaction. A missing key, a bad key, or a credit error sets the status `paused`, and the extractor retries at most once an hour. Storage and search keep working while it pauses.

The key provider reads the API key from the macOS Keychain, then from `ANTHROPIC_API_KEY`. The key lives in memory only.

The entity graph lives in `brain.db`. Entities, memory links, and relations let `GET /v1/search` expand a hit through shared entities, up to 3 hops.

The `da-brain` CLI has two commands. `da-brain ask` searches with expansion, sends the results to `claude-opus-5-5`, prints the answer, and logs the pair tagged `cli`. `da-brain status` shows extraction counts from `GET /v1/health`.

On first start, the core backs up a release 1 brain to `brain.db.v1.bak` and upgrades it to schema version 2.

## Data Ownership

| Data Store | Owner | Consumers |
|------------|-------|-----------|
| `brain.db`, including the entity graph | da-brain core service | None. Clients call the core API. |
| `journal/` | da-brain core service | None |
| `vault/` | da-brain core service | The human reads it in Obsidian |
| `pending/` | da-brain hook client | None |

## External Dependencies

| Dependency | Type | Components That Use It |
|-----------|------|----------------------|
| Azure OpenAI `text-embedding-3-small` | API | da-brain |
| Claude API: `claude-haiku-5-5` extraction, `claude-opus-5-5` for `da-brain ask` | API | da-brain |
| macOS Keychain, through the `security` command | Operating system service | da-brain |
| `mcp` | Python package | da-brain |
| `openai` and `azure-identity` | Python packages | da-brain |
| `anthropic` | Python package | da-brain |
| `sqlite-vec` | SQLite extension | da-brain |
| `python-frontmatter` | Python package | da-brain |
| `ruff` | Python linter, development only | da-brain |

## Key Architectural Decisions

- ADR-0001: Python with `uv`, SQLite with FTS5 and `sqlite-vec`, and the `mcp` SDK. No graph database.
- ADR-0002: The core service alone writes `brain.db`, the journal, and the vault.
- ADR-0003: The core serves HTTP on a Unix socket. It journals each write before it returns `202`.
- ADR-0004: Embeddings come from Azure OpenAI with Entra ID sign-in and no API key.
- ADR-0005: Search merges keyword and vector ranks by reciprocal rank fusion at k = 60.
- ADR-0006: Code lives in `src/{id}/` and docs in `docs/{id}/`.
- ADR-0007 (proposed): The `anthropic` SDK joins at runtime and `ruff` joins in development.
- ADR-0008 (proposed): The core extracts memories in its own thread and stores each extraction through the journal.
- ADR-0009 (proposed): The key comes from the Keychain or the environment. Extraction pauses on a credit error.
- ADR-0010 (proposed): The entity graph lives in SQLite. Search expands with a breadth-first walk up to 3 hops.
- ADR-0011 (proposed): The `da-brain` CLI answers on `claude-opus-5-5` and reports extraction status.
