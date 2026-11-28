---
title: "da-brain C4 architecture"
summary: "Context, container, and component views of da-brain, with release 1 in scope and later releases marked."
status: "draft"
---
# da-brain C4 architecture

> Status: draft for the P0 design of feature 0000007-da-brain-core. The design gate confirms it.

da-brain is a second brain for Claude. It stores requests, answers, and memories on the human's machine, and Claude searches them through MCP.

**Legend:**

- Release 1 (feature 0000007) builds every element without a release tag.
- Elements tagged "release 2" or "release 3" are later releases, shown for context only.
- Release 1 calls one paid service: Azure OpenAI embeddings. Release 2 decides how memories get captured. See "Memory capture options" below.

## Level 1: System context

```mermaid
C4Context
  title da-brain: system context

  Person(human, "Human", "Uses Claude and reads the vault in Obsidian")

  System(brain, "da-brain", "Stores and searches requests, answers, and memories")

  System_Ext(desktop, "Claude Desktop", "Chat app on the Mac")
  System_Ext(code, "Claude Code CLI", "Coding agent on the Mac")
  System_Ext(web, "claude.ai web and mobile", "Release 3, through a remote connector")
  System_Ext(obsidian, "Obsidian", "Markdown reader and editor")
  System_Ext(aoai, "Azure OpenAI", "text-embedding-3-small")

  Rel(human, desktop, "Chats with")
  Rel(human, code, "Works with")
  Rel(human, obsidian, "Reads memories in")
  Rel(desktop, brain, "Searches, logs, saves", "MCP over stdio")
  Rel(code, brain, "Searches, logs, saves", "MCP over stdio and hooks")
  Rel(web, brain, "Searches, logs, saves", "MCP over HTTPS, release 3")
  Rel(obsidian, brain, "Opens vault files")
  Rel(brain, aoai, "Embeds text", "HTTPS")
```

## Level 2: Containers

```mermaid
C4Container
  title da-brain: containers on the Mac

  System_Ext(desktop, "Claude Desktop")
  System_Ext(code, "Claude Code CLI")
  System_Ext(aoai, "Azure OpenAI", "text-embedding-3-small")

  System_Boundary(b, "da-brain") {
    Container(mcp, "MCP adapter", "Python, mcp SDK (FastMCP)", "One process for each Claude client. Exposes 3 tools and 1 resource. Starts the core if none runs.")
    Container(hook, "Hook client", "Python script", "Called by Claude Code UserPromptSubmit and Stop hooks. Logs each turn and always exits 0.")
    Container(core, "Core service", "Python, Starlette, uvicorn", "The only owner of the data. CRUD API, write queue, single writer.")
    ContainerDb(db, "brain.db", "SQLite, WAL, FTS5, sqlite-vec", "Interactions, memories, keyword and vector indexes")
    ContainerDb(journal, "Write journal", "Files in ~/.da-brain/", "Queued writes not yet stored")
    ContainerDb(vault, "Vault", "Markdown with YAML frontmatter", "One file for each memory and major output")
  }

  Rel(desktop, mcp, "Starts and calls", "stdio")
  Rel(code, mcp, "Starts and calls", "stdio")
  Rel(code, hook, "Runs on each turn")
  Rel(mcp, core, "CRUD calls", "HTTP over a Unix socket")
  Rel(hook, core, "Log calls", "HTTP over a Unix socket")
  Rel(core, journal, "Appends, then replays")
  Rel(core, db, "Reads and writes")
  Rel(core, vault, "Writes")
  Rel(core, aoai, "Embeds text", "HTTPS")
```

## Level 3: Components of the core service

```mermaid
C4Component
  title da-brain: core service components

  Container_Ext(mcp, "MCP adapter")
  Container_Ext(hook, "Hook client")

  Container_Boundary(core, "Core service") {
    Component(api, "CRUD API", "Starlette routes", "Validates input. Reads go to search. Writes go to the queue and return 202 with a queue id.")
    Component(queue, "Write queue", "Journal and in-memory queue", "Journals each write before it acknowledges, and replays at start")
    Component(writer, "Single writer", "Thread", "Embeds, stores in one transaction, writes the vault, then clears the journal entry")
    Component(embed, "Embedder", "Embedder interface, openai SDK", "Calls Azure OpenAI. Chunks long text. Stores the model name. A fake backend serves the tests.")
    Component(search, "Hybrid search", "FTS5, sqlite-vec, rank fusion", "Merges keyword and vector ranks and adds citations")
    Component(store, "Storage interface", "sqlite3", "Schema, migrations, all SQL")
    Component(vaultw, "Vault writer", "python-frontmatter", "Writes and repairs vault files from the database")
    Component(life, "Lifecycle", "Lock file, socket", "Single instance, startup repair, socket at mode 0600")
  }

  ContainerDb_Ext(db, "brain.db")
  ContainerDb_Ext(vault, "Vault")

  Rel(mcp, api, "Calls")
  Rel(hook, api, "Calls")
  Rel(api, queue, "Enqueues writes")
  Rel(api, search, "Runs queries")
  Rel(queue, writer, "Feeds")
  Rel(writer, embed, "Embeds text")
  Rel(writer, store, "Stores rows")
  Rel(writer, vaultw, "Writes files")
  Rel(search, embed, "Embeds the query")
  Rel(search, store, "Queries")
  Rel(store, db, "SQL")
  Rel(vaultw, vault, "Files")
  Rel(life, writer, "Starts and repairs")
```

