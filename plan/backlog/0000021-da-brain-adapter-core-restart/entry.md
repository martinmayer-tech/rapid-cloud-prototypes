---
title: "Backlog Entry: 0000021 - da-brain adapter core restart"
summary: "Make the MCP adapter start a new core when the core dies after the adapter started."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000021 - da-brain adapter core restart

**Source feature:** 0000007-da-brain-core

**Source phase:** P2

**Deferral source:** tech debt

**Date filed:** 2026-11-28

---

## Problem

`da-brain-mcp` calls `ensure_core` once, at start (`src/da-brain/da_brain/mcp_server.py`, `main`). If the core dies later, every tool call fails. Each tool returns the error "The da-brain is unavailable". The adapter never starts a new core. The human must restart Claude Desktop or Claude Code to recover. A crash or a forced stop of the core causes it.

## Suggested Action

Call `ensure_core` again when a tool call raises `CoreUnavailable`, then retry the call once. Add a test that stops the core between two tool calls and expects the second call to succeed.

## Why Deferred

The prototype release has a fixed budget. The failure needs a crash after start, which is rare on one Mac. The journal keeps every accepted write, so the data survives while the adapter waits for a restart.
