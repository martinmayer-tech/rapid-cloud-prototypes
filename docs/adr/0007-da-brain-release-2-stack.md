---
title: "ADR 0007: da-brain release 2 stack additions"
summary: "da-brain adds the anthropic SDK at runtime and ruff in development. The rest of the ADR-0001 stack stays."
status: "accepted"
component: "da-brain"
version: "0.2.0"
---
# ADR-0007 - da-brain release 2 stack additions

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Component:** da-brain
**File:** `docs/adr/0007-da-brain-release-2-stack.md`
**Date:** 2026-11-29

## Context

ADR-0001 fixed the release 1 stack. Release 2 calls the Claude API from the core and from a new CLI, and adds lint. The design lists `anthropic` and `ruff` as the only new dependencies, and the human approved both on 2026-11-29.

## Decision

- Add `anthropic` to the runtime dependencies, pinned with `~=` to the newest release at P2.
- Add `ruff` to the `dev` dependency group, pinned with `~=`.
- Call Claude through the official SDK only. No raw HTTP and no other provider shim.
- Use `claude-haiku-5-5` for extraction and `claude-opus-5-5` for the CLI, as the human chose.
- Keep Python 3.12 or later, `uv`, Starlette, SQLite, `sqlite-vec`, `pytest`, and GitHub Actions unchanged.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| Raw HTTP through `httpx2` | No new dependency | Re-implements retries, typed errors, and streaming | The SDK gives typed errors that REQ-002 needs |
| `flake8` and `black` | Familiar | Two tools and slower | `ruff` covers both in one tool |
| No lint | Nothing to add | Style defects reach P3, as in release 1 | Entry 0000032 asks for lint |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Two new dependencies, a lint config, and a CI step |

## Consequences

**Positive:**
- Typed errors (`APIStatusError.type`) make credit detection exact.
- One lint tool runs in seconds locally and in CI.

**Negative:**
- The SDK adds a transitive dependency set that the lock file must track.

**Risks:**
- A later SDK major version changes the error classes. The `~=` pin holds the minor line.

## Related ADRs

- ADR-0001 - extends
