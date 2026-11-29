---
title: "Feature Brief - da-brain memory capture"
summary: "Release 2 of da-brain: a Haiku memory extractor, an entity graph, a CLI wrapper, lint, and two pipeline fixes."
status: "approved"
version: "0.2.0"
---
# Feature Brief - da-brain memory capture

**Feature ID:** 0000037-da-brain-memory-capture

> Built by the orchestrator from backlog entries 0000004, 0000036, and 0000032, and the human's request to re-run PR checks on edits. The human picked the scope on 2026-11-29.

## Business Goal

Release 1 stores whole interactions, but nothing turns them into short memories. Release 2 extracts facts, preferences, projects, and decisions from every interaction. It links them through shared entities, and adds a command-line way to ask Claude with the brain's context. It also fixes two pipeline problems from release 1.

## Features

| Feature | User Stories | Priority | Wave |
|---------|-------------|----------|------|
| Memory extractor | As a Claude user, my interactions turn into memories without my asking, so that the brain learns from every session | must-have | 1 |
| Credit safety | As the human, extraction stops when the Max API credit runs out and never costs more, so that I pay nothing extra | must-have | 1 |
| Entity graph | As a Claude user, Claude finds memories linked through shared people, projects, and tools, so that related context surfaces | must-have | 1 |
| CLI wrapper | As the human, I ask a question from the terminal and get an answer that uses my brain, so that I can use it outside Claude apps | should-have | 1 |
| Python lint | As the human, lint runs in development and CI, so that style defects never reach validation | should-have | 1 |
| Pipeline fixes | As the human, the version check ignores the vendored pack, and editing a PR description re-runs its checks | must-have | 1 |

## Target Architecture

### Components

| Component | Type | New or Existing | Responsibility |
|-----------|------|-----------------|---------------|
| da-brain | component-pack | existing | Adds the extractor, the entity graph, and the CLI to the core service |

### Data Ownership

| Data Store | Owner Component | Shared With |
|------------|----------------|-------------|
| `brain.db`, including the new graph tables | da-brain core service | none |

### Integration Points

| From | To | Method | Contract |
|------|-----|--------|----------|
| da-brain core | Claude API (`claude-haiku-5-5`) | HTTPS, Anthropic SDK | Structured extraction of memories, entities, and relations |
| da-brain CLI | Claude API (`claude-opus-5-5`) | HTTPS, Anthropic SDK | Answer a question with retrieved context |
| da-brain core and CLI | macOS Keychain | `security find-generic-password` | Read the API key |

## Stack

| Concern | Decision |
|---------|----------|
| Language | Python 3.12 or later, unchanged |
| New libraries | `anthropic` (runtime), `ruff` (dev) |
| Extractor model | `claude-haiku-5-5`, every logged interaction, in the background |
| CLI model | `claude-opus-5-5`, chosen by the human |
| API key | macOS Keychain through the `security` command, fallback `ANTHROPIC_API_KEY`. Never in a file or a log. |
| Billing | The Console organisation linked to the Claude Max plan. Auto-reload off. No purchased credits. |
| Build target | local |

## Scope Boundaries

### In Scope
- Background extractor with deduplication, entity and relation extraction, and credit-exhaustion pause.
- Graph tables and a `search_brain` option that expands through shared entities, up to 3 hops.
- CLI `da-brain ask` and `da-brain status`.
- `ruff` in the dev dependencies, a project config, and a CI step.
- Remove `ravintio-zero/component.yml` from `ravintio-zero/version-files.txt`. The pack version stays 0.152.0.
- Add `edited` to the `pull_request` types in `.github/workflows/ravintio.yml`.
- Schema migration from version 1 to version 2, additive only.

### Out of Scope
- Medium security findings (entries 0000026 to 0000028).
- Remote brain (entry 0000006) and backup (entry 0000012).
- Updating or deleting memories (entry 0000022).

### Deferred
- Latency target, as in release 1.

## Non-Functional Requirements

| NFR | Target | Measurement |
|-----|--------|-------------|
| Cost | No spend beyond the Max API credit | Auto-reload off. The extractor pauses on a credit error. A test simulates the error. |
| Durability | Logging never waits for extraction, and no interaction is lost when extraction fails | Tests with a failing and a paused extractor |
| Security | The API key never reaches a file, a log, or a test | Log sentinel test and review |

## Acceptance Criteria

- [ ] AC-1: A logged interaction triggers one background extraction. Novel memories store with `source_interaction_id`, a category, and a vault file.
- [ ] AC-2: A candidate memory with cosine similarity of 0.92 or more to a stored memory never stores.
- [ ] AC-3: With no key, or on a credit error, the interaction stays stored and its extraction stays pending. Extraction resumes when a key works, at most once an hour.
- [ ] AC-4: The key comes from the Keychain, or else the environment. No log line holds the key.
- [ ] AC-5: Entities and relations store with normalised names, linked to their memories.
- [ ] AC-6: `search_brain` with `expand` true finds a memory two hops away through shared entities.
- [ ] AC-7: `da-brain ask` retrieves context, asks Opus 5.5, prints the answer, and logs the pair tagged `cli`.
- [ ] AC-8: `da-brain ask` reports a refusal, a missing key, or a credit error clearly, with a non-zero exit code.
- [ ] AC-9: `version-files.mjs check` passes, and `ravintio-zero/component.yml` still holds 0.152.0.
- [ ] AC-10: `.github/workflows/ravintio.yml` triggers on `edited` pull requests.
- [ ] AC-11: `ruff check` passes locally and runs in the da-brain CI workflow.
- [ ] AC-12: A version 0.1.0 brain upgrades to schema version 2 with every existing row intact.
