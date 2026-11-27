---
title: "Backlog Entry: 0000005 - da-brain Claude integration"
summary: "Connect da-brain to Claude Desktop and Claude Code on a Mac, with automatic capture in Claude Code."
status: "open"
priority: "high"
theme: "da-brain"
---
# Backlog Entry: 0000005 - da-brain Claude integration

**Source feature:** none (human request)

**Source phase:** none (human request)

**Deferral source:** human request

**Date filed:** 2026-11-27

---

## Problem

The brain must plug into Claude Desktop chat and the Claude Code CLI on the human's Mac. The human also needs a way to test that it stores data.

## Suggested Action

- `src/da-brain/CLAUDE.md` tells Claude Code to call `search_brain` and `log_interaction`.
- The exact `claude_desktop_config.json` snippet, a `.mcp.json` for Claude Code, and a project-instructions snippet for chat.
- Claude Code hooks (`UserPromptSubmit` and `Stop`) that log each turn without relying on the model.
- A Mac run guide in `docs/da-brain/`: install, migrate, connect, verify.
- An end-to-end smoke test that starts the server as a subprocess over stdio, logs an interaction, and finds it with `search_brain`.

Done when the smoke test passes, and the run guide lists the commands the human runs to see a stored row from Claude Desktop.

## Why Deferred

Charted as step 4 of initiative 0000001.
