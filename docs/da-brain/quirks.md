# da-brain quirks

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

Each quirk below holds in the code today.

| # | Quirk | Effect | Where |
|---|-------|--------|-------|
| 1 | `python-frontmatter` strips whitespace at the start and end of a body when it loads a file. | A vault file that you read back can differ from the database at the edges. The database is the source of truth. | `da_brain/vault.py` |
| 2 | `mcp` 2.x renamed `FastMCP` to `MCPServer`. The same release ships its HTTP client as `httpx2`. | The adapter imports `mcp.server.mcpserver.MCPServer`, and the core client imports `httpx2`. The feature brief still says FastMCP. | `da_brain/mcp_server.py`, `da_brain/client.py` |
| 3 | The Azure `api_version` is pinned to `2024-10-21`. | The `openai` SDK needs a version even when Entra ID signs the request. | `da_brain/embedder.py` |
| 4 | The core uses Unix sockets and `fcntl`. | Windows is not supported. | `da_brain/core.py`, `da_brain/client.py` |
| 5 | uvicorn creates the socket with mode `0666`. The core sets it to `0600` after startup. | A short gap exists. The data folder at mode `0700` keeps other users out during the gap. | `da_brain/core.py` |
| 6 | `mcp_server.main` parses `--http` and `--port` with `argparse`. | Two flags do not justify another library. | `da_brain/mcp_server.py` |
| 7 | Storage uses a plain table `chunk_vec_py` if `sqlite-vec` fails to load. | Vectors do not move between backends. A brain created with one backend keeps its vectors in that backend's table. After a switch, chunks that already have vectors do not appear in vector search. Keyword search still finds them. | `da_brain/storage.py` |
| 8 | Startup repair runs in a background thread. | The socket opens before repair finishes. Search can miss vectors for a short time after a start. | `da_brain/writer.py` |
| 9 | `DA_BRAIN_WRITER_DELAY_MS` slows the writer. | Test only. The durability test uses it to fill the journal faster than the writer drains it. Leave it unset. | `da_brain/writer.py` |
| 10 | A Unix socket path must stay short, about 100 characters. | A long `DA_BRAIN_HOME` can stop the core from binding. The default `~/.da-brain/core.sock` is short enough. | `da_brain/config.py` |
| 11 | The adapter starts the core with its output sent to nowhere. | An exit code 3 or a start error is invisible. To read it, run `uv run da-brain-core` by hand from `src/da-brain`. | `da_brain/client.py` |
| 12 | A missing Azure endpoint or deployment does not stop the core. | Writes store without vectors, and `search_brain` returns `"vector": false`. Set both variables and restart the core, and the repair thread fills the vectors. | `da_brain/embedder.py` |
| 13 | `requests` arrives as a dependency of `azure-core` and `msal`. The Python library list avoids it. | The approved `azure-identity` needs it. da-brain code never imports it. | `src/da-brain/uv.lock` |
| 14 | The core client holds the `httpx2` and `httpcore2` loggers at WARNING. | `httpx2` logs request URLs at INFO, and a search URL holds the query text. Claude Desktop keeps MCP server stderr in its logs. | `da_brain/client.py` |
| 15 | `da_brain/cli.py` parses commands with `argparse`. | Typer is not an approved dependency, so `argparse` stays. | `da_brain/cli.py` |
| 16 | `argparse` exits 2 on a usage error, and the CLI uses 2 for a missing key. | `cli.run` catches the exit and returns 1 for a usage error, so 2 always means no key. | `da_brain/cli.py` |
| 17 | `anthropic.transform_schema` moves `maxItems`, `minimum`, and `maximum` into the field descriptions, because the API rejects them. | Claude can return 11 memories or a score of 1.5. The extractor validates the bounds itself with pydantic, caps the list at 10, and marks an invalid reply `failed`. | `da_brain/extractor.py` |
| 18 | `httpx2` arrives as a transitive dependency of `anthropic` as well as of `mcp`. | The lock file holds one copy. da-brain code imports it only in the core client. | `src/da-brain/uv.lock` |
| 19 | The tests set `DA_BRAIN_EXTRACTOR=off` in the `conftest.py` fixture. | No test reads the Keychain or calls the Claude API. Extractor tests build an `Extractor` with a fake key provider and a fake client. | `tests/conftest.py` |
| 20 | The core passes `expand` and `hops` to `hybrid_search` only when `expand` is true. | A plain search keeps the release 1 two-argument call. The route still returns 422 for a `hops` outside 1 to 3, even when `expand` is false. | `da_brain/core.py` |
| 21 | `DA_BRAIN_EXTRACTOR` matches exactly, in lower case. | `Claude`, `OFF`, and any unknown value make the core exit 2 at start with a message that names the variable. | `da_brain/config.py`, `da_brain/core.py` |
| 22 | A 429 counts as a credit error only when its code or message names a spend limit. | An ordinary rate limit 429 leaves the interaction `pending` and tries again on the next pass. | `da_brain/keys.py` |
| 23 | A restart forgets the pause timer. | The first extractor pass moves every `paused` interaction back to `pending`, so a restart tries again at once. | `da_brain/extractor.py` |
| 24 | An entity keeps the first spelling and type it met. A name that only a relation mentions gets the type `other`. | A later memory cannot correct a type. Different things with one normalised name merge. | `da_brain/storage.py` |
| 25 | Expansion breaks a tie between two paths to a memory by the JSON text of the path. | The `via` list is stable between runs, and it is not always the most meaningful path. | `da_brain/storage.py` |
| 26 | The MCP adapter adds the `(extracted, unverified) ` and `(saved) ` snippet prefix. The core adds none. | `GET /v1/search` snippets stay unprefixed, and only `search_brain` output carries the prefix. `origin` is in both. | `da_brain/mcp_server.py`, `da_brain/search.py` |
