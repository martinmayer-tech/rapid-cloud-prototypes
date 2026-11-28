# da-brain dependencies

**Component:** da-brain
**Feature:** 0000007-da-brain-core

Versions come from `src/da-brain/pyproject.toml` and `src/da-brain/uv.lock`. The code needs Python 3.12 or later. `uv` manages the environment.

## Direct libraries

| Library | Constraint | Locked | Use |
|---------|------------|--------|-----|
| `mcp` | `~=2.3.0` | 2.3.0 | The MCP adapter. `MCPServer`, stdio, and streamable HTTP. It brings Starlette and uvicorn. |
| `openai` | `~=3.60.0` | 3.60.0 | The `AzureOpenAI` client for embeddings |
| `azure-identity` | `~=1.27.0` | 1.27.0 | `DefaultAzureCredential` signs in with the human's `az login` |
| `sqlite-vec` | `~=0.1.9` | 0.1.9 | The `vec0` vector index inside SQLite |
| `python-frontmatter` | `~=1.3.0` | 1.3.0 | Reads and writes vault files |

## Libraries used through a dependency

The code imports these, and `mcp` installs them. Release 3 may make them direct dependencies.

| Library | Locked | Use |
|---------|--------|-----|
| `starlette` | 1.10.0 | The core API routes |
| `uvicorn` | 0.55.0 | Serves the core API on the Unix socket |
| `pydantic` | 2.14.4 | Validates the request models |
| `httpx2` | 2.16.2 | The core client in `da_brain/client.py`, over a Unix socket transport |

## Development

| Library | Constraint | Locked | Use |
|---------|------------|--------|-----|
| `pytest` | `~=9.2.0` | 9.2.0 | The test suite |

The build backend is `uv_build` (`>=0.11.32,<0.12.0`).

## Standard library

SQLite comes from Python's `sqlite3` module with FTS5. The core uses `fcntl` for its lock file.

## External service

| Service | Use | Auth | Failure behaviour |
|---------|-----|------|-------------------|
| Azure OpenAI, model `text-embedding-3-small` | Embeds each chunk and each search query. Vectors have 1,536 numbers. | Entra ID. No API key exists. The human needs the role "Cognitive Services OpenAI User" on the resource. | Rows store without vectors. Search falls back to keywords. The writer fills the vectors later. |

The embedder calls the API version `2024-10-21`. The cost model is in `plan/current/cost-model.md`.

## Tools

| Tool | Use |
|------|-----|
| `uv` | Installs the libraries and runs the console scripts |
| Azure CLI | `az login` gives `DefaultAzureCredential` a token |
| GitHub Actions | `.github/workflows/da-brain.yml` runs the offline tests |

## Platform

macOS or Linux. The core uses a Unix socket and `fcntl`, so Windows does not work.
