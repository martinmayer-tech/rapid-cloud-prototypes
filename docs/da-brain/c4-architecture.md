---
title: "da-brain C4 architecture"
summary: "Context, container, and component views of da-brain release 0.2.0, with the extractor, the CLI, the Claude API, and the Keychain."
status: "active"
---
# da-brain C4 architecture

> Status: matches the code of features 0000007-da-brain-core and 0000037-da-brain-memory-capture.

da-brain is a second brain for Claude. It stores requests, answers, and memories on the human's machine, and Claude searches them through MCP.

**Legend:**

- Release 0.1.0 (feature 0000007) built the core, the adapter, and the hook client.
- Release 0.2.0 (feature 0000037) adds the extractor thread, the entity graph, the CLI, the Claude API, and the Keychain.
- Elements tagged "release 3" are later releases, shown for context only.
- Two paid services receive text: Azure OpenAI for embeddings, and the Claude API for extraction and CLI answers.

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
  System_Ext(claudeapi, "Claude API", "Haiku 5.5 extracts memories. Opus 5.5 answers CLI questions.")
  System_Ext(keychain, "macOS Keychain", "Holds the Claude API key")

  Rel(human, brain, "Asks questions with da-brain ask")
  Rel(human, desktop, "Chats with")
  Rel(human, code, "Works with")
  Rel(human, obsidian, "Reads memories in")
  Rel(desktop, brain, "Searches, logs, saves", "MCP over stdio")
  Rel(code, brain, "Searches, logs, saves", "MCP over stdio and hooks")
  Rel(web, brain, "Searches, logs, saves", "MCP over HTTPS, release 3")
  Rel(obsidian, brain, "Opens vault files")
  Rel(brain, aoai, "Embeds text", "HTTPS")
  Rel(brain, claudeapi, "Extracts memories, answers questions", "HTTPS")
  Rel(brain, keychain, "Reads the key", "security command")
```

## Level 2: Containers

```mermaid
C4Container
  title da-brain: containers on the Mac

  System_Ext(desktop, "Claude Desktop")
  System_Ext(code, "Claude Code CLI")
  System_Ext(aoai, "Azure OpenAI", "text-embedding-3-small")
  System_Ext(claudeapi, "Claude API", "claude-haiku-5-5 and claude-opus-5-5")
  System_Ext(keychain, "macOS Keychain", "Service da-brain, account anthropic")
  Person(human, "Human", "Runs da-brain ask in a terminal")

  System_Boundary(b, "da-brain") {
    Container(mcp, "MCP adapter", "Python, mcp SDK (MCPServer), da-brain-mcp", "One process for each Claude client. Exposes 3 tools and 1 resource. Starts the core if none runs.")
    Container(hook, "Hook client", "Python script, da-brain-hook", "Called by Claude Code UserPromptSubmit and Stop hooks. Logs each turn and always exits 0.")
    Container(cli, "CLI", "Python, argparse, anthropic SDK, da-brain", "ask searches the brain and calls Opus 5.5. status shows the extraction counts. One process for each command.")
    Container(core, "Core service", "Python, Starlette, uvicorn, da-brain-core", "The only owner of the data. Core API, write queue, writer, and the extractor thread.")
    ContainerDb(db, "brain.db", "SQLite, WAL, FTS5, sqlite-vec", "Interactions, memories, entities, relations, keyword and vector indexes")
    ContainerDb(journal, "Write journal", "Files in ~/.da-brain/", "Queued writes not yet stored")
    ContainerDb(vault, "Vault", "Markdown with YAML frontmatter", "One file for each memory")
  }

  Rel(desktop, mcp, "Starts and calls", "stdio")
  Rel(code, mcp, "Starts and calls", "stdio")
  Rel(code, hook, "Runs on each turn")
  Rel(mcp, core, "Core API calls", "HTTP over a Unix socket")
  Rel(hook, core, "Log calls", "HTTP over a Unix socket")
  Rel(human, cli, "Runs")
  Rel(cli, core, "Search, log, and health calls", "HTTP over a Unix socket")
  Rel(cli, claudeapi, "Answers a question", "HTTPS")
  Rel(cli, keychain, "Reads the key", "security command")
  Rel(core, claudeapi, "Extracts memories", "HTTPS")
  Rel(core, keychain, "Reads the key", "security command")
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
  Container_Ext(cli, "CLI")
  System_Ext(claudeapi, "Claude API", "claude-haiku-5-5")
  System_Ext(keychain, "macOS Keychain")

  Container_Boundary(core, "Core service") {
    Component(api, "Core API", "Starlette routes", "Validates input. Reads go to search. Writes go to the queue and return 202 with a queue id.")
    Component(queue, "Write queue", "Journal and in-memory queue", "Journals each write before it acknowledges, and replays at start")
    Component(writer, "Writer", "Single thread", "Embeds, stores in one transaction, writes the vault, then clears the journal entry")
    Component(embed, "Embedder", "Embedder interface, openai SDK", "Calls Azure OpenAI. Chunks long text. Stores the model name. A fake backend serves the tests.")
    Component(search, "Hybrid search", "FTS5, sqlite-vec, rank fusion", "Merges keyword and vector ranks and adds citations. With expand, follows shared entities up to 3 hops.")
    Component(extractor, "Extractor", "Thread da-brain-extractor, anthropic SDK", "Takes pending interactions oldest first. Calls Haiku 5.5, validates the output, drops duplicates, journals one extraction entry, and pauses on a credit or key error.")
    Component(keys, "Key provider", "security command, environment", "Reads the key from the Keychain, else ANTHROPIC_API_KEY. Detects credit errors.")
    Component(store, "Storage interface", "sqlite3", "Schema, migrations, all SQL")
    Component(vaultw, "Vault writer", "python-frontmatter", "Writes and repairs vault files from the database")
    Component(life, "Lifecycle", "Lock file, socket", "Single instance, startup repair, socket at mode 0600")
  }

  ContainerDb_Ext(db, "brain.db")
  ContainerDb_Ext(vault, "Vault")

  Rel(mcp, api, "Calls")
  Rel(hook, api, "Calls")
  Rel(cli, api, "Calls")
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
  Rel(life, extractor, "Starts unless DA_BRAIN_EXTRACTOR is off")
  Rel(extractor, keys, "Asks for the key")
  Rel(keys, keychain, "Reads")
  Rel(extractor, claudeapi, "Extracts memories", "HTTPS")
  Rel(extractor, embed, "Embeds candidates for dedupe")
  Rel(extractor, store, "Reads pending interactions, sets status")
  Rel(extractor, queue, "Journals one extraction entry")
