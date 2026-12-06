---
title: "Verification Report - 0000037-da-brain-memory-capture"
summary: "What P3 ran and observed for each acceptance criterion of da-brain 0.2.0 memory capture."
---
# Verification Report - 0000037-da-brain-memory-capture

## What ran

- A launcher script started the real core components in a scratch data folder with the fake embedder. It injected a stub Claude client into the `Extractor`. The journal, writer, storage, vault and HTTP routes were real. This method appears below as "real core components, stub model".
- The driver sent HTTP requests with `curl --unix-socket` to `core.sock`. It read `brain.db` with Python `sqlite3`, the vault files, the file modes and `core.log`.
- It sent `SIGKILL` to a core that held a blocked stub call, then restarted the core on the same folder.
- A fake clock file moved the extractor clock forward, so the one-hour pause ended without a wait.
- It built a genuine version 1 brain from the release 1 schema in `tests/test_upgrade.py`, with 1536-dimension vectors. It then started the real `python -m da_brain.core` on it.
- It started the real core with `DA_BRAIN_EXTRACTOR=claude` and no key. The extractor made no API call because no key existed.
- It ran `uv run da-brain ask` and `uv run da-brain status` as real commands. It called `da_brain.cli.run` in-process with a stub Opus client for the answer, credit and refusal cases.
- It ran `uv run ruff check`, `version-files.mjs check`, the full test suite (451 passed, 1 deselected), and read the workflow files.
- No run used a real key, called the Claude API or touched `~/.da-brain`. The `security` command does not exist on Linux, so a fake `security` script covered the Keychain order. The driver stopped every process it started.

## Per criterion

