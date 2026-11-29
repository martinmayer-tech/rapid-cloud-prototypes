# Execution Plan - da-brain memory capture

> Every requirement must be traceable to a user story or acceptance criterion.

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Version:** 0.2.0
**Status:** active

## Active Skills

| Skill | Scope | Purpose |
|-------|-------|---------|
| none | plan | No capability skill applies |

## Functional Requirements Directory

Functional requirements are split into individual files, one user story per file, at `plan/current/requirements/`.

| File | Requirement |
|------|------------|
| [req-001-memory-extractor.md](requirements/req-001-memory-extractor.md) | Background Haiku 5.5 extractor with dedupe and one store per extraction |
| [req-002-credit-safety.md](requirements/req-002-credit-safety.md) | Keychain key provider, credit and key pause, hourly retry |
| [req-003-entity-graph.md](requirements/req-003-entity-graph.md) | Entities, relations, and expanded search up to 3 hops |
| [req-004-cli.md](requirements/req-004-cli.md) | `da-brain ask` on Opus 5.5 and `da-brain status` |
| [req-005-python-lint.md](requirements/req-005-python-lint.md) | `ruff` locally and in CI |
| [req-006-pipeline-fixes.md](requirements/req-006-pipeline-fixes.md) | Version list fix and `edited` PR trigger |
| [req-007-schema-upgrade.md](requirements/req-007-schema-upgrade.md) | Backup and schema version 2 upgrade |

## Non-Functional Requirements

| ID | Category | Requirement | Target | Measurement |
|----|----------|------------|--------|-------------|
| NFR-001 | Cost | No spend beyond the Max API credit | 0 calls within 1 hour after a credit error. At most 3 requests per interaction. | REQ-002 AC-1 with a fake clock |
| NFR-002 | Durability | Logging never waits for extraction | `202` returns while a stub extraction blocks for 5 seconds | REQ-001 AC-3 |
| NFR-003 | Durability | No interaction lost and no memory doubled when extraction fails or the core dies | 0 lost interactions, 0 duplicate memories after `SIGKILL` and restart | REQ-001 AC-3 |
| NFR-004 | Security | The key never reaches a file, a log, or a test | 0 log lines or exception texts that hold a sentinel key | REQ-002 AC-3 |
| NFR-005 | Privacy | Release 1 rule holds: no request or output text in logs | 0 log lines that hold a test sentinel string from an interaction | Release 1 test, extended to extraction events |
| NFR-006 | Durability | The upgrade keeps every row | Equal row counts per table before and after | REQ-007 AC-1 |
| NFR-007 | Performance | Latency | Deferred, as in release 1 | none |

## API Summary

The full contract is in `openapi-spec.yaml`. Changes from 0.1.0 are additive.

| Method | Path | Description | Feature |
|--------|------|-------------|---------|
| GET | /v1/health | Adds `extraction` counts by status | da-brain memory capture |
| GET | /v1/search | Adds `expand` and `hops`. Results add `hops` and `via`. | da-brain memory capture |
| POST | /v1/interactions | Unchanged. The CLI logs pairs tagged `cli` through it. | da-brain memory capture |

The CLI calls the Claude API (`claude-opus-5-5`) and the core extractor calls `claude-haiku-5-5`, both through the `anthropic` SDK (ADR-0007).

## Data Model Summary

The full schema is in `docs/da-brain/data-contract.md`. The human approved migration M-002.

| Entity | Owner Component | Key Fields | Relationships |
|--------|----------------|------------|--------------|
| interactions | da-brain | adds extraction_status | memories reference it through source_interaction_id |
| entities | da-brain | id, name, normalized_name, type | linked to memories and relations |
| memory_entities | da-brain | memory_id, entity_id | joins memories and entities |
| relations | da-brain | subject_entity_id, predicate, object_entity_id, source_memory_id | two entities and one memory |

## Component Interactions

```mermaid
flowchart LR
    CC[Claude Code] -->|hooks| H[da-brain-hook]
    CD[Claude Desktop] -->|stdio| M[da-brain-mcp]
    T[Terminal] --> CLI[da-brain CLI]
    H -->|HTTP on core.sock| C[da-brain-core]
    M -->|HTTP on core.sock| C
    CLI -->|HTTP on core.sock| C
    CLI -->|HTTPS| O[Claude API, Opus 5.5]
    C -->|extractor thread, HTTPS| K[Claude API, Haiku 5.5]
    C -->|SQL| D[(brain.db)]
    C -->|HTTPS, Entra ID| A[Azure OpenAI]
    C -->|security| KC[macOS Keychain]
    CLI -->|security| KC
```

