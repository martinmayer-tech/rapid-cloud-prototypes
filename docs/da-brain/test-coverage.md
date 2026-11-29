# da-brain test coverage

**Component:** da-brain
**Feature:** 0000007-da-brain-core

Run the suite with `cd src/da-brain && uv run pytest -q`. The last run on 2026-11-28 collected 254 tests. It passed 253 and skipped 1 in about 44 seconds.

The skipped test is `test_req_010_azure_service_embeds_two_short_texts`. It calls Azure OpenAI and skips unless you set `DA_BRAIN_AZURE_ENDPOINT`. Every other test runs offline with the fake embedder and a guard that blocks outside network access.

## Tests by file

| File | Tests | Covers |
|------|-------|--------|
| `tests/test_storage.py` | 56 | Schema, transactions, idempotent writes, keyword and vector search, the Python fallback |
| `tests/test_embedder.py` | 30 | Fake and Azure embedders, chunking, backend choice |
| `tests/test_core.py` | 41 | Core API routes, journal, writer, repair, vault failure |
| `tests/test_search.py` | 28 | Rank fusion, snippets, limits, recent context |
| `tests/test_hook.py` | 25 | Hook client, prompt and transcript handling, exit 0 |
| `tests/test_vault.py` | 21 | Vault files, frontmatter, repair, modes |
| `tests/test_client.py` | 16 | Core client, core start, racing adapters |
| `tests/test_mcp.py` | 13 | MCP tools, resource, errors, stdio subprocess |
| `tests/test_durability.py` | 8 | First start, restart, exit code 3, `SIGKILL` replay, no TCP listener, log privacy |
| `tests/test_config.py` | 6 | Settings, folder mode, network guard, request models |
| `tests/test_config_files.py` | 3 | The Claude Desktop and Claude Code config files |
| `tests/test_repo_scaffold.py` | 3 | Product id, layout instruction, backlog index |
| `tests/test_auth_hint.py` | 4 | The Azure sign-in error and the `az login` hint in the writer log |
| **Total** | **254** | |

## Tests by requirement

The count comes from the `req_0nn` in each test name.

| Requirement | Tests | Where | Acceptance criteria covered |
|-------------|-------|-------|-----------------------------|
| REQ-001 repo scaffold | 3 | `test_repo_scaffold.py` | Product id, layout, prose check of the backlog index |
| REQ-002 save memory | 17 | `test_core.py`, `test_client.py`, `test_mcp.py`, `test_config.py` | AC-1 saved memory is found. AC-2 bad input names the field. |
| REQ-003 log interaction | 16 | `test_core.py`, `test_client.py`, `test_mcp.py`, `test_config.py` | A queue id returns. Status moves from queued to stored. Bad input names the field. |
| REQ-004 search | 94 | `test_storage.py`, `test_search.py`, `test_embedder.py`, `test_core.py`, `test_mcp.py`, `test_client.py`, `test_auth_hint.py` | AC-1 a unique word ranks in the top three. AC-2 a failing embedder gives keyword hits. AC-3 repair fills vectors. |
| REQ-005 recent context | 7 | `test_search.py`, `test_mcp.py`, `test_core.py` | AC-1 the 10 newest memories and the projects. AC-2 an empty brain. |
| REQ-006 vault | 22 | `test_vault.py`, `test_core.py` | AC-1 a readable file. AC-2 repair restores a missing file. |
| REQ-007 Claude integration | 5 | `test_mcp.py`, `test_config_files.py` | AC-1 the stdio smoke test. AC-2 the config files parse and name `da-brain-mcp`. |
| REQ-008 hooks | 25 | `test_hook.py` | AC-1 one turn logged. AC-2 the hook exits 0 on any error. |
| REQ-009 core lifecycle | 51 | `test_durability.py`, `test_storage.py`, `test_core.py`, `test_client.py`, `test_mcp.py` | AC-1 first start and restart. AC-2 1,000 writes survive `SIGKILL` once. AC-3 start on demand and exit code 3. |
| REQ-010 offline tests and CI | 11 | `test_embedder.py`, `test_config.py` | The fake embedder, the data folder fixture, and the network guard. The CI workflow runs `pytest -q -m "not azure"`. |
| NFR-003 no TCP listener | 2 | `test_durability.py` | The core holds no TCP listening socket. |
| NFR-004 no text in logs | 1 | `test_durability.py` | A sentinel string never reaches `core.log`. |

## Test types for the component manifest

`component.yml` counts tests by file, as an approximation.

| Type | Tests | Files |
|------|-------|-------|
| unit | 151 | `test_storage.py`, `test_embedder.py`, `test_search.py`, `test_vault.py`, `test_config.py`, `test_config_files.py`, `test_repo_scaffold.py`, `test_auth_hint.py` |
| integration | 94 | `test_core.py`, `test_hook.py`, `test_client.py`, and 12 tests in `test_mcp.py` |
| e2e | 9 | `test_durability.py` and the stdio subprocess test in `test_mcp.py` |

## Gaps

- No test measures latency (backlog entry 0000023).
- No test runs the adapter against a core that dies after start (backlog entry 0000021).
- The Azure test runs only by hand, because CI has no Azure access.
- No test covers a `launchd` agent or Windows, because neither exists.
