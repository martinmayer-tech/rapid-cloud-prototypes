# da-brain purpose

**Component:** da-brain
**Feature:** 0000007-da-brain-core, 0000037-da-brain-memory-capture

da-brain is a local second brain for Claude. It stores requests, answers, and memories on the human's Mac. Claude searches them over MCP, so a later session knows what an earlier one learned. Since release 0.2.0 the core also turns each logged interaction into memories in the background.

## What it does

- Stores each memory with a category and tags.
- Stores each request and answer pair with a session id and tags.
- Extracts memories, entities, and relations from each pair in the background, with Claude Haiku 5.5.
- Searches both by keyword and by meaning, and returns a citation for each result.
- Follows shared entities from the hits, when a search sets `expand`, to find linked memories.
- Answers a question from the terminal with `da-brain ask`, using the brain as context and Claude Opus 5.5.
- Offers the 10 newest memories and up to 20 project memories as the resource `brain://recent-context`.
- Mirrors each memory to a Markdown file with YAML frontmatter, so Obsidian can read it.
- Logs each Claude Code turn through hooks, so capture does not depend on the model.

## Who uses it

| User | How |
|------|-----|
| The human | Chats in Claude Desktop or works in Claude Code. Asks questions with `da-brain ask`. Reads the vault in Obsidian. |
| Claude | Calls `save_memory`, `log_interaction`, and `search_brain`, and reads `brain://recent-context`. |

## Layers

| Layer | Console script | Role |
|-------|----------------|------|
| Core service | `da-brain-core` | Owns `brain.db`, the journal, and the vault. Serves the core API on a Unix socket. Runs the extractor thread. |
| MCP adapter | `da-brain-mcp` | A thin client of the core. Claude Desktop and Claude Code start it over stdio. |
| Hook client | `da-brain-hook` | A thin client of the core. Claude Code runs it on `UserPromptSubmit` and `Stop`. |
| CLI | `da-brain` | A thin client of the core. `ask` calls Claude Opus 5.5. `status` shows the extraction counts. |

Only the core writes `brain.db`, `journal/`, and `vault/` (ADR-0002). The adapter, the hook client, and the CLI call the core API, and each one starts the core when none runs.

## What it does not do

- It does not serve remote clients. That is release 3, backlog entry 0000006.
- It does not back up the data, apart from the one-off copy before the schema upgrade. See backlog entry 0000012.
- It does not read vault edits back into the database. The database is the source of truth.
- It does not update or delete a memory. See backlog entry 0000022.
- It does not extract again from an interaction marked `failed`. See backlog entry 0000046.
- It does not spend beyond the Claude Max API credit. A credit error pauses extraction.

## Data and cost

All data sits in `~/.da-brain/`, or in the folder that `DA_BRAIN_HOME` names. Two services receive text. Azure OpenAI receives it for embedding. The Claude API receives each interaction for extraction, and each `da-brain ask` question with its results. The Claude API key never sits in a file. Embeddings cost under $2 a month at heavy use. Extraction and CLI answers add about $10 a month of Claude credit (`plan/_archive/0000037-da-brain-memory-capture-2026-12-05/cost-model.md`).

## Related documents

- [Interface contract](interface-contract.md)
- [Architecture](c4-architecture.md)
- [Data contract](data-contract.md)
- [Run guide](run-guide.md)
