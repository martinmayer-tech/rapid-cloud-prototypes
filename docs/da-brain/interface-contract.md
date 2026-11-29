# da-brain interface contract

**Component:** da-brain
**Feature:** 0000007-da-brain-core

This file lists every way a client talks to da-brain. The core API schema lives in `plan/_archive/0000007-da-brain-core-2026-11-29/openapi-spec.yaml`.

## MCP tools

The MCP adapter `da-brain-mcp` exposes three tools. A tool that fails raises an MCP tool error. The text names the field that failed, such as `category: category is not valid.` The error never holds the submitted text. If the core does not answer, the error reads "The da-brain is unavailable. The core service did not answer."

### save_memory

Queues a durable fact, preference, project, or decision.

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
      "category": "decision"
    }
  ],
  "vector": true
}
```

- `type` is `memory` or `interaction`. For an interaction, `category` is `null`.
- `type`, `id`, and `timestamp` are the citation.
- `vector` is `false` when the query embedding failed. Only keyword results ran.

## MCP resource

### brain://recent-context

A Markdown document with the MIME type `text/markdown`. It holds two sections.

- Recent memories: the 10 newest.
- Active projects: up to 20 memories with category `project`.

Each line reads `- {date} [{category}] {content}`. An empty brain returns "The brain holds no memories yet."

## Core API

The core serves HTTP on the Unix socket `core.sock` in the data folder. Clients send the host name `localhost`, and the core ignores it. No TCP port opens.

| Method | Path | Success | Purpose |
|--------|------|---------|---------|
| GET | `/v1/health` | 200 | Status, schema version, and count of pending writes |
| POST | `/v1/memories` | 202 | Queue a memory |
| POST | `/v1/interactions` | 202 | Queue a request and answer pair |
| GET | `/v1/queue/{request_id}` | 200 | State of a queued write: `queued`, `stored`, or `failed` |
| GET | `/v1/search` | 200 | Hybrid search with query parameters `q` and `limit` |
| GET | `/v1/recent-context` | 200 | The 10 newest memories and up to 20 project memories |

Errors:

- `422` with `{"error", "field"}` when input fails validation. The core journals nothing.
- `404` for an unknown queue id.
- `500` when the core cannot write the journal file.

Read `plan/_archive/0000007-da-brain-core-2026-11-29/openapi-spec.yaml` for the full schemas. The client module `da_brain/client.py` wraps each route in `CoreClient`.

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

## Console scripts

| Script | Entry point | Use |
|--------|-------------|-----|
| `da-brain-core` | `da_brain.core:main` | Runs the core in the foreground |
| `da-brain-mcp` | `da_brain.mcp_server:main` | Runs the MCP adapter over stdio. `--http` serves streamable HTTP on `127.0.0.1`, and `--port` sets the port (default 8765). |
| `da-brain-hook` | `da_brain.hook:main` | Handles one Claude Code hook event |

Run any of them with `uv run --directory src/da-brain {script}`.

## Exit codes

| Code | Process | Meaning |
|------|---------|---------|
| 1 | `da-brain-mcp` | No core answered at start |
| 2 | `da-brain-core` | `DA_BRAIN_EMBEDDER` holds an unknown value |
| 3 | `da-brain-core` | Another core holds `core.lock` |
| 0 | `da-brain-hook` | Always |

## Environment variables

| Variable | Default | Meaning |
|----------|---------|---------|
| `DA_BRAIN_HOME` | `~/.da-brain` | The data folder |
| `DA_BRAIN_EMBEDDER` | `azure` | `azure` or `fake`. The `fake` value is for tests and embeds offline. |
| `DA_BRAIN_AZURE_ENDPOINT` | none | The Azure OpenAI resource endpoint |
| `DA_BRAIN_AZURE_DEPLOYMENT` | none | The deployment name of `text-embedding-3-small` |
| `DA_BRAIN_WRITER_DELAY_MS` | `0` | Test only. The writer sleeps this long before each entry. |

If the endpoint or deployment is missing, the core still starts. Writes store without vectors, and search uses keywords only.

## Data folder files

| Path | Owner | Content |
|------|-------|---------|
| `brain.db` | core | The SQLite database. See [data contract](data-contract.md). |
| `journal/` | core | Accepted writes the writer has not stored. `journal/failed/` holds writes it could not store. |
| `vault/memories/{category}/{date}-{id}.md` | core | One Markdown file for each memory |
| `pending/{session_id}.json` | hook client | The last prompt of a session |
| `core.sock`, `core.lock` | core | The socket (mode `0600`) and the lock file |
| `core.log` | core | Rotating log. No request or output text. |
