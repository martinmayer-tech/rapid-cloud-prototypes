---
title: "ADR 0002: da-brain data ownership"
summary: "The da-brain core service is the only owner and writer of brain.db, the journal, and the vault."
status: "proposed"
component: "da-brain"
version: "0.1.0"
---
# ADR-0002 - da-brain data ownership

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Component:** da-brain
**File:** `docs/adr/0002-da-brain-data-ownership.md`
**Date:** 2026-11-28

## Context

Claude Desktop and Claude Code each start their own MCP process, and Claude Code hooks run as more processes. If each process wrote to SQLite, they would collide, and SQLite allows one writer at a time. The human proposed a core API layer with a built-in queue to remove the collisions.

## Decision

The da-brain core service is the only owner of the data folder. It alone writes `brain.db`, `journal/`, and `vault/`. MCP adapters and the hook client never open those files. They call the core API on the Unix socket. The hook client's `pending/` files hold one prompt between two hook calls and belong to the hook client.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| Each MCP process writes SQLite directly | No extra process | Write collisions across processes. A busy timeout fails calls. | The human rejected errors on collision |
| On-disk spool that any process applies | No long-running service | Every process still writes the database, and the logic spreads across processes | Superseded in discovery by the core API proposal |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | The core service owns the data. Adapters and hooks are clients. |

## Consequences

**Positive:**
- One writer removes write collisions entirely.
- Release 3 can put the same core API in a cloud container.

**Negative:**
- A long-running process must exist, so the adapters must start it on demand.

**Risks:**
- R-009: two adapters may start the core at once. The lock file decides the winner.

## Related ADRs

- 0003 - extends: the core API and write queue
- 0001 - related-to: the SQLite store

## Supersedes

- None

## Superseded By

- None
