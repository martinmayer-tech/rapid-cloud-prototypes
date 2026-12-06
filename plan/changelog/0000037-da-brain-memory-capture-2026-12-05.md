---
title: "Iteration Log - 0000037-da-brain-memory-capture"
summary: "Change record for da-brain 0.2.0: background extraction, entity graph, CLI, lint, and two pipeline fixes."
status: "active"
version: "0.2.0"
---
# Changelog (0000037-da-brain-memory-capture, 05 DEC 2026)

**Feature:** da-brain memory capture
**Version:** 0.2.0
**Date:** 2026-12-05
**PR:** #3, https://github.com/martinmayer-tech/rapid-cloud-prototypes/pull/3
**Wave:** not waved

## What changed

- REQ-001: a background extractor thread in the core takes `pending` interactions, oldest first. It calls `claude-haiku-5-5` with structured output, drops duplicates at cosine 0.92, and journals one `extraction` entry per interaction. Each memory lands once.
- REQ-002: a key provider reads the API key from the macOS Keychain, then from `ANTHROPIC_API_KEY`. With no key, a bad key, or a credit error, extraction pauses and retries at most once an hour. Storage and search keep working.
- REQ-003: entities, memory links, and relations live in `brain.db`. `GET /v1/search` and the MCP tool `search_brain` take `expand` and `hops` (1 to 3). Results carry `hops` and `via`.
- REQ-004: a `da-brain` command has `ask` and `status`. `ask` answers on `claude-opus-5-5` with brain context and logs the pair tagged `cli`. `status` shows extraction counts from `GET /v1/health`.
- REQ-005: `ruff` joins the dev group and runs in `.github/workflows/da-brain.yml` before `pytest`.
- REQ-006: pipeline fixes, described below.
- REQ-007: the core backs up a release 1 brain to `brain.db.v1.bak` and upgrades it to schema version 2. Existing interactions get status `pending`.
- S-015 mitigation (4280202): every search result carries `origin` (`saved`, `extracted`, or `logged`). Recent context leaves out extracted preferences and decisions. `search_brain` prefixes memory snippets with `(extracted, unverified) ` or `(saved) `, and `brain://recent-context` lines carry the same label. The CLI header shows `origin`, and its system prompt says extracted, unverified items do not count as confirmed instructions. `tests/test_origin.py` adds 5 tests, for 457 in all.
- Living docs: component registry, dependency graph, architecture overview, decisions index, and API index describe the release 2 system. ADR-0007 to ADR-0011 are in the decisions index with status proposed.
- Data flow change: each interaction now also goes to the Claude API for extraction. The run guide states this.

## Pipeline fixes (REQ-006)

- `ravintio-zero/version-files.txt` no longer lists `ravintio-zero/component.yml`. The vendored pack keeps its own version `0.152.0`, so the product version check ignores it.
- The `pull_request` trigger in `.github/workflows/ravintio.yml` now lists `edited` beside `opened`, `synchronize`, `reopened`, and `closed`. The `closed` type existed before this change. PR checks now re-run when a description changes.
- Pack source: the pack source needs the same `version-files.txt` fix. R-017 records the risk that a setup refresh restores the line in a downstream repo. The pack source repository should adopt the fix so a refresh stops restoring it.
- Expected failures: removing the line makes two pack suites fail that pass on the base commit. They are `test-0000378-req-001-version-files.sh` and `test-0000420-req-001-optional-version-files.sh`. The human accepted both in Q-001 (2026-12-05), and `plan/_archive/0000037-da-brain-memory-capture-2026-12-05/baseline-failures.md` lists them. Risk R-023 tracks the acceptance.

## Why

Release 1 stores whole interactions, but nothing turns them into memories, links them, or answers from them outside Claude apps. Release 2 closes that gap at no spend beyond the Max API credit. Release 3 (0000006) reuses the extractor and the graph.

## Iteration Steps Completed

| Phase | Status | Gate Result | Notes |
|-------|--------|-------------|-------|
| P0 - Discovery | pass | Design confirmed: yes | One scope batch and two confirmations |
| P1 - Plan | pass | All artifacts produced: yes | 5 ADRs, 7 requirements, Q-001 resolved |
| P2 - Implement | pending | Implementation complete: pending | Deviations recorded below |
| P3 - Validate and Accept | pending | CI clean and accepted: pending | pending |
| P4 - Ship | pending | Archived and PR raised: pending | |

## Requirement Changes During Run

| Change | Phase Active | Classification | Action Taken |
|--------|-------------|----------------|-------------|
| Upgrade step became US-007 and REQ-007, from AC-12 and the first-run path | P1 | additive | Added the requirement and its tests |
| Re-extraction of a `failed` interaction went out of scope | P1 | cosmetic | Recorded in scope |

## Deviations

