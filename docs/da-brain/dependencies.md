# da-brain dependencies

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

Versions come from `src/da-brain/pyproject.toml` and `src/da-brain/uv.lock`. The code needs Python 3.12 or later. `uv` manages the environment.

## Direct libraries

| Library | Constraint | Locked | Use |
|---------|------------|--------|-----|
| `mcp` | `~=2.3.0` | 2.3.0 | The MCP adapter. `MCPServer`, stdio, and streamable HTTP. It brings Starlette and uvicorn. |
| `openai` | `~=3.60.0` | 3.60.0 | The `AzureOpenAI` client for embeddings |
| `azure-identity` | `~=1.27.0` | 1.27.0 | `DefaultAzureCredential` signs in with the human's `az login` |
| `sqlite-vec` | `~=0.1.9` | 0.1.9 | The `vec0` vector index inside SQLite |
| `python-frontmatter` | `~=1.3.0` | 1.3.0 | Reads and writes vault files |
| `anthropic` | `~=2.17.0` | 2.17.0 | The Claude API client for the extractor and the CLI. Its typed errors drive credit detection. `anthropic.transform_schema` prepares the extraction schema. |

## Libraries used through a dependency

The code imports these, and `mcp` or `anthropic` installs them.

| Library | Locked | Use |
|---------|--------|-----|
| `starlette` | 1.10.0 | The core API routes |
| `uvicorn` | 0.55.0 | Serves the core API on the Unix socket |
| `pydantic` | 2.14.4 | Validates the request models |
| `httpx2` | 2.16.2 | The core client in `da_brain/client.py`, over a Unix socket transport. `anthropic` also depends on it. |

## Development

| Library | Constraint | Locked | Use |
|---------|------------|--------|-----|
| `pytest` | `~=9.2.0` | 9.2.0 | The test suite |
| `ruff` | `~=0.17.6` | 0.17.6 | The linter. It selects `E`, `F`, `W`, `I`, `B`, and `UP` at line length 120. CI runs `uv run ruff check` before `pytest`. |

The build backend is `uv_build` (`>=0.11.32,<0.12.0`).

## Standard library

SQLite comes from Python's `sqlite3` module with FTS5. The core uses `fcntl` for its lock file. The key provider runs `security` through `subprocess`, with no shell.

## External service

| Service | Use | Auth | Failure behaviour |
|---------|-----|------|-------------------|
| Azure OpenAI, model `text-embedding-3-small` | Embeds each chunk and each search query. Vectors have 1,536 numbers. | Entra ID. No API key exists. The human needs the role "Cognitive Services OpenAI User" on the resource. | Rows store without vectors. Search falls back to keywords. The writer fills the vectors later. |

The embedder calls the API version `2024-10-21`. The release 1 cost model is in `plan/_archive/0000007-da-brain-core-2026-11-29/cost-model.md`.

| Service | Use | Auth | Failure behaviour |
|---------|-----|------|-------------------|
| Claude API, model `claude-haiku-5-5` | The extractor sends each interaction and gets memories, entities, and relations. Effort `low`, at most 4,096 output tokens. | An API key from the Keychain, else `ANTHROPIC_API_KEY`. The client makes at most 3 requests for one interaction. | A missing key, a bad key, or a credit error pauses extraction for one hour. A refusal or bad output marks the interaction `failed`. A network error or a 5xx leaves it `pending`. |
| Claude API, model `claude-opus-5-5` | `da-brain ask` sends the question and the top 5 results, with adaptive thinking and server-side refusal fallbacks (beta `server-side-fallback-2026-07-01`). | The same key | The command exits with a code that names the failure. See the interface contract. |
| macOS Keychain, through `security` | Holds the Claude API key under service `da-brain` and account `anthropic`. | The human's login Keychain | After 5 seconds, a failure, or a missing command, the provider reads `ANTHROPIC_API_KEY`. |

The release 2 cost model is in `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/cost-model.md`. All Claude spend comes from the Claude Max monthly API credit.

## Tools

| Tool | Use |
|------|-----|
| `uv` | Installs the libraries and runs the console scripts |
| Azure CLI | `az login` gives `DefaultAzureCredential` a token |
| `security` | The macOS command that reads and stores the Claude key |
| GitHub Actions | `.github/workflows/da-brain.yml` runs `ruff check` and the offline tests |

## Platform

macOS or Linux. The core uses a Unix socket and `fcntl`, so Windows does not work. The Keychain exists on macOS only. Linux uses `ANTHROPIC_API_KEY`.
