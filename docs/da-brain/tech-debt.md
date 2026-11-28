# da-brain tech debt

**Component:** da-brain
**Feature:** 0000007-da-brain-core

Each row has a backlog entry in `plan/backlog/`.

| Entry | Item | Kind | Impact |
|-------|------|------|--------|
| [0000021](../../plan/backlog/0000021-da-brain-adapter-core-restart/entry.md) | An MCP adapter does not restart a core that dies after the adapter starts. Its tools return an unavailable error. | Tech debt | The human restarts Claude to recover. No data is lost. |
| [0000022](../../plan/backlog/0000022-da-brain-memory-update-delete/entry.md) | No API updates or deletes a memory. | Deliberate scope decision | A wrong memory stays until the human edits the database by hand. |
| [0000023](../../plan/backlog/0000023-da-brain-latency-benchmark/entry.md) | No latency target and no benchmark. | Deliberate scope decision | Search speed is unmeasured. The Python vector fallback scans every vector. |
| [0000024](../../plan/backlog/0000024-da-brain-shared-test-helpers/entry.md) | The tests copy their core start and stop helpers across files. | Tech debt | A change to core start needs edits in several test files. |
| [0000025](../../plan/backlog/0000025-da-brain-azure-login-log-hint/entry.md) | The core log does not name `az login` when Azure sign-in fails. | Tech debt | The human must read the run guide to find the cause. |
