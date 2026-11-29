---
title: "Requirement: REQ-007 - Claude integration"
summary: "Copy-ready config for Claude Desktop and Claude Code, a stdio smoke test, and a Mac run guide."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-007 - Claude integration

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-007
**Priority:** must-have

## User Story

As the human, I connect da-brain to Claude Desktop and Claude Code with copy-ready config, so that setup takes minutes.

## Functional Requirements
- The MCP adapter runs over stdio by default, through the console script `da-brain-mcp`. A `--http` flag serves streamable HTTP on `127.0.0.1` for local testing.
- `docs/da-brain/run-guide.md` lists the Mac steps: Azure OpenAI setup, `az login`, settings, `uv sync`, and the Claude config.
- The run guide ends with a check that the brain stored a row.
- `docs/da-brain/claude_desktop_config.json` holds the exact `mcpServers` snippet for Claude Desktop.
- `src/da-brain/.mcp.json` holds the Claude Code project config.
- `src/da-brain/CLAUDE.md` tells Claude Code to call `search_brain` before answering and `log_interaction` after.
- `docs/da-brain/chat-instructions.md` holds a project-instructions snippet for chat.
- The run guide warns that syncing `vault/` to iCloud or Obsidian Sync sends data off the Mac.

## Acceptance Criteria
- [ ] AC-1: Stdio smoke test (brief AC-8)
  - Given a temporary data folder and the fake embedder
  - When a test starts `da-brain-mcp` as a subprocess and connects an MCP client over stdio
  - Then `log_interaction` returns a queue id
  - And `search_brain` finds the interaction within 30 seconds
- [ ] AC-2: Config files parse
  - Given the repo
  - When a test loads `docs/da-brain/claude_desktop_config.json` and `src/da-brain/.mcp.json`
  - Then both parse as JSON and name the `da-brain-mcp` command

## Dependencies
- REQ-002, REQ-003, REQ-004, REQ-009
