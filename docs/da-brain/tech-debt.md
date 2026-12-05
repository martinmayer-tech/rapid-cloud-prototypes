# da-brain tech debt

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

Each row has a backlog entry in `plan/backlog/`.

| Entry | Item | Kind | Impact |
|-------|------|------|--------|
| [0000021](../../plan/backlog/0000021-da-brain-adapter-core-restart/entry.md) | An MCP adapter does not restart a core that dies after the adapter starts. Its tools return an unavailable error. | Tech debt | The human restarts Claude to recover. No data is lost. |
| [0000022](../../plan/backlog/0000022-da-brain-memory-update-delete/entry.md) | No API updates or deletes a memory. | Deliberate scope decision | A wrong memory stays until the human edits the database by hand. |
| [0000023](../../plan/backlog/0000023-da-brain-latency-benchmark/entry.md) | No latency target and no benchmark. | Deliberate scope decision | Search speed is unmeasured. The Python vector fallback scans every vector. |
| [0000024](../../plan/backlog/0000024-da-brain-shared-test-helpers/entry.md) | The tests copy their core start and stop helpers across files. | Tech debt | A change to core start needs edits in several test files. |
| [0000045](../../plan/backlog/0000045-da-brain-split-storage/entry.md) | `da_brain/storage.py` runs to 684 lines, over the 300-line guideline. The schema, the graph, and the extraction status methods share one class. | Tech debt | Review and change cost rise. Behaviour is unaffected. |
| [0000046](../../plan/backlog/0000046-da-brain-re-extract-failed/entry.md) | An interaction marked `failed` cannot be extracted again. No command or route moves it back to `pending`. | Deliberate scope decision | A refusal or invalid output leaves that interaction without memories. It stays searchable. |
| [0000042](../../plan/backlog/0000042-da-brain-expansion-room/entry.md) | Expansion gets no room when direct hits fill the limit. Expanded results fill only the slots that direct hits leave. | Deliberate scope decision | A search with `limit` equal to the number of hits returns no linked memories. Raise `limit` to see them. |