```

## Write flow

```mermaid
sequenceDiagram
  participant C as Claude client
  participant M as MCP adapter
  participant A as Core API
  participant J as Journal
  participant W as Writer
  participant D as brain.db
  C->>M: log_interaction(request, output, tags)
  M->>A: POST /v1/interactions
  A->>J: append entry with request id
  A-->>M: 202 with queue id
  M-->>C: queued, queue id
  W->>J: take next entry
  W->>W: embed text in chunks
  W->>D: insert in one transaction
  W->>J: clear entry
```

## Extraction flow

```mermaid
sequenceDiagram
  participant C as Claude client
  participant A as Core API
  participant D as brain.db
  participant X as Extractor thread
  participant K as Keychain
  participant H as Claude API (Haiku 5.5)
  participant J as Journal
  participant W as Writer
  C->>A: log interaction
  A-->>C: 202 queued
  Note over A,D: The writer stores the interaction with status pending
  X->>D: take the oldest pending interaction
  X->>K: read the key
  X->>H: extract memories, entities, relations
  H-->>X: JSON that the extractor validates
  X->>X: drop duplicates at cosine 0.92
  X->>J: append one extraction entry
  X->>W: submit
  W->>D: store memories, entities, relations, and status done in one transaction
```

On a missing key, a 401 or 403, or a credit error, the extractor marks every pending interaction `paused` and waits one hour. It then moves every paused interaction back to `pending`. A refusal or invalid output marks one interaction `failed`. A network error or a 5xx leaves it `pending`.

## Later releases

| Release | Adds | Change to this view |
|---------|------|---------------------|
| 3 | Remote brain | The core service runs in a container in Azure or AWS. An MCP adapter over HTTPS with auth sits in front of it. It reuses the extractor and the graph. |
| Backlog 0000012 | Backup and restore | A snapshot job reads `brain.db` and the vault |

## Memory capture decision

Release 0.2.0 built the background extractor, which the earlier plan called option B. ADR-0008 records the decision. Claude in the session can still call `save_memory` for an explicit fact, so both paths run together. The extractor runs on every logged interaction. It does not skip an interaction where Claude saved a memory, and the duplicate check at cosine 0.92 drops repeats.

| Concern | Result |
|---------|--------|
| Extra cost | About $5 a month at 9,000 interactions, from the Claude Max API credit |
| API key | In the Keychain, else `ANTHROPIC_API_KEY`. Never in a file. |
| Data leaving the machine | Every logged interaction goes to the Claude API a second time |
| Works offline | Logging and search do. Extraction waits until the API is reachable. |
| Credit safety | A credit error pauses extraction for one hour, so spend stops at the credit |