## Test impact

| Cause | Test | Unit |
|-------|------|------|
| Backlog entry id 0000004 | `run-tests.sh`, `test-0000321-req-005-default-migration.sh`, `test-regression-pack.sh`, `regression/regression-manifest.json`. They use 0000004 as a pack fixture id, so this run does not affect them. | U4 |
| Backlog entry id 0000036 | `test-0000036-req-001-003-runner.sh`, `test-0000036-req-004-setup-ps1-*.ps1`, `test-0000036-req-005-windows-ci-job.sh`, helpers, `run-tests.sh`, `run-tests.ps1`. Pack feature ids, not this entry. Regression copy: `regression/test-0000036-req-001-003-runner.sh`. | U4 |
| Backlog entry id 0000032 | `test-0000032-req-001` to `req-005`, `test-0000025-req-004`, `test-0000196-req-003`, `helpers/anchor-conversions.txt`. Pack feature ids, not this entry. | U3 |
| Workflow job edit (`ravintio.yml` trigger, `da-brain.yml` lint step) | `test-0000319-req-002-ci-jobs.sh`, `test-0000317-req-001-003-004-rules-ignores-checks.sh`, `test-0000189-req-005-consumer-migration.sh`, `test-0000385-req-003-clean-clone.sh`, `test-0000394-req-002-pinned-actions.sh`, `test-0000397-req-003-ci-uses-source.sh`, `test-0000355-req-003-workflow-marker.sh`, `test-0000409-req-002-workflow-shards.sh` and 12 more that grep `ravintio.yml`. The `edited` type adds no job, so job lists stay. The pinned-actions suite needs any new action pinned to a SHA. | U3, U4 |
| Pack file edit (`ravintio-zero/version-files.txt`) | `test-0000493-req-004-handoff-text.sh`, a baseline failure. This repo has no `src/ravintio-zero/`, so no sibling edit applies. | U4 |
| Fixture-pinned line (`ravintio-zero/component.yml` in the shipped list) | `test-0000378-req-001-version-files.sh` pins the shipped list exactly, and `test-0000420-req-001-optional-version-files.sh` AC-3 requires the installed copy. Both pass on the base commit and fail after U4. `test-0000466-req-001-version-list-complete.sh` fails on the base commit and adds an `omitted` line. See Q-001. | U4 |
| New test file (non-suite, under `src/da-brain/tests/`) | `run-tests.sh` and `run-tests.ps1` run pack suites only. The da-brain tests run through `pytest` in `da-brain.yml`. | U1, U2, U4 to U8 |
| Regression copies | `regression/test-0000036-req-001-003-runner.sh`. No regression copy of `test-0000378`, `test-0000420`, or `test-0000466`. | U4 |

## Branch-point reads

Base branch `main` at `ebfec9f`.

| File | Commit read | Unit |
|------|-------------|------|
| `src/da-brain/da_brain/storage.py` | 006558e | U1 |
| `src/da-brain/da_brain/models.py` | 006558e | U1 |
| `src/da-brain/tests/test_storage.py` | 006558e | U1 |
| `src/da-brain/tests/test_upgrade.py` | new | U1 |
| `src/da-brain/da_brain/keys.py`, `src/da-brain/tests/test_keys.py` | new | U2 |
| `src/da-brain/pyproject.toml` | 006558e | U3 |
| `src/da-brain/uv.lock` | 006558e | U3 |
| `.gitignore` | 006558e | U3 |
| `.github/workflows/da-brain.yml` | 006558e | U3 |
| `ravintio-zero/version-files.txt` | d95d6c7 | U4 |
| `.github/workflows/ravintio.yml` | 72f9b8b | U4 |
| `src/da-brain/tests/test_pipeline_fixes.py` | new | U4 |
| `src/da-brain/da_brain/extractor.py`, `src/da-brain/tests/test_extractor.py`, `src/da-brain/tests/test_extraction_durability.py` | new | U5 |
| `src/da-brain/da_brain/writer.py` | 006558e | U5 |
| `src/da-brain/da_brain/journal.py` | 006558e | U5 |
| `src/da-brain/da_brain/search.py` | 006558e | U6 |
| `src/da-brain/da_brain/mcp_server.py` | 006558e | U6 |
| `src/da-brain/da_brain/client.py` | 006558e | U6 |
| `src/da-brain/tests/test_search_expand.py` | new | U6 |
| `src/da-brain/da_brain/core.py` | 006558e | U7 |
| `src/da-brain/da_brain/config.py` | 006558e | U7 |
| `src/da-brain/tests/test_core_v2.py` | new | U7 |
| `src/da-brain/da_brain/cli.py`, `src/da-brain/tests/test_cli.py` | new | U8 |
| `src/da-brain/component.yml` | 006558e | U9 |
| `src/da-brain/CLAUDE.md`, `src/da-brain/README.md` | 006558e | U9 |
| `docs/da-brain/` living docs | 006558e | U9 |

