---
title: "ADR 0001: da-brain stack"
summary: "da-brain uses Python with uv, SQLite with FTS5 and sqlite-vec, and the official MCP SDK, and rejects a graph database."
status: "accepted"
component: "da-brain"
version: "0.1.0"
---
# ADR-0001 - da-brain stack

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Component:** da-brain
**File:** `docs/adr/0001-da-brain-stack.md`
**Date:** 2026-11-28

## Context

da-brain is a local-first second brain for Claude. It must run on a Mac with no Docker and no paid database. It must also move to a cloud container in release 3. The confirmed design in `plan/_archive/0000007-da-brain-core-2026-11-29/design.md` declares the stack. The human asked whether a graph database fits better than SQLite.

## Decision

- Python 3.12 or later, managed by `uv`.
- The official `mcp` Python SDK for the MCP adapter. Version 2 names its server class `MCPServer`, formerly FastMCP. Starlette and uvicorn, from its dependency tree, for the core API.
- SQLite through the standard `sqlite3` module, with write-ahead logging, FTS5 for keyword search, and `sqlite-vec` for vector search, in one file.
- `pytest` for tests and GitHub Actions for CI.
- No ORM. All SQL lives behind one storage interface.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| TypeScript with the MCP TypeScript SDK | Same MCP support | `sqlite-vec` and local tooling are less direct | The brief allowed either language, and the design chose Python |
| Neo4j | Full graph queries | A Java server, heavy on a Mac, and costs money to host | One person's brain is small. Graph tables in SQLite cover release 2. |
| An embedded graph database (Kùzu or similar) | Graph queries with no server | Kùzu's maintainers archived it in 2025. A second store to keep in step. | Risk and complexity outweigh the gain |
| LanceDB or ChromaDB | Built for vectors | A second store beside SQLite for keyword search | One SQLite file holds both indexes |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Sets the language, storage, and test tools |

## Consequences

**Positive:**
- The brain is one folder the human can copy, with no server to run.
- Keyword and vector search share one transaction.

**Negative:**
- Graph queries beyond a few hops need recursive SQL, which grows awkward.
- `sqlite-vec` is a native extension, so the Python build must allow extension loading.

**Risks:**
- R-001 in the risk register: the extension may fail to load. The storage interface allows a Python fallback.

## Related ADRs

- 0002 - related-to: the core service owns the SQLite file
- 0005 - depends-on: hybrid search uses FTS5 and `sqlite-vec`

## Supersedes

- None

## Superseded By

- None
