---
title: "Domain Glossary - da-brain core"
summary: "Definitions of domain terms used within this feature."
status: "active"
version: "0.1.0"
---
# Domain Glossary - da-brain core

**Skill:** [plan](../skills/ravintio-plan/SKILL.md) (updated by any agent that introduces a new domain term)
**Feature:** 0000007-da-brain-core
**Version:** 0.1.0

## Terms

| Term | Definition | Aliases | Used In |
|------|-----------|---------|---------|
| Brain | One person's store of interactions and memories, held in one data folder | second brain | da-brain |
| Data folder | The folder that holds `brain.db`, `vault/`, `journal/`, `pending/`, `core.sock`, and `core.lock`. Default `~/.da-brain/`. | `DA_BRAIN_HOME` | da-brain |
| Interaction | One request from the user and Claude's answer, with a session id, timestamp, and tags | turn, request and answer pair | da-brain |
| Memory | A short fact, preference, project, or decision worth recalling later | | da-brain |
| Category | The kind of memory: `fact`, `preference`, `project`, or `decision` | | da-brain |
| Chunk | A slice of an interaction or memory text, about 400 tokens with overlap, that gets its own embedding | | da-brain |
| Embedding | A vector of 1,536 numbers for one chunk, from the embedder, with the model name stored beside it | vector | da-brain |
| Embedder | The interface that turns text into embeddings. Backends: `azure` and `fake`. | | da-brain |
| Core service | The one process that owns the data folder and serves the core API | core | da-brain |
| Core API | The HTTP API the core serves on `core.sock`, under `/v1/` | | da-brain |
| Journal | Files in `journal/`, one for each accepted write the writer has not yet stored | write journal | da-brain |
| Queue id | The `request_id` the core returns with `202` for an accepted write | request id | da-brain |
| Writer | The single thread in the core that embeds and stores journal entries | single writer | da-brain |
| Hybrid search | Keyword rank from FTS5 and vector rank from `sqlite-vec`, merged by reciprocal rank fusion | | da-brain |
| Citation | The `type`, `id`, and `timestamp` that identify a search result's source row | | da-brain |
| Vault | Markdown files with YAML frontmatter, one per memory, that Obsidian can read | | da-brain |
| MCP adapter | The process a Claude client starts. It exposes the MCP tools and resource and calls the core API. | | da-brain |
| Hook client | The `da-brain-hook` script that Claude Code runs on `UserPromptSubmit` and `Stop` | | da-brain |
| Recent context | The `brain://recent-context` resource: the 10 newest memories and the project memories | | da-brain |
