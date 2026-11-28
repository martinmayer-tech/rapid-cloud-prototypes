---
title: "Backlog Entry: 0000006 - da-brain remote brain"
summary: "Host da-brain cheaply in Azure or AWS with auth, for claude.ai chat and cloud Claude Code sessions."
status: "open"
priority: "medium"
theme: "da-brain"
---
# Backlog Entry: 0000006 - da-brain remote brain

**Source feature:** none (human request)

**Source phase:** none (human request)

**Deferral source:** human request

**Date filed:** 2026-11-27

---

## Problem

claude.ai web and mobile chat, and cloud Claude Code sessions, reach only remote MCP servers. A brain on the Mac is out of their reach, so each surface would keep a separate memory.

## Suggested Action

- A container image for the streamable HTTP server, with the SQLite file and vault on a persistent volume.
- Infrastructure as code for one low-cost target on Azure and one on AWS. P0 picks the services from current pricing.
- Authentication on every request, OAuth or a bearer token, chosen from the current claude.ai custom connector docs at P0. No unauthenticated endpoint.
- Embeddings in the cloud: the human doubts that the local model runs well inside a small container. Compare a hosted embedding API, such as Voyage AI, with the local model in a 1 GB container. Use the embedder interface from release 1. If the cloud uses a different model than the Mac, re-embed any data moved between them.
- A guide to add the server as a claude.ai custom connector and as a remote server in Claude Code.

Done when a test against the built container rejects a request with no credential, and stores and finds an interaction with a valid one.

## Why Deferred

Charted as step 5 of initiative 0000001.
