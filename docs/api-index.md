# API Index

> Living document. Index of all public API endpoints across all components.
> Update it after every pipeline run. Do not archive it.

Last updated: 0000037-da-brain-memory-capture

## Core API endpoints

The core service serves these routes over HTTP on the Unix socket `core.sock`. Local auth uses file permissions.

| Method | Path | Component | Description | Auth |
|--------|------|-----------|-------------|------|
| GET | /v1/health | da-brain | Core status, schema version, count of pending writes, and `extraction` counts by status (`pending`, `done`, `paused`, `failed`) | none (socket mode `0600`) |
| POST | /v1/memories | da-brain | Queue a memory. Returns `202` with a queue id. | none (socket mode `0600`) |
| POST | /v1/interactions | da-brain | Queue a request and answer pair. Returns `202` with a queue id. The new interaction starts with extraction status `pending`. | none (socket mode `0600`) |
| GET | /v1/queue/{request_id} | da-brain | State of a queued write: `queued`, `stored`, or `failed` | none (socket mode `0600`) |
| GET | /v1/search | da-brain | Hybrid search with citations. Optional `expand` (default false) and `hops` (1 to 3, default 2) add memories linked through shared entities. Each result carries `hops` (0 for a direct hit), `via` (the shared entity names), and `origin` (`saved`, `extracted`, or `logged`). | none (socket mode `0600`) |
| GET | /v1/recent-context | da-brain | The 10 newest memories and up to 20 project memories | none (socket mode `0600`) |

## MCP tools and resource

The MCP adapter `da-brain-mcp` exposes these to Claude over stdio.

| Name | Kind | Component | Description | Backed by |
|------|------|-----------|-------------|-----------|
| `save_memory` | tool | da-brain | Queue a memory with content, category, and tags | `POST /v1/memories` |
| `log_interaction` | tool | da-brain | Queue a request and answer pair | `POST /v1/interactions` |
| `search_brain` | tool | da-brain | Hybrid search over memories and interactions. Takes optional `expand` and `hops`. | `GET /v1/search` |
| `brain://recent-context` | resource | da-brain | Recent memories and active projects as Markdown | `GET /v1/recent-context` |

## Command line

The `da-brain` command talks to the core API and, for `ask`, to the Claude API.

| Command | Component | Description | Backed by |
|---------|-----------|-------------|-----------|
| `da-brain ask QUESTION` | da-brain | Searches with `limit` 5 and `expand` true, answers on `claude-opus-5-5`, prints the answer and cited ids, and logs the pair tagged `cli` | `GET /v1/search`, `POST /v1/interactions` |
| `da-brain status` | da-brain | Shows extraction counts and whether a key exists | `GET /v1/health` |

## Versioning Strategy

URI versioning. Every core API path starts with `/v1/`. Release 0.2.0 adds fields and parameters only, so `/v1/` stays.

## Full Specifications

| Component | OpenAPI Spec |
|-----------|-------------|
| da-brain 0.2.0 | `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/openapi-spec.yaml` until ship archives it |
| da-brain 0.1.0 | `plan/_archive/0000007-da-brain-core-2026-11-29/openapi-spec.yaml` |

See the [interface contract](da-brain/interface-contract.md) for parameters and results.