## Concurrency plan

Units: U1 storage, schema v2, and graph storage (REQ-007, REQ-003). U2 key provider (REQ-002). U3 dependencies, lint config, and CI step (REQ-005, ADR-0007). U4 pipeline fixes (REQ-006). U5 extractor, journal kind, and writer (REQ-001, REQ-002). U6 expanded search, client, and MCP parameters (REQ-003). U7 core wiring: extractor start, search parameters, and health counts (REQ-001, REQ-003, REQ-004). U8 CLI (REQ-004). U9 living docs and manifest.

| Unit | Depends on | Writes | Batch | Sequential reason | Shared resources |
|------|-----------|--------|-------|-------------------|------------------|
| U3 | none | `src/da-brain/pyproject.toml`, `src/da-brain/uv.lock`, `.gitignore`, `.github/workflows/da-brain.yml` | 1 | none | `src/da-brain/.venv` |
| U4 | none | `ravintio-zero/version-files.txt`, `.github/workflows/ravintio.yml`, `src/da-brain/tests/test_pipeline_fixes.py` | 1 | none | none |
| U1 | U3 | `src/da-brain/da_brain/storage.py`, `src/da-brain/da_brain/models.py`, `src/da-brain/tests/test_storage.py`, `src/da-brain/tests/test_upgrade.py` | 2 | none | none |
| U2 | U3 | `src/da-brain/da_brain/keys.py`, `src/da-brain/tests/test_keys.py` | 2 | none | none |
| U5 | U1, U2 | `src/da-brain/da_brain/extractor.py`, `src/da-brain/da_brain/writer.py`, `src/da-brain/da_brain/journal.py`, `src/da-brain/tests/test_extractor.py`, `src/da-brain/tests/test_extraction_durability.py` | 3 | none | none |
| U6 | U1 | `src/da-brain/da_brain/search.py`, `src/da-brain/da_brain/mcp_server.py`, `src/da-brain/da_brain/client.py`, `src/da-brain/tests/test_search_expand.py` | 3 | none | none |
| U7 | U5, U6 | `src/da-brain/da_brain/core.py`, `src/da-brain/da_brain/config.py`, `src/da-brain/tests/test_core_v2.py` | 4 | none | none |
| U8 | U2, U6 | `src/da-brain/da_brain/cli.py`, `src/da-brain/tests/test_cli.py` | 4 | none | none |
| U9 | U7, U8 | `docs/da-brain/run-guide.md`, `docs/da-brain/interface-contract.md`, `docs/da-brain/c4-architecture.md`, `docs/da-brain/README.md`, `docs/da-brain/purpose.md`, `docs/da-brain/scope.md`, `docs/da-brain/risk.md`, `docs/da-brain/dependencies.md`, `docs/da-brain/quirks.md`, `docs/da-brain/test-coverage.md`, `docs/da-brain/tech-debt.md`, `docs/da-brain/chat-instructions.md`, `src/da-brain/CLAUDE.md`, `src/da-brain/README.md`, `src/da-brain/component.yml` | 5 | The docs describe the finished code, so this unit waits for every code unit | none |

U3 declares the `da-brain` console script as `da_brain.cli:main`. U8 writes that module.

## Assumptions

| ID | Assumption | Impact if Wrong |
|----|-----------|----------------|
| A-001 | The human links a Console organisation to the Max plan and stores its key in the Keychain under service `da-brain` and account `anthropic` | Extraction stays paused. Logging and search still work. |
| A-002 | `claude-haiku-5-5` accepts `output_config.format` | Use a strict tool with `tool_choice` `auto` (ADR-0008) |
| A-003 | The `security` command exists on the Mac and returns without a prompt | The environment fallback applies |
| A-004 | A credit error arrives as 402 `billing_error`, a spend-limit 429, or a 400 that says the credit balance is too low | A new error shape marks interactions `failed`. R-016 covers it. |

## Open Questions

| ID | Question | Blocking |
|----|----------|----------|
| Q-001 | Removing `ravintio-zero/component.yml` from `version-files.txt` makes `test-0000378-req-001-version-files.sh` and `test-0000420-req-001-optional-version-files.sh` fail. Both pass on the base commit and pin the pack's shipped list. May P3 treat them as expected failures of REQ-006? | U4 and P3 |
