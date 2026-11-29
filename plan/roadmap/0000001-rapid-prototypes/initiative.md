---
title: "Initiative: 0000001 - Rapid prototypes"
summary: "Scaffold the prototype repo and build da-brain, a Claude second brain that runs on a Mac or in the cloud."
status: "blocked"  # proposed | charted | active | delivered | blocked
---
# Initiative: 0000001 - Rapid prototypes

**Goal:** Set up the repo for rapid prototypes, one folder per prototype. Deliver da-brain, an MCP second brain that stores Claude requests, outputs, and memories for Claude Desktop, Claude Code, and claude.ai chat.

**Branch:** initiative/0000001-rapid-prototypes

**Status:** blocked

**Blocked reason:** The driver needs a working `gh` CLI and a long-running host. The cloud session has neither. On 2026-11-27 the human chose single-feature releases instead: 0000007, then the extractor, then the remote brain.

**Position:** 1

**Speed:** standard

**Step CI fixes:** allowed

**Concurrency:** 1

## Stop conditions

- A step prints a `Blocked:` line.
- A step's CI fails twice after its own fix attempts.
- A step needs a library, a service, or a schema change that no row below lists.
- A step needs a credential, such as `ANTHROPIC_API_KEY` or a cloud login.

## Schema changes

**Unpredicted additive changes:** pre-approved

| Step | Component | Change | Kind |
|------|-----------|--------|------|
| 1 | none | none | none |
| 2 | da-brain | New SQLite tables `interactions` and `memories` with the brief's columns. New FTS5 and `sqlite-vec` virtual tables that index them. A `schema_version` table for migrations. | additive |
| 3 | da-brain | New SQLite tables `entities`, `memory_entities`, and `relations` for the entity graph | additive |
| 4 | da-brain | none | none |
| 5 | da-brain | none | none |

## Dependencies

| Step | Name | Kind | Purpose |
|------|------|------|---------|
| 1 | none | none | none |
| 2 | `uv` | library | Python 3.12 install and dependency management |
| 2 | `mcp` | library | Official MCP Python SDK (FastMCP) for stdio and streamable HTTP |
| 2 | `sqlite-vec` | library | Vector similarity search inside SQLite |
| 2 | `fastembed` | library | Local ONNX text embeddings with no API cost |
| 2 | `python-frontmatter` | library | YAML frontmatter for the Markdown vault |
| 2 | `pytest` | library | Test runner |
| 2 | GitHub Actions | service | CI workflow for the da-brain tests |
| 3 | `anthropic` | library | Official Anthropic SDK for the extractor and the CLI wrapper |
| 3 | Claude API (`claude-haiku-5-5`) | service | Memory extraction at run time. Tests stub it. |
| 4 | none | none | none |
| 5 | Docker | service | Container image for the streamable HTTP server |
| 5 | OpenTofu | library | Infrastructure as code for both clouds |
| 5 | Azure Container Apps with Azure Files | service | Low-cost Azure host with a persistent volume |
| 5 | AWS ECS Fargate with EFS | service | Low-cost AWS host with a persistent volume |

## Decisions

| Step | Fork | Pre-approved answer | Bump effect |
|------|------|---------------------|-------------|
| 1 | Migration: 0007 | none. The condition is false because every backlog entry has `priority` and `theme`. | none |
| 1 | The prose hook blocks `plan/backlog/index.md`, because the pack script writes a passive line | Run `node ravintio-zero/scripts/prose-check.mjs update --init` once, then commit the index and the new `plan/state/prose-baseline.json` | none |
| 2 | The Python build cannot load the `sqlite-vec` extension | Use the `uv`-managed Python. If it still fails, fall back to cosine similarity in Python behind the same search interface, and log the fallback. | none |
| 2 | The `fastembed` model download fails in a test or in CI | Unit tests use a deterministic fake embedder. One marked test uses the real model, and CI caches it. | none |
| 2 | The repo has no CI workflow | May add `.github/workflows/da-brain.yml` that runs the da-brain tests | none |
| 2 | Hybrid search needs a rank merge method | Use reciprocal rank fusion of the FTS5 and vector ranks | none |
| 3 | No `ANTHROPIC_API_KEY` in the step session | Stub the Claude client in every test. Never ask for or read a key. | none |
| 3 | Structured outputs do not fit the extraction shape | Use a strict tool definition with `tool_choice` `auto` | none |
| 3 | Entity names differ only in case or spacing | Normalise to lower case with single spaces before matching. No fuzzy matching. | none |
| 3 | Background extraction needs a worker | Use a thread pool in the server process. No queue service. | none |
| 4 | Claude Desktop cannot run in CI | Test the stdio server as a subprocess with an MCP client. The human runs the Desktop check after delivery. | none |
| 4 | Claude Code hooks need a script | May add `src/da-brain/hooks/` scripts and a sample `.claude/settings.json` snippet under `docs/da-brain/` | none |
| 5 | No cloud credentials in the step session | Write the container and the OpenTofu code. Run `tofu validate` only. The human deploys. | none |
| 5 | The claude.ai custom connector needs OAuth and the MCP SDK cannot serve it | Ship bearer token auth for Claude Code. File a backlog entry for OAuth. | none |
| 5 | Docker is missing on the local machine | Mark the container test `CI` and run it there | none |
| 1-5 | Confirmation: none | No step loads a skill that asks for a confirmation | none |

## Baselines

| Step | Target | Baseline | Source |
|------|--------|----------|--------|
| 1-5 | none | none | none |

## Criteria

| Step | Criterion | Noise and margin | Checked in |
|------|-----------|------------------|------------|
| 1 | `product.yml` declares `id: "rapid-cloud-prototypes"` | None. A file check. | local |
| 2 | A test calls each MCP tool through an in-process client and finds the rows and vault files | None. Fake embedder, fixed data. | local |
| 2 | Hybrid search ranks an exact keyword match in the top 3 | Fixed data with a fake embedder gives a fixed order | local |
| 3 | A stubbed extraction stores only the novel memories | None. Stubbed model. | local |
| 3 | A graph-expanded `search_brain` returns a memory linked two hops away through a shared entity | None. Fixed data. | local |
| 4 | A stdio subprocess smoke test logs and finds an interaction | Subprocess start time varies. Use a 30-second timeout. | local |
| 5 | The container rejects a request with no credential and serves one with a valid token | Container start time varies. Use a 60-second timeout. | CI |

## P1 skips

| Step | Skip P1 | Reason |
|------|---------|--------|
| 1 | yes | A chore with exact tasks and no application code |
| 2 | no | New component with code and schema |
| 3 | no | New code that calls the Claude API |
| 4 | no | New code, hooks, and tests |
| 5 | no | New container, infrastructure code, and auth |

## Steps

| Step | Feature id | Title | Backlog entries | Bump | Version | Status | Lane | After |
|------|------------|-------|-----------------|------|---------|--------|------|-------|
| 1 | 0000007 | Prototype repo scaffold | 0000002 | minor | | pending | repo | |
| 2 | 0000008 | da-brain storage and MCP core | 0000003 | minor | | pending | da-brain | 1 |
| 3 | 0000009 | da-brain memory extractor | 0000004 | minor | | pending | da-brain | 2 |
| 4 | 0000010 | da-brain Claude integration | 0000005 | minor | | pending | da-brain | 3 |
| 5 | 0000011 | da-brain remote brain | 0000006 | minor | | pending | da-brain | 4 |

## Merges

The merge queue adds one row for each step it merges. See the merge queue section of the roadmap standards.

| Step | PR | Merge commit | Version | Merged at |
|------|----|--------------|---------|-----------|