| Requirement | Criterion | Method | Outcome | Observation |
|-------------|-----------|--------|---------|-------------|
| REQ-001 | AC-1 one extraction per interaction | Real core components, stub model | verified | The stub received 1 call with model `claude-haiku-5-5`, effort `low` and a `json_schema` format. Two memories stored with a source interaction id, a category and a vault file each. The interaction reached `done`. |
| REQ-001 | AC-2 duplicates never store | Real core components, stub model | verified | A candidate at cosine 0.92 to a stored memory did not store. A candidate at 0.91 stored. |
| REQ-001 | AC-3 logging never waits | Real core components, stub model, `SIGKILL` | verified | With a stub that blocks 5 seconds, the `202` returned in 11 ms. After `SIGKILL` mid-call, the interaction stayed `pending`. After restart it reached `done` with 2 memories and 2 distinct request ids. |
| REQ-001 | AC-3 error stub | Real core components, stub model | verified | A stub connection error left the interaction stored and `pending`, as REQ-001 requires for transient errors. |
| REQ-001 | `SIGKILL` between the extraction journal write and the store | Tests only | unverified (docs only) | The run killed the core during the model call only. `test_extraction_durability.py` covers the later kill point, and the full suite passes. |
| REQ-001 | Real Haiku call and output quality | Not run | not-verifiable | No key exists, and the run must not spend credit. |
| REQ-002 | AC-1 pause and resume | Real core components, stub model, fake clock | verified | A 402 `billing_error` paused both interactions after 1 call. No call followed in the next 4 seconds. After the clock passed 1 hour, the 400 "credit balance is too low" body paused them again after 1 more call. After a second hour the stub succeeded and both reached `done`. The log held 2 `extraction_paused reason=credit` lines. |
| REQ-002 | AC-2 key order | Fake `security` command, real key provider | verified | The Keychain key won over `ANTHROPIC_API_KEY`. With `security` exiting 44, the environment key won. With neither, the provider returned `None` and `key_status` returned `missing`. |
| REQ-002 | AC-2 pause with reason `no_key` | Real core, no key | verified | Two interactions went to `paused`. `core.log` held one `extraction_paused reason=no_key` line. No API call happened. |
| REQ-002 | AC-3 no key in logs | Real core components, stub model, fake `security` | verified | The sentinel key came from the fake `security`. After one success, one invalid-output failure and one credit pause, `core.log` and the core stderr held 0 occurrences. |
| REQ-002 | 401 and 403 pause with reason `auth` | Tests only | unverified (docs only) | The run did not send a 401 or 403. `test_extractor.py` covers it. |
| REQ-003 | AC-1 normalised entities | Real core components, stub model | verified | Entities `Azure  OpenAI` and `azure openai` gave 1 entity row with the first spelling. Both memories linked to it, and the repeated relation stored once. |
| REQ-003 | AC-2 two-hop expansion | Real core components, stub model, keyword-only search | verified | With only memory A matching, `expand=true&hops=2` returned B at `hops` 1 via X and C at `hops` 2 via X and Y. With `expand` false, C was absent. `hops=1` stopped at B. `limit=1` returned 1 result. |
| REQ-003 | AC-3 hops bound | Real core components | verified | `hops` 0 and 4 returned `422` with `field` set to `hops`. The same held with `expand=false`. |
| REQ-003 | `search_brain` MCP passes `expand` and `hops` | Tests only | unverified (docs only) | The run did not start the MCP adapter. `test_search_expand.py` covers it. |
| REQ-004 | AC-1 ask answers and logs | Real CLI code, real core, stub model | verified | The stub received model `claude-opus-5-5`, the beta `server-side-fallback-2026-07-01`, `fallbacks` `default`, adaptive thinking and effort `medium`. Both stored memories appeared in the context. Stdout held the answer, a `Sources:` line with 2 ids and a `Model:` line. The exit code was 0 and one interaction tagged `cli` with session `cli-2026-12-05` stored. |
| REQ-004 | AC-2 clear failures | Real CLI code, real core, stub model | verified | A missing key gave exit 2, a stub 402 gave exit 3 and a stub refusal gave exit 4. Each wrote one stderr line that names the cause. The interaction count did not change. |
| REQ-004 | AC-2 missing key with the real command | `uv run da-brain ask` | verified | Exit 2 with one stderr line naming the missing key. The command started no core. |
| REQ-004 | AC-3 status | `uv run da-brain status` against a core with all four states | verified | Output held `schema: 2`, `pending: 1`, `done: 1`, `paused: 2`, `failed: 1` and `key: missing`. Exit code 0. |
| REQ-004 | Exit 5 core unavailable | `uv run da-brain status` | verified | A data folder path of 131 characters made the core stop at start, and the command exited 5 after 4 seconds. The run could not use an empty folder, because `ensure_core` then starts a working core. |
| REQ-004 | Exit 1 usage error and a failed log write after an answer | Real command for usage, otherwise not run | verified for usage only | An unknown subcommand exited 1. The run did not force a log-write failure. `test_cli.py` covers the warning. |
| REQ-004 | Exit 3 and 4 against the real Opus model | Not run | not-verifiable | No key exists, and the run must not spend credit. |
| REQ-005 | AC-1 ruff passes | `uv run ruff check` | verified | Exit 0 with "All checks passed". A file with an unused import and a missing space exited 1, so the check does catch defects. |
| REQ-005 | AC-1 CI step before tests | File inspection | verified | `da-brain.yml` runs `uv run ruff check` at the Lint step, before the `uv run pytest` step. |
| REQ-005 | Config, pin and ignore rule | File inspection | verified | `pyproject.toml` pins `ruff~=0.17.6` and sets `py312`, line length 120 and rules E, F, W, I, B, UP. `uv.lock` holds ruff. `.gitignore` holds `.ruff_cache/`, and `git check-ignore` matches `src/da-brain/.ruff_cache/`. |
| REQ-006 | AC-1 version check | `version-files.mjs check` | verified | Exit 0. `version-files.txt` no longer lists `ravintio-zero/component.yml`, which holds `0.152.0`. The product version still reads 0.1.0 until the ship phase bumps it, so the check ran against 0.1.0 and not 0.2.0. |
| REQ-006 | AC-2 edited PRs re-run | File inspection and YAML parse | verified | `on.pull_request.types` parses to `opened, edited, synchronize, reopened, closed`. |
| REQ-006 | 0.2.0 changelog names the fix | Not run | not-verifiable | The ship phase writes the changelog, and none exists yet. |
| REQ-007 | AC-1 upgrade keeps every row | Real core on a v1 brain | verified | The v1 brain held 3 interactions, 3 memories, 6 chunks and 6 vectors. After start, health reported schema version 2 and `schema_version` held 1 and 2. All tables kept their rows, and the v1 columns matched the backup exactly. All 3 interactions read `pending`. |
| REQ-007 | AC-1 backup | Real core on a v1 brain | verified | `brain.db.v1.bak` exists at mode 600 and holds schema version 1 only. |
| REQ-007 | AC-2 idempotent start | Real core, second start | verified | A second start changed no table, and the backup hash stayed the same. |
| REQ-007 | AC-2 new brain | Real core on an empty folder | verified | The new brain held versions 1 and 2 and no backup file. A second start changed nothing. |
| REQ-007 | Backup never overwritten | Real core, v1 brain with a marker backup | verified | The upgrade completed and the marker backup kept its bytes. |
| NFR | Whole suite offline | Test run | verified | 451 passed and 1 deselected (`azure`), with no key set. |

## Failed criteria

None. Every criterion that the run could exercise matched its requirement.

## Gaps for the human

- The first real Haiku extraction and the first real `da-brain ask` need a Max API key. The run guide steps 12 to 14 list the check.
- The ship phase must bump the product version to 0.2.0 and write the changelog entry for the version-files fix. REQ-006 AC-1 then needs a re-run of `version-files.mjs check`.
- The run reproduced credit pause, auth pause timing and key handling with stubs. A live credit error has the same code path but a different payload source.

## Coverage map

| Requirement | Real-run method | Outcome summary |
|-------------|-----------------|-----------------|
| REQ-001 | Stub model in the real core | 4 verified, 1 unverified (docs only), 1 not-verifiable |
| REQ-002 | Stub model, fake `security`, real no-key core | 4 verified, 1 unverified (docs only) |
| REQ-003 | Stub model, keyword-only search | 3 verified, 1 unverified (docs only) |
| REQ-004 | Real CLI, stub Opus | 6 verified (1 for usage only), 1 not-verifiable |
| REQ-005 | Real `ruff`, file inspection | 3 verified |
| REQ-006 | Real script, file inspection | 2 verified, 1 not-verifiable |
| REQ-007 | Real core on a v1 brain | 5 verified |
