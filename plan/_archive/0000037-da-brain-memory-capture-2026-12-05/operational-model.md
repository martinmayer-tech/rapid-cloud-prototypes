---
title: "Operational Model - da-brain memory capture"
summary: "How the release 2 core service runs its extractor, pauses, fails, and recovers on the human's Mac."
status: "draft"
version: "0.2.0"
---
# Operational Model - da-brain memory capture

**Feature:** 0000037-da-brain-memory-capture

Release 1 behaviour stays as recorded in `plan/_archive/0000007-da-brain-core-2026-11-29/operational-model.md`. This model adds release 2 changes.

## Runtime

| Process or thread | Started by | Lifetime |
|---------|-----------|----------|
| Core service (`da-brain-core`) | As release 1 | As release 1 |
| Extractor thread | The core, after journal replay | Until the core stops |
| CLI (`da-brain`) | The human in a terminal | One call per command |

## Start and upgrade

1. The core takes `core.lock` as in release 1.
2. If `brain.db` holds schema version 1 only, the core copies it to `brain.db.v1.bak` at mode `0600`, then applies version 2 in one transaction.
3. The core replays the journal, then starts the writer, the repair loop, and the extractor.
4. The extractor reads the key and works through `pending` interactions, oldest first.
5. On `SIGTERM`, the extractor finishes or abandons its current call. An abandoned interaction stays `pending`.

## Failure modes

| Failure | Behaviour | Recovery |
|---------|-----------|----------|
| No key | Interactions go `paused`. Logging and search work. | Store the key in the Keychain. The extractor tries again within an hour. |
| Credit error | Interactions go `paused`. No call for an hour. | The credit renews, and the next hourly try resumes extraction. |
| Refusal or bad output | The interaction goes `failed` and stays searchable | None. Re-extraction is out of scope. |
| Network error or 5xx | The SDK retries twice, then the interaction stays `pending` | The extractor tries it again on its next pass |
| Crash during extraction | The interaction stays `pending`. A journaled entry replays once. | The next start resumes |
| Upgrade fails | The transaction rolls back, and the core exits non-zero | Restore from `brain.db.v1.bak` if needed |

## Observability

- New log events: `extraction_done`, `extraction_paused`, `extraction_failed`, with interaction ids, counts, and reasons only.
- `GET /v1/health` adds counts of interactions by extraction status.
- `da-brain status` prints those counts and whether a key exists.
