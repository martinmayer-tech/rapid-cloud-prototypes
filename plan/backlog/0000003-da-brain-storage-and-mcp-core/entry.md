---
title: "Backlog Entry: 0000003 - da-brain storage and MCP core"
summary: "Local SQLite brain with hybrid search, a Markdown vault, and an MCP server."
status: "open"
priority: "high"
theme: "da-brain"
---
# Backlog Entry: 0000003 - da-brain storage and MCP core

**Source feature:** none (human request)

**Source phase:** none (human request)

**Deferral source:** human request

**Date filed:** 2026-11-27

---

## Problem

The human wants an "AI second brain" that stores every request, output, and extracted memory from Claude sessions. Nothing stores or retrieves them today.

## Suggested Action

- Python 3.12 with `uv`, in `src/da-brain/`, docs in `docs/da-brain/`.
- SQLite table `interactions`: `id`, `session_id`, `timestamp`, `user_request`, `assistant_output`, `tags`, `embedding`.
- SQLite table `memories`: `id`, `created_at`, `updated_at`, `category`, `content`, `source_interaction_id`, `importance_score`, `embedding`.
- A memory `category` is `fact`, `preference`, `project`, or `decision`.
- Hybrid search: FTS5 keyword rank plus `sqlite-vec` similarity, with local `fastembed` embeddings.
- Markdown vault: one Obsidian-compatible `.md` file with YAML frontmatter for each saved memory and major output, in a `vault/` folder beside the database.
- MCP server (official `mcp` SDK, FastMCP) over stdio and streamable HTTP. Tools `save_memory(content, category, tags)`, `log_interaction(request, output, tags)`, and `search_brain(query, limit)`. Resource `brain://recent-context` returns the last 10 memories and active project summaries.
- `log_interaction` exposes a hook point for the step 3 extractor and does no extraction itself.

Done when a test calls each MCP tool through an in-process client, and the rows and vault files exist afterwards.

## Why Deferred

Charted as step 2 of initiative 0000001.
