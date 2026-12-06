# Decisions Index

> Living document. Index of all ADRs across all features. Updated after every pipeline run.
> Do not archive this file. Update it in place.

Last updated: 0000037-da-brain-memory-capture

## All Architecture Decision Records

| ADR | Title | Feature | Status | Summary |
|-----|-------|---------|--------|---------|
| [ADR-0001](adr/0001-da-brain-stack.md) | da-brain stack | 0000007-da-brain-core | accepted | Python with `uv`, SQLite with FTS5 and `sqlite-vec`, and the `mcp` SDK. No graph database. |
| [ADR-0002](adr/0002-da-brain-data-ownership.md) | da-brain data ownership | 0000007-da-brain-core | accepted | The core service alone writes `brain.db`, the journal, and the vault. |
| [ADR-0003](adr/0003-da-brain-core-api-and-write-queue.md) | da-brain core API and write queue | 0000007-da-brain-core | accepted | HTTP on a Unix socket. The core journals each write before it returns `202`. One writer thread stores it. |
| [ADR-0004](adr/0004-da-brain-embeddings-azure-openai.md) | da-brain embeddings on Azure OpenAI | 0000007-da-brain-core | accepted | `text-embedding-3-small` through an embedder interface, with Entra ID sign-in and no API key. |
| [ADR-0005](adr/0005-da-brain-hybrid-search.md) | da-brain hybrid search by rank fusion | 0000007-da-brain-core | accepted | Reciprocal rank fusion at k = 60 over FTS5 and `sqlite-vec` ranks. |
| [ADR-0006](adr/0006-prototype-repo-layout.md) | prototype repo layout | 0000007-da-brain-core | accepted | Code in `src/{id}/`, docs in `docs/{id}/`, migration proposals in `docs/{id}/migrations/`. |
| [ADR-0007](adr/0007-da-brain-release-2-stack.md) | da-brain release 2 stack additions | 0000037-da-brain-memory-capture | accepted | The `anthropic` SDK joins at runtime and `ruff` joins in development. The rest of the ADR-0001 stack stays. |
| [ADR-0008](adr/0008-da-brain-background-extraction.md) | da-brain background extraction through the journal | 0000037-da-brain-memory-capture | accepted | The core extracts memories in its own thread with `claude-haiku-5-5`. It stores each extraction through the write journal, so each lands once. |
| [ADR-0009](adr/0009-da-brain-key-and-credit-pause.md) | da-brain Claude API key and credit pause | 0000037-da-brain-memory-capture | accepted | The key comes from the macOS Keychain or the environment, never a file. Extraction pauses for an hour on a credit error. |
| [ADR-0010](adr/0010-da-brain-entity-graph.md) | da-brain entity graph in SQLite | 0000037-da-brain-memory-capture | accepted | The core owns entity, link, and relation tables in `brain.db`. Search expands with a breadth-first walk up to 3 hops. |
| [ADR-0011](adr/0011-da-brain-cli.md) | da-brain CLI on Opus 5.5 | 0000037-da-brain-memory-capture | accepted | A `da-brain` command answers questions with brain context on `claude-opus-5-5` and reports extraction status. |

## Status Definitions

| Status | Meaning |
|--------|---------|
| proposed | The ADR exists and awaits the human's acceptance |
| active | Decision stands. Implementation follows it. |
| superseded | A later ADR replaced it. The ADR body names the replacement. |
| amended | Core decision unchanged but conditions or scope updated |
