---
title: "Build Report - 0000007-da-brain-core"
summary: "Build assessment for the da-brain core run, from the archived build log."
---
# Build Report - 0000007-da-brain-core

**Run speed:** standard
**Run mode:** autonomous, changed from gated by the human at P0

## Phases

| Phase | Wall clock (minutes) | Agents | Tier | Parallel batches |
|-------|----------------------|--------|------|------------------|
| P0 Discovery | 2084 | 0 | primary | 0 |
| P1 Plan | 6 | 0 | primary | 3 |
| P2 Implement | 32 | 9 | primary (sonnet) | 3 |
| P3 Validate and Accept | 1114 | 2 | primary (sonnet) | 1 |
| P4 Ship | 0 at Step 3, before the archive | 0 | primary | 0 |

P0 and P3 wall clocks include long waits for the human between sessions. P0 held the initiative chart, the switch to single releases, and the design coaching. P3 waited overnight on one stop.

## Parallelism

- P1 wrote the requirement files, the scope set, and the ADRs as parallel tool calls, with no subagents.
- P2 ran batches 2 and 3 as three agents each. Batch 4 ran U8 then U9 in sequence, because U9 calls the client that U8 writes. U11 ran beside U9.
- P3 ran the security review and the docs edit pass as two agents, beside the clean-clone pack suite.

## Self-corrections

| Cycle | Check | Avoidable |
|-------|-------|-----------|
| P3 cycle 1 | Lint, 12 findings | Yes. The stack declared no linter, so P2 never ran one. |
| P3 cycle 2 | Search text in the MCP adapter's stderr | Yes. No test covered log output from libraries. |
| P3 cycle 3 | Fallback log line and safe core start | Yes. The risk register promised the log line, and no test covered it. |
| P3 cycle 4 | Pack wording suite on the `framework` key | Partly. The pack template itself uses the banned word. |

## Improvement suggestions

- P0: write the design questions as one batch where the answers do not depend on each other. Coaching took many single questions across two days.
- P1: trace each risk mitigation to a test (entry 0000033), and declare a linter for Python stacks (entry 0000032).
- P2: run the pack suite once after any new repo-root file, such as `product.yml`.
- P3: none beyond the P1 and P2 items.
- P4: check 10 of `build-log-check.mjs` misreads the P1 manifest (entry 0000034).

## Postmortems

- `plan/postmortems/2026-11-29-pack-handoff-suite-product-yml.md`
- `plan/postmortems/2026-11-29-p3-rework-lint-and-log-hygiene.md`
- `plan/postmortems/2026-11-29-build-log-check-p1-manifest.md`

## Inherited failures

The pack suite fails 78 suites on the base commit. `baseline-failures.md` in this folder lists each one. All come from the vendored pack, not from da-brain.

- One addition: `test-0000493-req-004-handoff-text.sh`, accepted by the human on 2026-11-29 and filed upstream as entry 0000031.
- Offer: one backlog entry per inherited suite. Most are pack self-tests that need the pack's source tree or `pwsh`, so a single upstream report covers them better.

## Build log check

`build-log-check.mjs` reports one finding: check 10 sees a late P2 start. The human accepted it as a false positive on 2026-11-29 (entry 0000034).

## Workflow governance

| Metric | Value | Threshold | Result |
|--------|-------|-----------|--------|
| Rework loops per requirement (highest) | 3 (REQ-004) | 2 | breach |
| `Blocked:` stops | 2 | 1 | breach |
| Mid-pipeline design changes | 0 | 1 | ok |
| Human corrections at gates | 0 | 2 | ok |
| Longest CI run (seconds) | 0 | 420 | ok |

Breaches: 2. The gate reports and does not block. Counts come from marker lines only.

## Dispatch by class and tier

| Class | Tier | Units | Rework |
|-------|------|-------|--------|
| code | inline | 4 | 0 |
| code | primary | 7 | 0 |
| config | primary | 1 | 0 |
| content | inline | 1 | 0 |
| docs | primary | 1 | 0 |
| unclassified | unclassified | 0 | 5 |

## Retrospective

Retrospective: plan/retrospectives/0000007-da-brain-core-2026-11-29.md
