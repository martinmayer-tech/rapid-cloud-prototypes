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
- No element calls a paid model. Claude in the session decides what to save.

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
  System_Ext(hf, "Hugging Face", "Hosts the embedding model files")

  Rel(human, desktop, "Chats with")
  Rel(human, code, "Works with")
  Rel(human, obsidian, "Reads memories in")
  Rel(desktop, brain, "Searches, logs, saves", "MCP over stdio")
  Rel(code, brain, "Searches, logs, saves", "MCP over stdio and hooks")
  Rel(web, brain, "Searches, logs, saves", "MCP over HTTPS, release 3")
  Rel(obsidian, brain, "Opens vault files")
  Rel(brain, hf, "Downloads the model once", "HTTPS")
```

## Level 2: Containers

```mermaid
C4Container
  title da-brain: containers on the Mac

  System_Ext(desktop, "Claude Desktop")
  System_Ext(code, "Claude Code CLI")

  System_Boundary(b, "da-brain") {
    Container(mcp, "MCP adapter", "Python, mcp SDK (FastMCP)", "One process for each Claude client. Exposes 3 tools and 1 resource. Starts the core if none runs.")
    Container(hook, "Hook client", "Python script", "Called by Claude Code UserPromptSubmit and Stop hooks. Logs each turn and always exits 0.")
    Container(core, "Core service", "Python, Starlette, uvicorn", "The only owner of the data. CRUD API, write queue, single writer.")
    ContainerDb(db, "brain.db", "SQLite, WAL, FTS5, sqlite-vec", "Interactions, memories, keyword and vector indexes")
    ContainerDb(journal, "Write journal", "Files in ~/.da-brain/", "Queued writes not yet stored")
    ContainerDb(vault, "Vault", "Markdown with YAML frontmatter", "One file for each memory and major output")
    ContainerDb(models, "Model cache", "ONNX files in ~/.da-brain/models/", "Embedding model")
  }

  Rel(desktop, mcp, "Starts and calls", "stdio")
  Rel(code, mcp, "Starts and calls", "stdio")
  Rel(code, hook, "Runs on each turn")
  Rel(mcp, core, "CRUD calls", "HTTP over a Unix socket")
  Rel(hook, core, "Log calls", "HTTP over a Unix socket")
  Rel(core, journal, "Appends, then replays")
  Rel(core, db, "Reads and writes")
  Rel(core, vault, "Writes")
  Rel(core, models, "Loads")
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
    Component(embed, "Embedder", "fastembed, ONNX Runtime", "Text to 384-number vectors. Chunks long text. Stores the model name.")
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
| 2 | Memory capture, entity graph | Claude in the session calls `save_memory`, steered by instructions. New graph tables behind the storage interface. No paid model by default. |
| 3 | Remote brain | The core service runs in a container in Azure or AWS. An MCP adapter over HTTPS with auth sits in front of it. |
| Backlog 0000012 | Backup and restore | A snapshot job reads `brain.db` and the vault |
