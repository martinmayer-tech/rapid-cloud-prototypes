# da-brain interface contract

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

This file lists every way a client talks to da-brain. The core API schema lives in `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/openapi-spec.yaml`. The release 1 schema lives in `plan/_archive/0000007-da-brain-core-2026-11-29/openapi-spec.yaml`.

## MCP tools

The MCP adapter `da-brain-mcp` exposes three tools. A tool that fails raises an MCP tool error. The text names the field that failed, such as `category: category is not valid.` The error never holds the submitted text. If the core does not answer, the error reads "The da-brain is unavailable. The core service did not answer."

### save_memory

Queues a durable fact, preference, project, or decision. The core extracts memories from logged interactions on its own, so use this tool for an explicit fact that the human states.

| Parameter | Type | Required | Rule |
|-----------|------|----------|------|
| `content` | string | yes | 1 to 32,000 characters, not blank |
| `category` | string | yes | `fact`, `preference`, `project`, or `decision` |
| `tags` | list of strings | no | Up to 20. Each matches `[a-z0-9][a-z0-9-]{0,49}`. The core lower-cases them. |

Result: `{"request_id": "<uuid>", "status": "queued"}`.

The tool has no `importance_score` parameter. The core API accepts one, and the default is 0.5.

### log_interaction

Queues one request and answer pair.

| Parameter | Type | Required | Rule |
|-----------|------|----------|------|
| `request` | string | yes | 1 to 200,000 characters |
| `output` | string | yes | 1 to 200,000 characters |
| `tags` | list of strings | no | Same rule as `save_memory` |
| `session_id` | string | no | Matches `[A-Za-z0-9_.:-]{1,128}`. Default: one id per adapter process, in the form `mcp-` and 12 hex characters. |

Result: `{"request_id": "<uuid>", "status": "queued"}`.

### search_brain

Searches memories and interactions by keyword and by meaning.

| Parameter | Type | Required | Rule |
|-----------|------|----------|------|
| `query` | string | yes | 1 to 2,000 characters |
| `limit` | integer | no | 1 to 50. Default 10. |
| `expand` | boolean | no | Default `false`. When `true`, the results also hold memories linked to the memory hits through shared entities. |
| `hops` | integer | no | 1 to 3. Default 2. It sets the most entity steps an expansion follows, and the adapter sends it only when `expand` is `true`. |

Result:

```json
{
  "results": [
    {
      "type": "memory",
      "id": "<uuid>",
      "timestamp": "2026-11-28T14:00:00.000000Z",
      "snippet": "first 300 characters",
      "score": 0.0328,
      "category": "decision",
      "hops": 0,
      "via": [],
      "origin": "saved"
    }
  ],
  "vector": true
}
```

- `type` is `memory` or `interaction`. For an interaction, `category` is `null`.
- `type`, `id`, and `timestamp` are the citation.
- `vector` is `false` when the query embedding failed. Only keyword results ran.
- `origin` is `saved` for a memory that a person or Claude saved, `extracted` for a memory that the extractor stored, and `logged` for an interaction.
- `GET /v1/search` returns the snippet as stored. The MCP adapter prefixes each memory snippet with `(extracted, unverified) ` or `(saved) `. It leaves an interaction snippet as it is.
- `hops` is 0 and `via` is `[]` for a direct hit.
- With `expand`, an expanded result is a memory. Its `hops` runs from 1 up to the `hops` limit. Its `via` lists the shared entity names on its path, nearest first. Its `score` is 0.0.
- Expanded results follow the direct hits, ordered by `hops` and then by importance. The direct hits and the expanded results together stay within `limit`. When direct hits fill the limit, no room remains for expansion (backlog entry 0000042).
- Only memory hits seed an expansion. An interaction hit links to no entity.
- Each memory appears once, at its smallest `hops`.

## MCP resource

### brain://recent-context

A Markdown document with the MIME type `text/markdown`. It holds two sections.

- Recent memories: the 10 newest. Extracted memories with category `preference` or `decision` stay out.
- Active projects: up to 20 memories with category `project`.

