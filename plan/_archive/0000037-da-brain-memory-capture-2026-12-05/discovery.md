---
title: "Discovery - 0000037-da-brain-memory-capture"
summary: "Raw discovery-pass findings: what the orchestrator knew before coaching began."
---
# Discovery - 0000037-da-brain-memory-capture

## Header (all modes)

| Field | Value |
|-------|-------|
| Adoption mode detected | `standard-iterative` |
| Detection signal | `plan/_archive/0000007-da-brain-core-2026-11-29/ exists, and docs/about.md exists` |
| Git pre-flight | `Branch ccr-b64a82d8-xkm91c (session-mandated). Its tree matches main at ebfec9f, tag v0.1.0.` |
| Skills inbox | `empty` |
| Track | `full` |

## Mode Findings

### Standard Iterative

- Current version (`docs/about.md`): `0.1.0`
- Prior features (`plan/_archive/`): 0000007-da-brain-core, 2026-11-29, da-brain release 1.
- Constraining ADRs: 0001 stack, 0002 data ownership, 0003 core API and write queue, 0004 Azure OpenAI embeddings, 0005 hybrid search, 0006 prototype layout. All accepted.
- Component and data ownership (`docs/component-registry.md`): one component, da-brain. Its core service alone writes `brain.db`, the journal, and the vault.
- Release size: `releaseSize` is absent, so the budget is medium, 8 points.

## Backlog

| Entry | Title | Size | Recommendation |
|-------|-------|------|----------------|
| 0000004 | Memory extractor, entity graph, CLI wrapper | M + M + M, 6 points | pull-in |
| 0000036 | Version file list holds the pack manifest | S, 1 point | pull-in |
| none | Add `edited` to the PR triggers in `ravintio.yml` (human request) | S, 1 point | pull-in |
| 0000032 | Python lint in the stack | S, 1 point | leave, over budget |
| 0000026, 0000027, 0000028 | Medium security findings | S to M each | leave, own release |
| 0000006 | Remote brain | L | leave, release 3 |
| others | See `plan/backlog/index.md` | | leave |

## Environment

- The container has Python 3.13, `uv`, `node`, and the `claude` CLI. PyPI is reachable.
- No `ANTHROPIC_API_KEY` is present. Tests stub the Claude call.
- `gh` has no valid token. GitHub works through the MCP tools. The repo is public, so Actions runs on standard runners.

## Past retrospectives

- `plan/retrospectives/0000007-da-brain-core-2026-11-29.md`. Keep: interface stubs before parallel units, and verification by running the software. Change: batch independent P0 decisions (0000035), declare a Python linter (0000032), trace risk mitigations to tests (0000033).

## Baseline

The clean-clone pack suite started at P0. `plan/current/baseline-failures.md` records it when the run ends.
