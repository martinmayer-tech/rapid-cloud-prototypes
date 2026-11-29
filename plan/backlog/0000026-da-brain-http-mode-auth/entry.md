---
title: "Backlog Entry: 0000026 - da-brain HTTP mode authentication"
summary: "Add authentication to the adapter's HTTP mode."
status: "open"
priority: "high"
theme: "da-brain"
---
# Backlog Entry: 0000026 - da-brain HTTP mode authentication

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-28

---

## Problem

Security finding S-001. `da-brain-mcp --http` serves the MCP tools on 127.0.0.1 with no authentication (`src/da-brain/da_brain/mcp_server.py`). In the review, a second local user read a stored memory over TCP, while the Unix socket refused the same user. On a single-user Mac the risk is medium. On a shared host it is high.

## Suggested Action

Require a bearer token for HTTP mode, read from a file in the data folder at mode 0600. Or serve HTTP on a Unix socket instead. Release 3 needs remote auth anyway, so the same design can serve both.

## Why Deferred

HTTP mode exists only for local tests, and the run guide warns against other use. Remote auth belongs to release 3 (entry 0000006).