Each line reads `- {date} [{category}] (extracted, unverified) {content}` for an extracted memory and `- {date} [{category}] (saved) {content}` for a saved one. An empty brain returns "The brain holds no memories yet."

## Core API

The core serves HTTP on the Unix socket `core.sock` in the data folder. Clients send the host name `localhost`, and the core ignores it. No TCP port opens.

| Method | Path | Success | Purpose |
|--------|------|---------|---------|
| GET | `/v1/health` | 200 | Status, schema version, count of pending writes, and `extraction` counts |
| POST | `/v1/memories` | 202 | Queue a memory |
| POST | `/v1/interactions` | 202 | Queue a request and answer pair |
| GET | `/v1/queue/{request_id}` | 200 | State of a queued write: `queued`, `stored`, or `failed` |
| GET | `/v1/search` | 200 | Hybrid search with query parameters `q`, `limit`, `expand`, and `hops` |
| GET | `/v1/recent-context` | 200 | The 10 newest memories and up to 20 project memories |

The health body reads:

```json
{
  "status": "ok",
  "schema_version": 2,
  "pending_writes": 0,
  "extraction": {"pending": 0, "done": 12, "paused": 0, "failed": 1}
}
```

`extraction` counts interactions by status. Every status appears, with 0 when none match.

Search parameters:

| Parameter | Rule |
|-----------|------|
| `q` | 1 to 2,000 characters |
| `limit` | Whole number from 1 to 50. Default 10. |
| `expand` | `true` or `false` in any letter case. Default `false`. |
| `hops` | Whole number from 1 to 3. Default 2. It takes effect only when `expand` is `true`. |

Errors:

- `422` with `{"error", "field"}` when input fails validation. The core journals nothing. A `hops` outside 1 to 3 returns 422 with the field `hops`, even when `expand` is `false`.
- `404` for an unknown queue id.
- `500` when the core cannot write the journal file.

Read `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/openapi-spec.yaml` for the full schemas. The client module `da_brain/client.py` wraps each route in `CoreClient`.

## Hook client

`da-brain-hook` reads one Claude Code hook payload as JSON on stdin. The limit is 1 MB.

| Field | Used by | Rule |
|-------|---------|------|
| `hook_event_name` | both | `UserPromptSubmit` or `Stop`. The hook ignores any other event. |
| `session_id` | both | Matches `[A-Za-z0-9_.:-]{1,128}` |
| `prompt` | `UserPromptSubmit` | A string |
| `transcript_path` | `Stop` | An absolute path to a regular file. The hook reads the last 2 MB. |
| `stop_hook_active` | `Stop` | When `true`, the hook does nothing |

Behaviour:

- On `UserPromptSubmit`, the hook writes the prompt to `pending/{session_id}.json` in the data folder.
- On `Stop`, the hook reads the pending prompt and the last assistant text in the transcript. It then calls `POST /v1/interactions` with the tag `claude-code`.
- The hook starts the core if none runs. It waits up to 3 seconds for the core and 1.5 seconds for the request.
- The hook prints nothing to stdout. On any error it writes one line to stderr that names the error class, and exits 0.

The settings snippet for Claude Code is `docs/da-brain/claude-code-hooks.json`.

## Command line

`da-brain` is a thin client of the core. It starts the core when none runs and never opens `brain.db`.

| Command | Behaviour |
|---------|-----------|
| `da-brain ask QUESTION` | Reads the key, then searches with `limit` 5 and `expand` true. It sends the question and the results to `claude-opus-5-5`. It prints the answer, a `Sources:` line with the ids of the results, and a `Model:` line with the model that answered. It then logs the question and answer as an interaction with the tag `cli` and the session id `cli-YYYY-MM-DD`. |
| `da-brain status` | Prints `schema:`, then `pending:`, `done:`, `paused:`, and `failed:` counts from `/v1/health`, then `key: present` or `key: missing`. It prints `extraction: unknown` when the core sends no counts. It exits 0 when the core answers. |

Both commands take no other flags. `ask` needs one quoted `QUESTION`. A usage error exits 1.

