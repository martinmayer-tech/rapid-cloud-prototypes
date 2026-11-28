---
title: "ADR 0006: prototype repo layout"
summary: "Each prototype keeps code in src/{id}/ and docs in docs/{id}/, with migration proposals in docs/{id}/migrations/."
status: "proposed"
component: "da-brain"
version: "0.1.0"
---
# ADR-0006 - prototype repo layout

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Component:** da-brain
**File:** `docs/adr/0006-prototype-repo-layout.md`
**Date:** 2026-11-28

## Context

The repo holds many rapid prototypes. The pack's default puts component docs in `src/{id}/docs/`. The human chose `docs/{id}/` on 2026-11-27, so docs sit together at the top level. The `gate-write` hook always allows writes to `docs/`.

## Decision

- Code and `component.yml` live in `src/{id}/`.
- Docs live in `docs/{id}/`, including the data contract at `docs/{id}/data-contract.md`.
- Migration proposals live in `docs/{id}/migrations/`, in place of `src/{id}/docs/migrations/`.
- `ravintio-overrides/instructions/prototype-layout.md` states the layout for every run.
- ADRs stay repo-wide in `docs/adr/`.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| `src/{id}/docs/` | The pack default. Each prototype is one folder. | Docs spread across `src/` | The human chose `docs/{id}/` |
| Both, with a landing page in `docs/{id}/` | Both views | Two places to keep in step | More upkeep for no gain |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Its docs and data contract live in `docs/da-brain/` |

## Consequences

**Positive:**
- All prototype docs sit in one tree.

**Negative:**
- Hard Limit 3 in the root `CLAUDE.md` names `src/{component-id}/docs/migrations/`. The repo layout instruction overrides it.

**Risks:**
- A pack script may expect the default path. A run that finds one follows the repo instruction and files a backlog entry.

## Related ADRs

- None

## Supersedes

- None

## Superseded By

- None
