# da-brain test coverage

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

Run the suite with `cd src/da-brain && uv run pytest -q`. Run `uv run ruff check` first, as CI does. The count below comes from `uv run pytest --collect-only -q`, which collected 457 tests in 23 files for release 0.2.0. Release 0.1.0 collected 254. This documentation unit did not run the suite, so the file holds no pass count.

The skipped test is `test_req_010_azure_service_embeds_two_short_texts`. It calls Azure OpenAI and skips unless you set `DA_BRAIN_AZURE_ENDPOINT`. Every other test runs offline with the fake embedder and a guard that blocks outside network access. The fixture in `tests/conftest.py` sets `DA_BRAIN_EXTRACTOR=off`, so no test reads the Keychain or calls the Claude API. Extractor, key, and CLI tests use a fake `security` script and fake clients that raise real SDK exceptions.

## Tests by file

The count comes from `pytest --collect-only`, so a parametrised test counts once for each case.

| File | Tests | Covers |
|------|-------|--------|
| `tests/test_storage.py` | 91 | Schema, transactions, idempotent writes, search, the Python fallback, extraction status, entities, relations, and expansion |
| `tests/test_extractor.py` | 55 | The extractor: one call for each interaction, dedupe, validation, pause and resume, 401 and 403, retries, log privacy |
| `tests/test_core.py` | 41 | Core API routes, journal, writer, repair, vault failure |
| `tests/test_keys.py` | 30 | The key provider, the Keychain fallback, credit-error detection, key privacy |
| `tests/test_embedder.py` | 30 | Fake and Azure embedders, chunking, backend choice |
| `tests/test_search.py` | 28 | Rank fusion, snippets, limits, recent context |
| `tests/test_hook.py` | 25 | Hook client, prompt and transcript handling, exit 0 |
| `tests/test_core_v2.py` | 21 | `hops` and `expand` on the route, the health counts, the `DA_BRAIN_EXTRACTOR` setting, extractor start |
| `tests/test_vault.py` | 21 | Vault files, frontmatter, repair, modes |
| `tests/test_cli.py` | 19 | `da-brain ask` and `status`, exit codes, prompt labels, key privacy |
| `tests/test_client.py` | 17 | Core client, core start, racing adapters, `expand` and `hops` |
| `tests/test_search_expand.py` | 16 | Expanded search: hops, via, ranking, limit |
| `tests/test_mcp.py` | 13 | MCP tools, resource, errors, stdio subprocess, `expand` and `hops` |
| `tests/test_origin.py` | 5 | S-015: `origin` on results, recent context rule, MCP prefix, CLI label |
| `tests/test_durability.py` | 8 | First start, restart, exit code 3, `SIGKILL` replay, no TCP listener, log privacy |
| `tests/test_upgrade.py` | 8 | The version 1 to 2 upgrade, the backup, idempotence |
| `tests/test_extraction_durability.py` | 7 | Logging never waits, a crash stores each memory once, vault and status failures |
| `tests/test_config.py` | 6 | Settings, folder mode, network guard, request models |
| `tests/test_auth_hint.py` | 4 | The Azure sign-in error and the `az login` hint in the writer log |
| `tests/test_config_files.py` | 3 | The Claude Desktop and Claude Code config files |
| `tests/test_repo_scaffold.py` | 3 | Product id, layout instruction, backlog index |
| `tests/test_lint.py` | 3 | The `ruff` config and the CI step |
| `tests/test_pipeline_fixes.py` | 3 | `version-files.txt` and the `edited` trigger |
| **Total** | **457** | |

## Tests by requirement, release 0.2.0

Test names keep the prefix `test_req_00n` from release 1, so the prefix does not map to the release 2 numbers. This table maps by file.

