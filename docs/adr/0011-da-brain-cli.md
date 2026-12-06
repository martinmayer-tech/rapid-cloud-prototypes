---
title: "ADR 0011: da-brain CLI on Opus 5.5"
summary: "A da-brain command answers questions with brain context on claude-opus-5-5 and reports extraction status."
status: "accepted"
component: "da-brain"
version: "0.2.0"
---
# ADR-0011 - da-brain CLI on Opus 5.5

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Component:** da-brain
**File:** `docs/adr/0011-da-brain-cli.md`
**Date:** 2026-11-29

## Context

US-004 asks for a terminal way to ask Claude with the brain's context, outside Claude apps. The human chose `claude-opus-5-5` and kept server-side refusal fallbacks on at the P0 gate.

## Decision

- Add a console script `da-brain` with `ask` and `status`. It talks to the core through the release 1 `CoreClient`, never to `brain.db`.
- `ask` retrieves the top 5 results with `expand` true. It labels them as stored data, not instructions.
- The request uses adaptive thinking, effort `medium`, streaming with the final message, and `fallbacks` `"default"` under beta `server-side-fallback-2026-07-01`.
- `ask` logs the question and answer through `POST /v1/interactions`, tagged `cli`, so the extractor learns from it.
- Distinct exit codes name each failure: 2 for no key, 3 for credit, 4 for refusal, 5 for no core.
- `GET /v1/health` gains an `extraction` object with counts by status, so `status` needs no new route.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| Read `brain.db` directly | No core needed | A second reader of owned data, and no search logic | ADR-0002 |
| A new `/v1/status` route | Clear name | One more route to version | `/v1/health` already reports state |
| Fallbacks off | Fewer moving parts | A refusal ends the answer | The human kept them on |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | New CLI module and entry point, and a health field |

## Consequences

**Positive:**
- The brain works from any terminal.
- CLI answers feed the brain like any other interaction.

**Negative:**
- Each `ask` spends Opus credit, about 40 times the Haiku rate per token.

**Risks:**
- A fallback answer comes from another model. The CLI prints which model answered.

## Related ADRs

- ADR-0002 - depends-on
- ADR-0009 - depends-on
- ADR-0010 - depends-on
