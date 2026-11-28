# Decisions Index

> Living document. Index of all ADRs across all features. Updated after every pipeline run.
> Do not archive this file. Update it in place.

Last updated: 0000007-da-brain-core

## All Architecture Decision Records

| ADR | Title | Feature | Status | Summary |
|-----|-------|---------|--------|---------|
| [ADR-0001](adr/0001-da-brain-stack.md) | da-brain stack | 0000007-da-brain-core | proposed | Python with `uv`, SQLite with FTS5 and `sqlite-vec`, and the `mcp` SDK. No graph database. |
| [ADR-0002](adr/0002-da-brain-data-ownership.md) | da-brain data ownership | 0000007-da-brain-core | proposed | The core service alone writes `brain.db`, the journal, and the vault. |
| [ADR-0003](adr/0003-da-brain-core-api-and-write-queue.md) | da-brain core API and write queue | 0000007-da-brain-core | proposed | HTTP on a Unix socket. The core journals each write before it returns `202`. One writer thread stores it. |
| [ADR-0004](adr/0004-da-brain-embeddings-azure-openai.md) | da-brain embeddings on Azure OpenAI | 0000007-da-brain-core | proposed | `text-embedding-3-small` through an embedder interface, with Entra ID sign-in and no API key. |
| [ADR-0005](adr/0005-da-brain-hybrid-search.md) | da-brain hybrid search by rank fusion | 0000007-da-brain-core | proposed | Reciprocal rank fusion at k = 60 over FTS5 and `sqlite-vec` ranks. |
| [ADR-0006](adr/0006-prototype-repo-layout.md) | prototype repo layout | 0000007-da-brain-core | proposed | Code in `src/{id}/`, docs in `docs/{id}/`, migration proposals in `docs/{id}/migrations/`. |

## Status Definitions

| Status | Meaning |
|--------|---------|
| proposed | The ADR exists and awaits the human's acceptance |
| active | Decision stands. Implementation follows it. |
| superseded | A later ADR replaced it. The ADR body names the replacement. |
| amended | Core decision unchanged but conditions or scope updated |