- Deviation (P1): backlog entry 0000036 left the backlog at P0, so REQ-006 routes the pack fix note to this changelog.
- Deviation (P1): `da-brain status` reads counts from `GET /v1/health` (ADR-0011). The design named no route.
- Departure (P2): units U3 and U4 ran inline. Each is a config edit with one check.
- Departure (P2): each code unit ran as one TDD track subagent. One fresh-context reviewer per batch ran the improvement loop.
- Departure (P2): U8 started during batch 3. U2 and U6 had finished, and U8 shares no write target with U5.
- Deviation (U3): U3 also wrapped two long lines in `tests/test_client.py` for ruff and added `tests/test_lint.py`. The execution plan lists both. Locked versions are `anthropic` 2.17.0 and `ruff` 0.17.6.
- Deviation (U2): `is_credit_error` treats any 402, and a 429 with a spend-limit `error_code`, as a credit error. The SDK returns the 402 `linked_organization_spend_limit_reached` for a Max-linked organisation. REQ-002 and ADR-0009 match.
- Deviation (U1): U1 updated four release 1 storage tests that assumed schema version 1. The backup goes through a `.v1.bak.partial` file.
- Deviation (U8): argparse usage errors exit 1, so they never collide with exit 2 for a missing key. An answer with no text exits 1. The CLI prints the answering model, so a fallback answer is visible.
- Deviation (U5): the request sends `anthropic.transform_schema(SCHEMA)`, which moves `maxItems` and number bounds into descriptions. Pydantic checks the bounds, and the extractor keeps 10 memories at most. The first `run_once` resumes paused rows after a restart. A quarantined extraction entry never triggers a second call.
- Deviation (batch 3 review): a 401 or 403 now pauses the queue like a missing key, instead of failing each interaction. REQ-001 and ADR-0009 match.
- Rework (REQ-001): a plain 429 or a 408 after the SDK retries marked the interaction `failed` for good. Both now leave it `pending`. REQ-001 and ADR-0008 match.
- Deviation (P3, S-015): the security review rated S-015 High, so 4280202 added `origin` to the search results and the recent context rule. REQ-003 and R-022 match. The MCP adapter adds the snippet prefix, and `GET /v1/search` stays unprefixed.
- Rework (REQ-009): the release 1 health test expected the old body. It now expects the `extraction` counts.

## Self-Correct Log

| Cycle | Unit | Finding | Fix |
|-------|------|---------|-----|
| Batch 2 improve | U2 | A key value ending in a newline put the key into an SDK header error and its traceback | The provider strips `ANTHROPIC_API_KEY` and reads `exc.error_code` directly |
| Batch 2 improve | U1 | Expansion through a hub entity grew as N to the power of hops. It took 11.3 s for 150 memories at 3 hops, under the storage lock. | Expansion walks breadth-first with a visited set, one query per hop. The hub test now runs under 1 s. |
| Batch 3 improve | U5, U6, U8 | The reviewer found two prompt-injection gaps and three extraction loss paths | One agent applied four fix commits: 66a5edf, 20a8f6c, 3fa8b5f, bcc15f1 |

## Quirks

- The CLI keeps `argparse`, which is on the Python avoid list, because `typer` is not an approved dependency. `docs/da-brain/quirks.md` records it.

## Backlog entries filed

- 0000042 (`plan/backlog/0000042-da-brain-expansion-room/`): expansion gets no room when direct hits fill the limit. A working embedder returns `limit` direct hits, so `da-brain ask` rarely sees a linked memory. Found by the batch 3 reviewer.
- 0000045 (`plan/backlog/0000045-da-brain-split-storage/`): `storage.py` holds 684 lines, over the 300-line guideline. The build log recorded 674 lines at U1, and the file has grown since.
- 0000046 (`plan/backlog/0000046-da-brain-re-extract-failed/`): re-extraction of a `failed` interaction, which the release 2 scope leaves out.

## Recommended Improvements

- Decide the expansion-room approach in 0000042 before release 3 relies on expanded search.
- Split `storage.py` (0000045) before the next feature adds tables.
- Adopt the `version-files.txt` fix in the pack source, so a setup refresh stops restoring the line.
- Accept ADR-0007 to ADR-0011. They stay `proposed` until the human accepts them.

## Validation results

- da-brain tests: 456 passed, 1 skipped. The skipped test needs real Azure settings.
- Lint: `ruff check` passes, and CI runs it before the tests.
- Pack suite in a clean clone: 78 inherited failures. The 2 new failures are the REQ-006 expected failures the human accepted in Q-001.
- Verification by execution: 17 of 17 acceptance criteria verified. Live Haiku and Opus calls are not verifiable without a key.
- Security review: overall medium. Origin labels mitigate S-015 (high). 2 medium and 7 low findings stay open.
- Dependency audit: not run. The session permission check refused `pip-audit`.

## Skipped phases

None
