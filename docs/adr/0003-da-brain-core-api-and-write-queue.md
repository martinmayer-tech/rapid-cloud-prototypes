---
title: "ADR 0003: da-brain core API and write queue"
summary: "The core serves HTTP on a Unix socket and journals each write before it returns 202, with one writer thread."
status: "proposed"
component: "da-brain"
version: "0.1.0"
---
# ADR-0003 - da-brain core API and write queue

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Component:** da-brain
**File:** `docs/adr/0003-da-brain-core-api-and-write-queue.md`
**Date:** 2026-11-28

## Context

ADR-0002 makes the core service the only writer. Embedding is slow because it calls Azure OpenAI. The design requires 0 lost and 0 duplicated writes across a forced stop. Local security needs no network port.

## Decision

- The core serves HTTP under `/v1/` on `core.sock` in the data folder, at mode `0600`, with no TCP port.
- Each write request gets a `request_id`. The API writes `journal/{time_ns}-{request_id}.json` through a temporary name and rename, then enqueues it, then returns `202` with the id.
- One writer thread embeds and stores each entry in one SQLite transaction, then deletes the journal file.
- Each stored row keeps `request_id` under a unique index. At start, the writer replays the journal and skips ids it already stored.
- Reads go straight to SQLite through write-ahead logging and never wait for the queue.
- A `core.lock` file held with `fcntl` allows one core. Clients start the core on demand.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| TCP on `127.0.0.1` with a token | Works on every platform | Opens a port any local process can reach. Needs token handling. | File permissions on a socket are simpler and safer on a Mac |
| In-memory queue only | Less code | Loses queued writes on a crash | Fails the durability target |
| Synchronous writes | Callers know the row exists | Claude waits for each embedding | Embedding latency would slow every turn |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Defines the core API, the journal, and the writer |

## Consequences

**Positive:**
- A crash loses no write and doubles none.
- Callers return in milliseconds, whatever Azure's latency.

**Negative:**
- A write is searchable only after the writer stores it, normally within seconds.
- The core needs Unix sockets and `fcntl`, so Windows is out of scope.

**Risks:**
- R-002: a crash between commit and journal delete. The unique index makes the replay safe.

## Related ADRs

- 0002 - depends-on: the core owns the data
- 0004 - related-to: the writer calls the embedder

## Supersedes

- None

## Superseded By

- None
