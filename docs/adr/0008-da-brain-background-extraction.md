---
title: "ADR 0008: da-brain background extraction through the journal"
summary: "The core extracts memories in its own thread with Haiku 5.5, and stores each extraction through the write journal so it lands once."
status: "accepted"
component: "da-brain"
version: "0.2.0"
---
# ADR-0008 - da-brain background extraction through the journal

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Component:** da-brain
**File:** `docs/adr/0008-da-brain-background-extraction.md`
**Date:** 2026-11-29

## Context

Release 1 stores whole interactions. Release 2 turns each one into short memories, entities, and relations. Logging must never wait for extraction, a failed extraction must lose nothing, and each memory must land once (design durability target). ADR-0003 routes every write through a journal and one writer.

## Decision

- An extractor thread in the core takes `pending` interactions, oldest first, one at a time.
- It calls `claude-haiku-5-5` with `output_config.format` (a JSON schema) and `output_config.effort` `low`, non-streaming, `max_tokens` 4096.
- It sends the schema through `anthropic.transform_schema`, which moves `maxItems` and number bounds into descriptions. Pydantic checks the bounds after the call.
- A connection error, 408, 429, or 5xx leaves the interaction `pending` for a later pass.
- It deduplicates candidates by embedding at cosine 0.92. When the embedder fails, it compares normalised text.
- It journals one `extraction` entry per interaction, with request id `uuid5(interaction_id, "extraction")`. The unique `request_id` index makes a replay a no-op.
- The writer stores the memories, chunks, entities, relations, and the status `done` in one transaction, then writes vault files.
- A refusal or schema failure sets `failed`. Haiku 5.5 has no server-side refusal fallback, so the extractor does not retry a refusal.
- `extraction_status` on `interactions` holds the queue. No separate queue table.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| Extract inside `POST /v1/interactions` | No thread and no status column | Logging waits on the API | Breaks the durability target |
| A separate extractor process | Isolates crashes | A second writer, or a second socket client | ADR-0002 names one writer |
| Message Batches API | Half price | Results arrive up to 24 hours later | Memories should appear within the session |
| A strict tool with `tool_choice` `auto` | Works on older models | The model may skip the tool | Kept as the fallback for assumption A-002 |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | New extractor thread, new journal kind, writer changes |

## Consequences

**Positive:**
- Logging stays as fast as release 1.
- A crash or restart resumes from the `pending` status, and the unique journal request id stops a second store of one extraction.

**Negative:**
- Every interaction goes to the Claude API a second time (R-014).
- Extraction runs one at a time, so a backlog after the upgrade drains slowly.

**Risks:**
- Haiku returns noise or near-duplicates (R-015).

## Related ADRs

- ADR-0002 - depends-on
- ADR-0003 - extends
- ADR-0009 - related-to