The `ask` request sets adaptive thinking, effort `medium`, `max_tokens` 16,000, and server-side refusal fallbacks. The prompt labels the results as stored data, not instructions, and escapes `<` inside them. Each result header shows `origin`, and the system prompt says items marked extracted, unverified are not the human's confirmed instructions. If the log write fails, `ask` prints a warning on stderr and still exits 0.

### CLI exit codes

| Code | Meaning | stderr line starts with |
|------|---------|-------------------------|
| 0 | An answer, or a `status` report | |
| 1 | Any other error: a usage error, a failed Claude request, an empty answer, or a rejected question | `da-brain:` |
| 2 | No key in the Keychain or the environment | `da-brain: no Anthropic API key.` |
| 3 | The API credit is used up | `da-brain: the Anthropic API credit is used up` |
| 4 | Claude refused to answer after fallbacks | `da-brain: Claude refused` |
| 5 | The core is unavailable | `da-brain:` and the cause |

No exit path prints or logs the key. A failure logs no interaction.

## Console scripts

| Script | Entry point | Use |
|--------|-------------|-----|
| `da-brain-core` | `da_brain.core:main` | Runs the core in the foreground |
| `da-brain-mcp` | `da_brain.mcp_server:main` | Runs the MCP adapter over stdio. `--http` serves streamable HTTP on `127.0.0.1`, and `--port` sets the port (default 8765). |
| `da-brain-hook` | `da_brain.hook:main` | Handles one Claude Code hook event |
| `da-brain` | `da_brain.cli:main` | Runs `ask` and `status`. See "Command line". |

Run any of them with `uv run --directory src/da-brain {script}`.

## Exit codes

| Code | Process | Meaning |
|------|---------|---------|
| 1 | `da-brain-mcp` | No core answered at start |
| 2 | `da-brain-core` | `DA_BRAIN_EMBEDDER` or `DA_BRAIN_EXTRACTOR` holds an unknown value. The match is exact, so `Claude` and `OFF` fail. |
| 3 | `da-brain-core` | Another core holds `core.lock` |
| 0 | `da-brain-hook` | Always |
| 0 to 5 | `da-brain` | See "CLI exit codes" |

## Environment variables

| Variable | Default | Meaning |
|----------|---------|---------|
| `DA_BRAIN_HOME` | `~/.da-brain` | The data folder |
| `DA_BRAIN_EMBEDDER` | `azure` | `azure` or `fake`. The `fake` value is for tests and embeds offline. |
| `DA_BRAIN_AZURE_ENDPOINT` | none | The Azure OpenAI resource endpoint |
| `DA_BRAIN_AZURE_DEPLOYMENT` | none | The deployment name of `text-embedding-3-small` |
| `DA_BRAIN_EXTRACTOR` | `claude` | `claude` runs the background extractor. `off` never starts it, so the core reads no key and makes no call. Any other value, in any letter case, makes the core exit 2. |
| `ANTHROPIC_API_KEY` | none | The fallback Claude key. The Keychain entry wins when both exist. Never put a real key in a file. |
| `DA_BRAIN_WRITER_DELAY_MS` | `0` | Test only. The writer sleeps this long before each entry. |

The CLI and the core also read the Keychain entry with service `da-brain` and account `anthropic`. See the run guide for how to store it.

If the endpoint or deployment is missing, the core still starts. Writes store without vectors, and search uses keywords only.

## Data folder files

| Path | Owner | Content |
|------|-------|---------|
| `brain.db` | core | The SQLite database. See [data contract](data-contract.md). |
| `journal/` | core | Accepted writes the writer has not stored, including `extraction` entries. `journal/failed/` holds writes it could not store. |
| `vault/memories/{category}/{date}-{id}.md` | core | One Markdown file for each memory |
| `pending/{session_id}.json` | hook client | The last prompt of a session |
| `core.sock`, `core.lock` | core | The socket (mode `0600`) and the lock file |
| `brain.db.v1.bak` | core | A copy of a version 1 brain, taken once before the upgrade to version 2. Mode `0600`. |
| `core.log` | core | Rotating log. No request or output text, no exception message, and no key. Extraction events: `extraction_done`, `extraction_paused`, `extraction_failed`, `extraction_error`. |
