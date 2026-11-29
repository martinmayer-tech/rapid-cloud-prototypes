# da-brain quirks

**Component:** da-brain
**Feature:** 0000007-da-brain-core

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
