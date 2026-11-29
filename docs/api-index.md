# API Index

> Living document. Index of all public API endpoints across all components.
> Update it after every pipeline run. Do not archive it.

Last updated: 0000007-da-brain-core

## Core API endpoints

The core service serves these routes over HTTP on the Unix socket `core.sock`. Local auth uses file permissions.

| Method | Path | Component | Description | Auth |
|--------|------|-----------|-------------|------|
| GET | /v1/health | da-brain | Core status, schema version, and count of pending writes | none (socket mode `0600`) |
| POST | /v1/memories | da-brain | Queue a memory. Returns `202` with a queue id. | none (socket mode `0600`) |
| POST | /v1/interactions | da-brain | Queue a request and answer pair. Returns `202` with a queue id. | none (socket mode `0600`) |
| GET | /v1/queue/{request_id} | da-brain | State of a queued write: `queued`, `stored`, or `failed` | none (socket mode `0600`) |
| GET | /v1/search | da-brain | Hybrid search with citations | none (socket mode `0600`) |
| GET | /v1/recent-context | da-brain | The 10 newest memories and up to 20 project memories | none (socket mode `0600`) |

## MCP tools and resource

The MCP adapter `da-brain-mcp` exposes these to Claude over stdio.

| Name | Kind | Component | Description | Backed by |
|------|------|-----------|-------------|-----------|
| `save_memory` | tool | da-brain | Queue a memory with content, category, and tags | `POST /v1/memories` |
| `log_interaction` | tool | da-brain | Queue a request and answer pair | `POST /v1/interactions` |
| `search_brain` | tool | da-brain | Hybrid search over memories and interactions | `GET /v1/search` |
| `brain://recent-context` | resource | da-brain | Recent memories and active projects as Markdown | `GET /v1/recent-context` |

## Versioning Strategy

URI versioning. Every core API path starts with `/v1/`.

## Full Specifications

| Component | OpenAPI Spec |
|-----------|-------------|
| da-brain | `plan/_archive/0000007-da-brain-core-2026-11-29/openapi-spec.yaml` |

See the [interface contract](da-brain/interface-contract.md) for parameters and results.
