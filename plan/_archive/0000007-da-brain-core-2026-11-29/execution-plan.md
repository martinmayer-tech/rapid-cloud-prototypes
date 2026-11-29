# Execution Plan - da-brain core

> Every requirement must be traceable to a user story or acceptance criterion.

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Version:** 0.1.0
**Status:** active

## Active Skills

| Skill | Scope | Purpose |
|-------|-------|---------|
| none | plan | No capability skill applies |

## Functional Requirements Directory

Functional requirements are split into individual files, one user story per file, at `plan/current/requirements/`.

| File | Requirement |
|------|------------|
| [req-001-repo-scaffold.md](requirements/req-001-repo-scaffold.md) | Product id, prototype layout, prose baseline, backlog index |
| [req-002-save-memory.md](requirements/req-002-save-memory.md) | `save_memory` queues and stores a memory |
| [req-003-log-interaction.md](requirements/req-003-log-interaction.md) | `log_interaction` queues and stores a pair |
| [req-004-search-brain.md](requirements/req-004-search-brain.md) | Hybrid search with citations and vector repair |
| [req-005-recent-context.md](requirements/req-005-recent-context.md) | `brain://recent-context` resource |
| [req-006-markdown-vault.md](requirements/req-006-markdown-vault.md) | Vault files and repair |
| [req-007-claude-integration.md](requirements/req-007-claude-integration.md) | Config, stdio smoke test, run guide |
| [req-008-claude-code-hooks.md](requirements/req-008-claude-code-hooks.md) | Hook client logs each turn |
| [req-009-core-service-lifecycle.md](requirements/req-009-core-service-lifecycle.md) | Core start, single instance, journal replay |
| [req-010-offline-tests-and-ci.md](requirements/req-010-offline-tests-and-ci.md) | Offline tests and CI |

## Non-Functional Requirements

| ID | Category | Requirement | Target | Measurement |
|----|----------|------------|--------|-------------|
| NFR-001 | Durability | No queued write lost or doubled across a forced stop | 0 lost, 0 duplicated out of 1,000 | REQ-009 AC-2 |
| NFR-002 | Security | Data folder and socket closed to other users | Folder mode `0700`, socket mode `0600` | REQ-009 AC-1 |
| NFR-003 | Security | No network listener | 0 TCP listening sockets from the core | A test lists the core's open sockets |
| NFR-004 | Privacy | No request or output text in logs | 0 log lines that contain a test sentinel string | A test logs a sentinel and greps `core.log` |
| NFR-005 | Performance | Latency | Deferred by the human on 2026-11-28 | none |

## API Summary

The full contract is in `openapi-spec.yaml`. The API runs on the Unix socket `core.sock`.

| Method | Path | Description | Feature |
|--------|------|-------------|---------|
| GET | /v1/health | Core status, schema version, pending writes | da-brain core |
| POST | /v1/memories | Queue a memory, `202` with a queue id | da-brain core |
| POST | /v1/interactions | Queue a request and answer pair | da-brain core |
| GET | /v1/queue/{request_id} | State of a queued write | da-brain core |
| GET | /v1/search | Hybrid search with citations | da-brain core |
| GET | /v1/recent-context | Newest memories and project memories | da-brain core |

## Data Model Summary

The full schema is in `docs/da-brain/data-contract.md`.

| Entity | Owner Component | Key Fields | Relationships |
|--------|----------------|------------|--------------|
| interactions | da-brain | id, request_id, session_id, timestamp, user_request, assistant_output, tags | memories reference it |
| memories | da-brain | id, request_id, category, content, importance_score, tags | optional source interaction |
| chunks | da-brain | id, owner_type, owner_id, seq, text, model | one owner row |
| chunk_fts | da-brain | FTS5 over chunk text | mirrors chunks |
| chunk_vec | da-brain | 1,536-number embedding per chunk | mirrors embedded chunks |
| schema_version | da-brain | version, applied_at | none |

## Component Interactions

```mermaid
flowchart LR
    CD[Claude Desktop] -->|stdio| M[da-brain-mcp]
    CC[Claude Code] -->|stdio| M
    CC -->|hooks| H[da-brain-hook]
    M -->|HTTP on core.sock| C[da-brain-core]
    H -->|HTTP on core.sock| C
    C -->|SQL| D[(brain.db)]
    C -->|files| V[vault and journal]
    C -->|HTTPS, Entra ID| A[Azure OpenAI]
```

## Test impact

| Cause | Test | Unit |
|-------|------|------|
| Backlog entry id 0000002 | `test-0000545-req-002-queue-resolves-feature-id.sh`, `test-0000481-req-001-queue-regenerates.sh`, `test-0000321-req-005-default-migration.sh`. They use 0000002 as their own fixture id, so this run does not affect them. | U1 |
| Backlog entry id 0000003 | `test-0000545-req-002-queue-resolves-feature-id.sh`, `test-0000321-req-005-default-migration.sh`, `test-0000581-req-001-004-cleanup-script.sh`. Fixture ids only. | U1 |
| Backlog entry id 0000005 | `test-0000199-req-001-003-reserve-ids-from-counter.sh`, `test-0000485-req-001-id-collisions.sh`, `helpers/anchor-conversions.txt`. Fixture ids only. | U1 |
| Workflow job edit (new `da-brain.yml`) | `test-0000319-req-002-ci-jobs.sh`, `test-0000317-req-001-003-004-rules-ignores-checks.sh`, `test-0000189-req-005-consumer-migration.sh`, `test-0000385-req-003-clean-clone.sh`, `test-0000394-req-002-pinned-actions.sh`. The pinned-actions suite lints every workflow, so `da-brain.yml` pins each action to a commit SHA. | U10 |
| New test file (non-suite, under `src/da-brain/tests/`) | `run-tests.sh` and `run-tests.ps1` run pack suites only. The da-brain tests run through `pytest` and CI. Repo-wide style test `test-0000383-req-001-005-test-impact-causes.sh`. | U2 |
| Regression copies | none found | all |

