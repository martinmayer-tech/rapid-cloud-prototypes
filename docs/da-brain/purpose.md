# da-brain purpose

**Component:** da-brain
**Feature:** 0000007-da-brain-core

da-brain is a local second brain for Claude. It stores requests, answers, and memories on the human's Mac. Claude searches them over MCP, so a later session knows what an earlier one learned.

## What it does

- Stores each memory with a category and tags.
- Stores each request and answer pair with a session id and tags.
- Searches both by keyword and by meaning, and returns a citation for each result.
- Offers the 10 newest memories and up to 20 project memories as the resource `brain://recent-context`.
- Mirrors each memory to a Markdown file with YAML frontmatter, so Obsidian can read it.
- Logs each Claude Code turn through hooks, so capture does not depend on the model.

## Who uses it

| User | How |
|------|-----|
| The human | Chats in Claude Desktop or works in Claude Code. Reads the vault in Obsidian. |
| Claude | Calls `save_memory`, `log_interaction`, and `search_brain`, and reads `brain://recent-context`. |

## Layers

| Layer | Console script | Role |
|-------|----------------|------|
| Core service | `da-brain-core` | Owns `brain.db`, the journal, and the vault. Serves the core API on a Unix socket. |
| MCP adapter | `da-brain-mcp` | A thin client of the core. Claude Desktop and Claude Code start it over stdio. |
| Hook client | `da-brain-hook` | A thin client of the core. Claude Code runs it on `UserPromptSubmit` and `Stop`. |

Only the core writes `brain.db`, `journal/`, and `vault/` (ADR-0002). The adapter and the hook client call the core API, and either one starts the core when none runs.

## What it does not do

- It does not extract memories with a model. That is release 2, backlog entry 0000004.
- It does not serve remote clients. That is release 3, backlog entry 0000006.
- It does not back up the data. See backlog entry 0000012.
- It does not read vault edits back into the database. The database is the source of truth.
- It does not update or delete a memory. See backlog entry 0000022.

## Data and cost

All data sits in `~/.da-brain/`, or in the folder that `DA_BRAIN_HOME` names. Only Azure OpenAI receives text, for embedding. The estimated cost is under $2 a month at heavy use (`plan/_archive/0000007-da-brain-core-2026-11-29/cost-model.md`).

## Related documents

- [Interface contract](interface-contract.md)
- [Architecture](c4-architecture.md)
- [Data contract](data-contract.md)
- [Run guide](run-guide.md)