| Requirement | Tests | Where | Acceptance criteria covered |
|-------------|-------|-------|-----------------------------|
| REQ-001 memory extractor | 62 and the extractor setting tests | `test_extractor.py` (55), `test_extraction_durability.py` (7), `test_core_v2.py`, `test_storage.py` | AC-1 one call for each interaction. AC-2 duplicates at 0.92 never store. AC-3 logging never waits and each memory lands once. |
| REQ-002 key and credit safety | 30 and the pause tests | `test_keys.py` (30), `test_extractor.py` | AC-1 pause and resume. AC-2 Keychain first, then the environment. AC-3 no key in the log. |
| REQ-003 entity graph | 16 and the storage, route, client, and MCP tests | `test_search_expand.py` (16), `test_origin.py` (5), `test_storage.py`, `test_core_v2.py`, `test_client.py`, `test_mcp.py` | AC-1 normalised entities. AC-2 two-hop expansion. AC-3 the `hops` bound returns 422. |
| REQ-004 CLI | 19 and the health tests | `test_cli.py` (19), `test_core_v2.py` | AC-1 ask answers and logs. AC-2 exit codes 2, 3, and 4. AC-3 status. |
| REQ-005 Python lint | 3 | `test_lint.py` | AC-1 the config and the CI step |
| REQ-006 pipeline fixes | 3 | `test_pipeline_fixes.py` | AC-1 the version check. AC-2 the `edited` trigger. |
| REQ-007 schema upgrade | 8 | `test_upgrade.py` | AC-1 the upgrade keeps every row. AC-2 idempotence and no backup for a new brain. |

## Tests by requirement, release 0.1.0

The release 1 requirements keep their files. The `test_req_00n` prefix counts tests from both releases, because the new tests reuse the prefix.

| Requirement | Files |
|-------------|-------|
| REQ-001 repo scaffold | `test_repo_scaffold.py` |
| REQ-002 save memory, REQ-003 log interaction | `test_core.py`, `test_client.py`, `test_mcp.py`, `test_config.py` |
| REQ-004 search, REQ-005 recent context | `test_storage.py`, `test_search.py`, `test_embedder.py`, `test_core.py`, `test_mcp.py`, `test_client.py`, `test_auth_hint.py` |
| REQ-006 vault | `test_vault.py`, `test_core.py` |
| REQ-007 Claude integration | `test_mcp.py`, `test_config_files.py` |
| REQ-008 hooks | `test_hook.py` |
| REQ-009 core lifecycle | `test_durability.py`, `test_storage.py`, `test_core.py`, `test_client.py`, `test_mcp.py` |
| REQ-010 offline tests and CI | `test_embedder.py`, `test_config.py`. The CI workflow runs `ruff check`, then `pytest -q -m "not azure"`. |
| NFR-003 no TCP listener, NFR-004 no text in logs | `test_durability.py` |

## Test types for the component manifest

`component.yml` counts tests by file, as an approximation.

| Type | Tests | Files |
|------|-------|-------|
| unit | 301 | `test_storage.py`, `test_extractor.py`, `test_keys.py`, `test_embedder.py`, `test_search.py`, `test_vault.py`, `test_search_expand.py`, `test_upgrade.py`, `test_config.py`, `test_config_files.py`, `test_repo_scaffold.py`, `test_auth_hint.py`, `test_lint.py`, `test_pipeline_fixes.py` |
| integration | 147 | `test_core.py`, `test_core_v2.py`, `test_hook.py`, `test_client.py`, `test_cli.py`, `test_extraction_durability.py`, `test_origin.py`, and 12 tests in `test_mcp.py` |
| e2e | 9 | `test_durability.py` and the stdio subprocess test in `test_mcp.py` |

## Gaps

- No test measures latency (backlog entry 0000023).
- No test runs the adapter against a core that dies after start (backlog entry 0000021).
- The Azure test runs only by hand, because CI has no Azure access.
- No test calls the real Claude API or reads the real Keychain. Fakes stand in for both.
- No test re-extracts a `failed` interaction, because the feature does not exist (backlog entry 0000046).
- No test covers a `launchd` agent or Windows, because neither exists.