## Branch-point reads

Base branch `main` at `1f26ba3`.

| File | Commit read | Unit |
|------|-------------|------|
| `product.yml` | new | U1 |
| `ravintio-overrides/instructions/prototype-layout.md` | new | U1 |
| `plan/state/prose-baseline.json` | new | U1 |
| `plan/backlog/index.md` | new | U1 |
| `.gitignore` | 72f9b8b | U1 |
| `src/da-brain/component.yml` | new | U11 |
| `src/da-brain/pyproject.toml` and `src/da-brain/da_brain/` | new | U2 to U9 |
| `src/da-brain/tests/` | new | U2 to U9 |
| `.github/workflows/da-brain.yml` | new | U10 |
| `docs/da-brain/` files | new | U11 |
| `src/da-brain/CLAUDE.md`, `src/da-brain/.mcp.json` | new | U11 |

## Concurrency plan

Units: U1 scaffold (REQ-001). U2 package and test harness (REQ-010). U3 storage and schema (REQ-009). U4 embedder and chunker (REQ-004). U5 core service, journal, writer, and lifecycle (REQ-002, REQ-003, REQ-009). U6 search and recent context (REQ-004, REQ-005). U7 vault (REQ-006). U8 MCP adapter and client (REQ-007). U9 hook client (REQ-008). U10 CI workflow (REQ-010). U11 living docs and config (REQ-007).

| Unit | Depends on | Writes | Batch | Sequential reason | Shared resources |
|------|-----------|--------|-------|-------------------|------------------|
| U1 | none | `product.yml`, `ravintio-overrides/instructions/prototype-layout.md`, `plan/state/prose-baseline.json`, `plan/backlog/index.md`, `.gitignore` | 1 | none | none |
| U2 | none | `src/da-brain/pyproject.toml`, `src/da-brain/uv.lock`, `src/da-brain/da_brain/__init__.py`, `src/da-brain/da_brain/config.py`, `src/da-brain/tests/conftest.py` | 1 | none | `src/da-brain/.venv` |
| U3 | U2 | `src/da-brain/da_brain/storage.py`, `src/da-brain/tests/test_storage.py` | 2 | none | none |
| U4 | U2 | `src/da-brain/da_brain/embedder.py`, `src/da-brain/tests/test_embedder.py` | 2 | none | none |
| U10 | U2 | `.github/workflows/da-brain.yml` | 2 | none | none |
| U5 | U3, U4 | `src/da-brain/da_brain/core.py`, `src/da-brain/da_brain/journal.py`, `src/da-brain/da_brain/writer.py`, `src/da-brain/tests/test_core.py`, `src/da-brain/tests/test_durability.py` | 3 | none | none |
| U6 | U3, U4 | `src/da-brain/da_brain/search.py`, `src/da-brain/tests/test_search.py` | 3 | none | none |
| U7 | U3 | `src/da-brain/da_brain/vault.py`, `src/da-brain/tests/test_vault.py` | 3 | none | none |
| U8 | U5, U6, U7 | `src/da-brain/da_brain/client.py`, `src/da-brain/da_brain/mcp_server.py`, `src/da-brain/tests/test_mcp.py` | 4 | none | none |
| U9 | U5 | `src/da-brain/da_brain/hook.py`, `src/da-brain/tests/test_hook.py` | 4 | none | none |
| U11 | U8, U9 | `docs/da-brain/run-guide.md`, `docs/da-brain/claude_desktop_config.json`, `docs/da-brain/claude-code-hooks.json`, `docs/da-brain/chat-instructions.md`, `docs/da-brain/c4-architecture.md`, `docs/da-brain/README.md`, `src/da-brain/CLAUDE.md`, `src/da-brain/.mcp.json`, `src/da-brain/component.yml` | 5 | The docs describe the finished code, so this unit waits for every code unit | none |

## Assumptions

| ID | Assumption | Impact if Wrong |
|----|-----------|----------------|
| A-001 | One person uses one brain | Concurrent users would need auth and per-user data |
| A-002 | The human has an Azure OpenAI deployment and a role that allows calls | Semantic search stays off. Keyword search still works. |
| A-003 | The `mcp` SDK installs Starlette and uvicorn | They become direct dependencies, which the approved list covers |
| A-004 | Claude Code hook payloads carry `session_id`, `prompt`, and `transcript_path` | REQ-008 needs a different source for the turn text |

## Open Questions

| ID | Question | Blocking |
|----|----------|----------|
| none | | |
