# Architecture Overview

> Living document. Reflects current system state. Updated after every pipeline run.
> Do not archive this file. Update it in place.

Last updated: 0000007-da-brain-core

## System Summary

This repository holds rapid prototypes. The first one, da-brain, is a local second brain for Claude. It stores requests, answers, and memories on the human's Mac. Claude Desktop and Claude Code search them over MCP.

## Components

| Component | Type | Purpose | Status |
|-----------|------|---------|--------|
| da-brain | component-pack | Stores and searches Claude requests, answers, and memories. Has three layers: the core service, the MCP adapter, and the hook client. | active |

## Communication Patterns

```mermaid
flowchart LR
    CD[Claude Desktop] -->|stdio| M[da-brain-mcp]
    CC[Claude Code] -->|stdio| M
    CC -->|hooks| H[da-brain-hook]
    M -->|HTTP on core.sock| C[da-brain-core]
    H -->|HTTP on core.sock| C
    C -->|SQL| D[(brain.db)]
    C -->|files| V[vault and journal]
    C -->|HTTPS, Entra ID| A[Azure OpenAI]
```

The core API listens on a Unix socket at mode `0600`. No TCP port opens. Each write goes to a journal file first. One writer thread then embeds and stores it.

## Data Ownership

| Data Store | Owner | Consumers |
|------------|-------|-----------|
| `brain.db` | da-brain core service | None. Clients call the core API. |
| `journal/` | da-brain core service | None |
| `vault/` | da-brain core service | The human reads it in Obsidian |
| `pending/` | da-brain hook client | None |

## External Dependencies

| Dependency | Type | Components That Use It |
|-----------|------|----------------------|
| Azure OpenAI `text-embedding-3-small` | API | da-brain |
| `mcp` | Python package | da-brain |
| `openai` and `azure-identity` | Python packages | da-brain |
| `sqlite-vec` | SQLite extension | da-brain |
| `python-frontmatter` | Python package | da-brain |

## Key Architectural Decisions

- ADR-0001: Python with `uv`, SQLite with FTS5 and `sqlite-vec`, and the `mcp` SDK. No graph database.
- ADR-0002: The core service alone writes `brain.db`, the journal, and the vault.
- ADR-0003: The core serves HTTP on a Unix socket. It journals each write before it returns `202`.
- ADR-0004: Embeddings come from Azure OpenAI with Entra ID sign-in and no API key.
- ADR-0005: Search merges keyword and vector ranks by reciprocal rank fusion at k = 60.
- ADR-0006: Code lives in `src/{id}/` and docs in `docs/{id}/`.
