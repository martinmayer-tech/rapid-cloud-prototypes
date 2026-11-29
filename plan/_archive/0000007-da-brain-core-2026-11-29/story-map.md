---
title: "Story Map - 0000007-da-brain-core"
summary: "The backbone of activities and steps, with the requirement that covers each step."
---
# Story Map - 0000007-da-brain-core

> Each row is one step under an activity. The Requirement cell names a requirement or a gap.

## Backbone

| Activity | Step | Story | Requirement |
|----------|------|-------|-------------|
| Set up the repo | Declare the product id | US-001 | REQ-001 |
| Set up the repo | Fix the prototype folder layout | US-001 | REQ-001 |
| Set up the repo | Commit the backlog index without a prose breach | US-001 | REQ-001 |
| Install da-brain | Install with `uv sync` and sign in with `az login` | US-007 | REQ-007 |
| Install da-brain | Add the Claude Desktop and Claude Code config | US-007 | REQ-007 |
| Install da-brain | Install the Claude Code hooks | US-008 | REQ-008 |
| Run the brain | Start the core service on the first tool call | US-009 | gap: added as US-009 |
| Run the brain | Create the data folder, database, schema, and vault | US-009 | REQ-009 |
| Run the brain | Refuse a second core service | US-009 | REQ-009 |
| Run the brain | Replay queued writes after a stop | US-009 | REQ-009 |
| Capture | Save a memory on request | US-002 | REQ-002 |
| Capture | Log a request and answer pair | US-003 | REQ-003 |
| Capture | Log each Claude Code turn through hooks | US-008 | REQ-008 |
| Capture | Queue writes while the writer is busy | US-003 | REQ-003 |
| Recall | Search memories and interactions by meaning and keyword | US-004 | REQ-004 |
| Recall | Read recent context at session start | US-005 | REQ-005 |
| Recall | Keep keyword search working when embeddings fail | US-004 | REQ-004 |
| Browse | Read memories as Markdown in Obsidian | US-006 | REQ-006 |
| Browse | Repair missing vault files from the database | US-006 | REQ-006 |
| Browse | Edit a vault file and sync it back | none | gap: out of scope |
| Maintain | Run the tests offline with a fake embedder | US-010 | gap: added as US-010 |
| Maintain | Run the tests in CI on every PR | US-010 | REQ-010 |
| Maintain | Update or delete a stored memory | none | gap: out of scope |

## Gaps

- Start the core service on the first tool call: the continuity path and AC-15 imply it. It became US-009 and REQ-009, with AC-3 and AC-14.
- Run the tests offline and in CI: AC-10 and AC-11 imply it, so it became US-010 and REQ-010.
- Edit a vault file and sync it back: the design lists it as out of scope. The database stays the source of truth.
- Update or delete a stored memory: no story or criterion asks for it. Out of scope. The data stays until the human deletes the data folder.