## Write flow

```mermaid
sequenceDiagram
  participant C as Claude client
  participant M as MCP adapter
  participant A as CRUD API
  participant J as Journal
  participant W as Single writer
  participant D as brain.db
  C->>M: log_interaction(request, output, tags)
  M->>A: POST /interactions
  A->>J: append entry with request id
  A-->>M: 202 with queue id
  M-->>C: queued, queue id
  W->>J: take next entry
  W->>W: embed text in chunks
  W->>D: insert in one transaction
  W->>J: clear entry
```

## Later releases

| Release | Adds | Change to this view |
|---------|------|---------------------|
| 2 | Memory capture, entity graph | Option A or option B below, or both. New graph tables behind the storage interface. |
| 3 | Remote brain | The core service runs in a container in Azure or AWS. An MCP adapter over HTTPS with auth sits in front of it. |
| Backlog 0000012 | Backup and restore | A snapshot job reads `brain.db` and the vault |

## Memory capture options (release 2, undecided)

A memory is a short fact, preference, project, or decision taken from a conversation, such as "use SQLite, not a graph database". Release 1 stores whole interactions. Release 2 adds a way to turn them into memories. Two options exist, and they can run together.

### Option A: without the Haiku extractor

Claude, already in the conversation, decides what to remember and calls `save_memory`. Instructions in `CLAUDE.md` and in chat project instructions steer it.

```mermaid
C4Container
  title Option A: Claude in the session saves memories

  Person(human, "Human")
  System_Ext(claude, "Claude in the session", "Desktop, Code, or claude.ai. Reads the da-brain instructions.")

  System_Boundary(b, "da-brain") {
    Container(mcp, "MCP adapter", "Python, mcp SDK")
    Container(core, "Core service", "Python", "CRUD API, queue, single writer")
    ContainerDb(db, "brain.db", "SQLite", "Interactions and memories")
  }

  Rel(human, claude, "Talks to")
  Rel(claude, mcp, "1. log_interaction, 2. save_memory when it spots a fact", "MCP")
  Rel(mcp, core, "CRUD calls", "Unix socket")
  Rel(core, db, "Stores")
```

### Option B: with the Haiku extractor

da-brain sends each logged interaction to Claude Haiku 5.5 in the background. Haiku returns candidate memories, and da-brain stores the ones that are new.

```mermaid
C4Container
  title Option B: background Haiku extractor

  Person(human, "Human")
  System_Ext(claude, "Claude in the session", "Desktop, Code, or claude.ai")
  System_Ext(api, "Claude API", "claude-haiku-5-5, paid per token, needs ANTHROPIC_API_KEY")

  System_Boundary(b, "da-brain") {
    Container(mcp, "MCP adapter", "Python, mcp SDK")
    Container(core, "Core service", "Python", "CRUD API, queue, single writer")
    Container(ext, "Extractor", "Python, anthropic SDK, thread", "Sends each interaction to Haiku. Drops memories too close to stored ones.")
    ContainerDb(db, "brain.db", "SQLite", "Interactions and memories")
  }

  Rel(human, claude, "Talks to")
  Rel(claude, mcp, "log_interaction", "MCP")
  Rel(mcp, core, "CRUD calls", "Unix socket")
  Rel(core, db, "Stores the interaction")
  Rel(core, ext, "Hands over each new interaction")
  Rel(ext, api, "Extract memories", "HTTPS")
  Rel(ext, core, "Saves new memories")
  UpdateRelStyle(core, ext, $offsetY="-25")
  UpdateRelStyle(ext, core, $offsetY="25")
```

### Comparison

| Concern | Option A: without Haiku | Option B: with Haiku |
|---------|-------------------------|----------------------|
| Extra cost | None | About $0.30 per 1,000 interactions |
| API key | None | `ANTHROPIC_API_KEY` on the machine |
| Data leaving the machine | No more than the Claude conversation already sends | Every logged interaction goes to the Claude API a second time |
| Coverage | Only what Claude chooses to save. It may forget. | Every logged interaction, every time |
| Consistency | Varies with the session, model, and instructions | One prompt and one model, so results stay uniform |
| Works offline | Yes, apart from Claude itself | No. Extraction waits until the API is reachable. |
| Moving parts | None beyond release 1 | Extractor thread, retries, deduplication, key handling |

**Both together:** Claude saves what it notices. Haiku runs only on interactions where Claude saved nothing, which cuts the cost.
