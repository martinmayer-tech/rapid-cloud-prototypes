---
title: "Operational Model - da-brain core"
summary: "How the local da-brain core service starts, runs, fails, and recovers on the human's Mac."
status: "draft"
version: "0.1.0"
---
# Operational Model - da-brain core

**Feature:** 0000007-da-brain-core

## Runtime

| Process | Started by | Lifetime |
|---------|-----------|----------|
| Core service (`da-brain-core`) | The first MCP adapter or hook client that finds no socket | Until the Mac restarts or the human stops it |
| MCP adapter (`da-brain-mcp`) | Claude Desktop or Claude Code | One per Claude client session |
| Hook client (`da-brain-hook`) | Claude Code hooks | One call per hook event |

## Start and stop

1. A client connects to `core.sock`. If that fails, it starts `da-brain-core` detached and waits up to 10 seconds.
2. The core takes `core.lock`. If another core holds it, the new one exits with code 3.
3. The core creates the data folder and schema if missing, then replays the journal and repairs missing vectors and vault files.
4. The core stops cleanly on `SIGTERM`, after the current transaction.

## Failure modes

| Failure | Behaviour | Recovery |
|---------|-----------|----------|
| Forced stop or crash | Journal entries stay on disk | The next start replays them once |
| Azure OpenAI unreachable or login expired | Rows store without vectors. Search returns keyword results. | The writer retries missing vectors at start and every 10 minutes. Run `az login`. |
| Vault write fails | The row stays | The next start writes missing vault files |
| Disk full | The API returns an error and journals nothing | Free disk space |

## Observability

- Structured log lines to `core.log` in the data folder, rotated at 5 MB, 3 files kept.
- Log lines hold event names, ids, lengths, and timings, never request or output text.
- `GET /v1/health` reports the schema version and the count of pending writes.
