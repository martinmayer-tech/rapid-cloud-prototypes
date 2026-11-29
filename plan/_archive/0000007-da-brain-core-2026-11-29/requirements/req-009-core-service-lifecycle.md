---
title: "Requirement: REQ-009 - Core service lifecycle and durability"
summary: "The core service starts on demand, runs once, sets up the data folder, and replays queued writes."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-009 - Core service lifecycle and durability

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-009
**Priority:** must-have

## User Story

As a Claude user, I rely on the brain to start itself and survive a crash, so that capture needs no care from me.

## Functional Requirements
- The data folder is `~/.da-brain/`, or `DA_BRAIN_HOME` when set. The core creates it at mode `0700`.
- The core creates `brain.db` with write-ahead logging, the schema, `vault/`, and `journal/` on first start. A second start changes nothing.
- The core listens on `core.sock` in the data folder at mode `0600`, and on no TCP port.
- A lock file `core.lock` held with `fcntl` stops a second core from starting. The second process exits with code 3 and a clear message.
- If an MCP adapter or hook client cannot reach the socket, it starts the core as a detached process.
- It then waits up to 10 seconds for the socket.
- The API writes each write request to `journal/{time_ns}-{request_id}.json` through a temporary name and rename, before it returns `202`.
- The writer moves an entry it cannot store to `journal/failed/`.
- The writer stores each journal entry in one transaction, then deletes the entry. The stored row keeps the `request_id` under a unique index.
- At start, the writer replays every journal entry in file-name order. The writer skips a `request_id` it already stored.

## Acceptance Criteria
- [ ] AC-1: First start and idempotent restart (brief AC-3)
  - Given an empty `DA_BRAIN_HOME`
  - When the core starts, stops, and starts again
  - Then the folder holds `brain.db`, `vault/`, and `journal/`, with the folder at `0700` and the socket at `0600`
  - And the second start leaves the schema version and file list unchanged
- [ ] AC-2: Every queued write survives a forced stop once (brief AC-14, durability NFR)
  - Given a running core with a slowed writer
  - When a test queues 1,000 writes, stops the core with `SIGKILL` part-way, and restarts it
  - Then the brain holds exactly 1,000 distinct rows once the queue drains
- [ ] AC-3: Start on demand and single instance (brief AC-15)
  - Given no core runs
  - When an MCP adapter starts, and then a test starts a second core by hand
  - Then the adapter's first call succeeds
  - And the second core exits with code 3

## Dependencies
- None. Other requirements depend on this one.
