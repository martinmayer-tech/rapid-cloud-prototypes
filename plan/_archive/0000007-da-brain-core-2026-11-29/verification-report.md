---
title: "Verification Report - 0000007-da-brain-core"
summary: "What P3 ran and observed for each acceptance criterion of da-brain core."
---
# Verification Report - 0000007-da-brain-core

## What ran

- A script started the real core service with `python -m da_brain.core` in a private data folder, with the fake embedder. It sent HTTP requests with `curl --unix-socket` to `core.sock`.
- It inspected `brain.db` with `sqlite3`, the vault files, the file modes, `/proc` socket tables, and `core.log`.
- It started the MCP adapter as a stdio subprocess with the official MCP client, the way Claude Desktop starts it.
- It piped Claude Code hook payloads into `python -m da_brain.hook`.
- It stopped every process it started. The run took about 20 seconds.
- A second run started the core with `DA_BRAIN_EMBEDDER=azure` and no Azure settings, to observe the keyword-only path.

## Per criterion

| Requirement | Criterion | Method | Outcome | Observation |
|-------------|-----------|--------|---------|-------------|
| REQ-001 | AC-1 product and layout | File inspection | verified | `product.yml` holds the id. The layout instruction names `src/{id}/`, `docs/{id}/`, and `docs/{id}/migrations/`. |
| REQ-001 | AC-2 backlog index | Command | verified | `prose-check.mjs check --files plan/backlog/index.md` exits 0. |
| REQ-002 | AC-1 memory stored | HTTP and DB | verified | `POST /v1/memories` returned 202. `memories` held one `decision` row with tag `da-brain`. |
| REQ-002 | AC-2 bad input | HTTP and MCP | verified | Category `other` and empty content returned 422 with `field` set. The journal gained no file. The MCP tool returned an error that names `category`. |
| REQ-003 | AC-1 interaction stored | HTTP and DB | verified | 202, then one row with session id, tags, a UTC timestamp ending in Z, and two embedded chunks. |
| REQ-003 | AC-2 queued while busy | HTTP timing | verified | With a 20 ms writer delay, 300 POSTs took 2,989 ms in all while 177 writes waited in the journal. |
| REQ-004 | AC-1 ranked results with citations | HTTP | verified | A search for `graph` ranked the matching memory first, with type, id, timestamp, and category. |
| REQ-004 | AC-2 keyword search without vectors | HTTP and log | verified | With the Azure embedder unconfigured, a search found the memory with `"vector": false`. `core.log` held one `embedding_failed` warning. |
| REQ-004 | AC-3 missing embeddings filled at start | Tests only | unverified (docs only) | Covered by `test_core.py` repair tests. The run did not observe a fill, because the fake embedder never fails. |
| REQ-005 | AC-1 recent memories and projects | HTTP and MCP | verified | `GET /v1/recent-context` listed the memory. The MCP resource rendered `# Recent context`. |
| REQ-005 | AC-2 empty brain | Tests only | unverified (docs only) | Covered by `test_mcp.py` and `test_search.py`. |
| REQ-006 | AC-1 vault file written | File inspection | verified | One `.md` file at mode 600, with YAML frontmatter holding id, category, and tags. |
| REQ-006 | AC-2 vault repair | File inspection | verified | After a test deleted the file and the core restarted, the file existed again. |
| REQ-007 | AC-1 stdio smoke test | MCP client | verified | The adapter listed 3 tools. `save_memory`, `log_interaction`, and `search_brain` worked over stdio. |
| REQ-007 | AC-2 config files parse | Tests only | unverified (docs only) | `test_config_files.py` parses both files. |
| REQ-007 | Claude Desktop end to end | Not run | not-verifiable | Needs Claude Desktop on a Mac. The run guide lists the human's check. |
| REQ-008 | AC-1 one turn logged | Hook and DB | verified | `UserPromptSubmit` then `Stop` stored one row with the prompt, the last assistant text, and tag `claude-code`. The pending file was gone. |
| REQ-008 | AC-2 hook never blocks | Hook timing | verified | A payload that is not JSON exited 0 in 92 ms with one stderr line naming only `JSONDecodeError`. |
| REQ-009 | AC-1 first start | Files and modes | verified | Folder 700, socket 600, database 600. Health reported schema version 1. |
| REQ-009 | AC-2 forced stop durability | SIGKILL and DB | verified | 300 writes, SIGKILL with 177 pending, restart, then 300 rows and 300 distinct request ids. The 1,000-write test also passes. |
| REQ-009 | AC-3 single instance | Process | verified | A second core printed that a core already runs, and exited 3. |
| REQ-010 | AC-1 offline tests | Test run | verified | 252 passed with the network guard on and no Azure settings. |
| REQ-010 | AC-2 CI runs the tests | CI | not-verifiable | Marked CI in the plan. The first pull request run checks it. |
| NFR-003 | No TCP listener | /proc tables | verified | The core held 0 listening TCP sockets. The container has no `/proc/net/tcp6`, so the check read IPv4 only. |
| NFR-004 | No text in logs | Log search | verified | A sentinel sent in a request appeared 0 times in `core.log`. |
| Azure | Real embeddings | Not run | not-verifiable | No Azure subscription or credentials in this session. The `azure` test skips. |
| Shutdown | SIGTERM | Process | verified | The core exited 0 on SIGTERM. |

## Defect found and fixed

The MCP adapter's stderr held the URL `GET /v1/search?q=British+English`. `httpx2` logs request URLs at INFO, and Claude Desktop keeps MCP server stderr in its logs. P3 cycle 2 set the HTTP client loggers to WARNING. A rerun showed 0 stderr lines from the adapter.

## Coverage map

| Requirement | Tests | Files |
|-------------|-------|-------|
| REQ-001 | 3 | `test_repo_scaffold.py` |
| REQ-002 | 17 | `test_core.py`, `test_mcp.py`, `test_client.py`, `test_config.py` |
| REQ-003 | 16 | `test_core.py`, `test_mcp.py`, `test_client.py`, `test_config.py` |
| REQ-004 | 94 | `test_search.py`, `test_storage.py`, `test_embedder.py`, `test_auth_hint.py`, `test_client.py` |
| REQ-005 | 7 | `test_search.py`, `test_mcp.py`, `test_core.py` |
| REQ-006 | 22 | `test_vault.py`, `test_core.py` |
| REQ-007 | 5 | `test_mcp.py`, `test_config_files.py` |
| REQ-008 | 25 | `test_hook.py` |
| REQ-009 | 51 | `test_storage.py`, `test_core.py`, `test_durability.py`, `test_client.py` |
| REQ-010 | 10 | `test_config.py`, `test_embedder.py` |
| NFR-003, NFR-004 | 3 | `test_durability.py` |
