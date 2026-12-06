# da-brain risk

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture
**Overall level:** medium

The full registers are `plan/_archive/0000007-da-brain-core-2026-11-29/risk-register.md` for R-001 to R-013 and `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/risk-register.md` for R-014 to R-025. These tables record how each risk stands in the code.

| ID | Risk | Status in the code |
|----|------|--------------------|
| R-001 | `sqlite-vec` fails to load | The core falls back to the table `chunk_vec_py` and computes cosine distance in Python. Tests cover the fallback. The fallback scans every vector, so it slows as the brain grows. The core logs `event=vector_backend_fallback` when it falls back. |
| R-002 | A replay stores a write twice | A unique index on `request_id`. The writer skips a stored id and removes its journal file. The durability test queues 1,000 writes, sends `SIGKILL`, and counts 1,000 rows. |
| R-003 | The release overruns its budget | The release shipped streamable HTTP and dropped the optional `launchd` file. |
| R-004 | Azure OpenAI is unreachable or the login expired | Rows store without vectors. Keyword search works. The repair thread fills vectors at start and every 10 minutes. After a sign-in failure, the core log warns with `event=azure_sign_in_failed`, and the hint names `az login`. |
| R-005 | Another local user reads the brain | The data folder is `0700`, the socket is `0600`, and no TCP port opens. Tests check the modes and the listeners. The optional `--http` adapter mode opens an unauthenticated port on 127.0.0.1 (finding S-001, entry 0000026). |
| R-006 | Personal text reaches git, logs, or a third party | Logs hold event names, ids, and counts. A test writes a sentinel and searches the log. `.gitignore` excludes the data files. |
| R-007 | Vault files sync off the Mac | The run guide warns about iCloud and Obsidian Sync. The default folder sits outside iCloud Drive. |
| R-008 | Chat capture depends on Claude calling `log_interaction` | Claude Code hooks log every turn. Chat instructions steer Claude Desktop. The risk stays accepted for chat. |
| R-009 | Two adapters start the core at once | The `fcntl` lock lets one core win. The other exits with code 3. A test starts two adapters. |
| R-010 | The hook payload or transcript format changes | The hook exits 0 on any error. Tests pin a sample payload. |
| R-011 | Azure OpenAI terms apply to embedded text | Accepted. The human owns the subscription. The run guide names the data flow. |
| R-014 | Extraction sends every interaction to the Claude API a second time | The run guide names the data flow. The hooks stay opt-in. `DA_BRAIN_EXTRACTOR=off` stops every call and every key read. |
| R-015 | Haiku returns duplicates or noise | The extractor keeps at most 10 memories for each interaction. It drops a candidate at cosine 0.92 or more to a stored memory or an earlier candidate. When embedding fails, it compares normalised text. |
| R-016 | The extractor misreads a credit error as a fatal error | `keys.is_credit_error` counts any 402, a 429 that names a spend limit, and a 400 that says the credit balance is too low. Tests replay each body. A credit error pauses every pending interaction for one hour. |
| R-017 | A pack setup refresh restores the `ravintio-zero/component.yml` line in `version-files.txt` | `tests/test_pipeline_fixes.py` fails if the line returns. The 0.2.0 changelog names the fix. |
| R-018 | The release overruns its budget | The release shipped every requirement, including the CLI. |
| R-019 | The key leaks through a log line, an exception, or a test fixture | The key stays in process memory. Log lines hold event names, ids, counts, and exception class names. `tests/test_keys.py` and `tests/test_extractor.py` search the log for a sentinel key. Every test uses a fake key. |
| R-020 | The upgrade damages a 0.1.0 brain | `Storage.migrate` copies a version 1 brain to `brain.db.v1.bak` at mode `0600` and never overwrites it. Version 2 applies in one transaction. `tests/test_upgrade.py` counts rows before and after. |
| R-021 | A dense graph slows expansion | `hops` stops at 3. Expansion walks one query for each hop with a visited set, so cost grows with the links and not with the paths. A test runs a hub entity. |
| R-022 | Extracted text holds instructions that steer a later session | Every result carries `origin`. `search_brain` and `brain://recent-context` mark extracted memories `(extracted, unverified)`, and recent context leaves out extracted preferences and decisions (finding S-015, commit 4280202). The CLI labels the context as stored data, shows `origin`, and escapes `<` in it. A label warns the model and does not block it (entry 0000028). |
| R-023 | Editing `version-files.txt` makes two pack suites fail that pass on the base commit | Accepted by the human. `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/baseline-failures.md` lists them. |
| R-024 | Haiku 5.5 rejects `output_config.format` | Not realised. The extractor sends `output_config.format` with a JSON schema. The strict-tool fallback stays unused. |
| R-025 | The `security` command is missing or prompts for access | `keys.get_api_key` gives the command 5 seconds, then reads `ANTHROPIC_API_KEY`. A test covers a missing command and a timeout. |

## Residual risks

- An adapter does not restart a core that dies after the adapter starts (backlog entry 0000021).
- The vault files hold personal text in plain Markdown. Disk encryption on the Mac protects them at rest.
- `brain.db` and the vault have no backup (backlog entry 0000012).
- A vault file edited by hand can differ from the database. Repair writes only missing files, so it never overwrites a hand edit.
- An interaction marked `failed` never gets another extraction (backlog entry 0000046).
- Expansion can return nothing when direct hits fill the limit (backlog entry 0000042).
- Extraction can lag up to one hour after the credit renews, and a wrong key pauses extraction until the human fixes it.
- The extractor sends each full interaction to the Claude API. `da-brain ask` also sends its top 5 results, which can hold interaction snippets.
- Entity names merge when two different things share a normalised name.
