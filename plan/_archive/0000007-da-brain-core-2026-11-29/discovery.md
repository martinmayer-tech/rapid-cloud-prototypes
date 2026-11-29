---
title: "Discovery - 0000007-da-brain-core"
summary: "Raw discovery-pass findings: what the orchestrator knew before coaching began."
---
# Discovery - 0000007-da-brain-core

> Created at the start of discovery (P0), before the first coaching question, in every adoption mode.
> Raw findings only. Decisions belong in `design.md`, the Q&A audit trail in `build-log.md`.
> Unreadable signal: say so, and coaching proceeds.

## Header (all modes)

| Field | Value |
|-------|-------|
| Adoption mode detected | `greenfield` |
| Detection signal | `No plan/_archive/, no docs/about.md, no source in src/, no ravintio-overrides/` |
| Git pre-flight | `Branch ccr-b64a82d8-xkm91c (session-mandated). main exists at 1f26ba3. PR #1 to main is open.` |
| Skills inbox | `empty` |
| Track | `full` |

## Mode Findings

### Greenfield

- Repo instructions (`ravintio-overrides/instructions/`): None. The folder does not exist.
- Version baseline: `0.1.0`
- Product id: `rapid-cloud-prototypes`, agreed by the human. `product.yml` is not yet written.
- Release size: `releaseSize` is absent, so the budget is `medium`, 8 points.
- Release fill: entries 0000002 (S, 1 point), 0000003 (L, 4 points), and 0000005 (M, 2 points). Total 7 points.

## Backlog

| Entry | Title | Decision |
|-------|-------|----------|
| 0000002 | Prototype repo scaffold | pull-in |
| 0000003 | da-brain storage and MCP core | pull-in |
| 0000005 | da-brain Claude integration | pull-in |
| 0000004 | da-brain memory extractor | leave, release 2 |
| 0000006 | da-brain remote brain | leave, release 3 |
| 0000012 | da-brain backup and restore | leave, future initiative |

## Carried-over chart decisions

The blocked initiative 0000001 holds `## Decisions` rows for steps 1, 2, and 4. They are inputs to coaching, not confirmed design.

## Environment

- The container has Python 3.13 and `uv`. PyPI is reachable.
- The network policy blocks `huggingface.co`, so the real `fastembed` model cannot download here.
- `api.anthropic.com` is reachable. No API key is present.
- The container has the Docker CLI, but no daemon runs.
- The `gh` CLI has no valid token. GitHub works through the MCP tools.
- The container has `claude` CLI 2.1.332, logged in. A `claude -p` probe passed on 2026-11-27.

## Past retrospectives

none. `plan/retrospectives/` does not exist.

## Baseline

The clean-clone pack suite reports pack self-test failures, for example `req-016` and `REQ-001 AC-4`. `plan/current/baseline-failures.md` records them.
