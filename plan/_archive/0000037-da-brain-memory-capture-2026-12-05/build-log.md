---
title: "Build Log - 0000037-da-brain-memory-capture"
summary: "Working record of the pipeline run, maintained by the orchestrator."
---
# Build Log - 0000037-da-brain-memory-capture

> Created at discovery (P0). Appended by the orchestrator at each phase boundary. Survives session changes.

## Header

| Field | Value |
|-------|-------|
| Feature ID | `0000037-da-brain-memory-capture` |
| Pipeline start | `2026-11-29T19:34:57Z` |
| Tool | `Claude Code (cloud session)` |
| Primary model | `claude-opus-5-5` |
| Cheaper model | `claude-haiku-5-5` |
| Run speed | `standard` |

---

## Phase Log

### P0: Discovery

| Field | Value |
|-------|-------|
| Start | `2026-11-29T19:34:57Z` |
| End | `2026-11-29T21:36:37Z` |
| Wall clock | `121` |
| Model tier | primary |
| Skills loaded | ravintio-orchestrator |
| Agents spawned | `0` |
| MCP calls | `0` |
| Parallel task batches | `0` |
| Notes | `Release 2 of da-brain` |

- Context reset: skipped. The human asked to start release 2 at once in this session.
- Pre-flight: branch `ccr-b64a82d8-xkm91c`, required by the cloud session. Its tree matches `main` at `ebfec9f` (v0.1.0).
- Baseline run: started `2026-11-29T19:34:39Z` on a clean clone. Output saved outside the repo.
- Migration 0007: not applicable. Migration 0009: not applicable, because ADRs already live in `docs/adr/` and this repo is not the pack source. Ledger row added.
- Adoption mode: Standard Iterative. Signal: `plan/_archive/` holds 0000007 and `docs/about.md` exists. Assumed as the only signal.
- Version: last known 0.1.0 from `docs/about.md` and `product.yml`. Default bump minor, so 0.2.0.
- Repo instructions: `ravintio-overrides/instructions/prototype-layout.md`.
- Retrospective input: `plan/retrospectives/0000007-da-brain-core-2026-11-29.md`. Keep interface stubs first and verification by running. Change: batch independent P0 questions (0000035), declare a linter (0000032), trace risk mitigations to tests (0000033).
- Skills inbox: empty.
- P0 exchange (scope and decisions, one batch): Q: Scope, extractor trigger, key storage, CLI model? / A: Extractor, graph, CLI, both fixes, and ruff lint (0000032). About 9 points, over the 8-point budget. Extractor on every interaction. Key in the macOS Keychain. CLI on Claude Opus 5.5 (2026-11-29T19:38:03Z).
- Backlog pickup: pulled in 0000004, 0000036, and 0000032, and the human's request for `edited` PR triggers. New dependencies approved by the human: `anthropic`, `ruff` (2026-11-29T19:38:03Z).
- P0 exchange (acceptance criteria): Q: Do AC-1 to AC-12 hold? / A: Agree to all 12 (2026-11-29T19:53:36Z).
- P0 exchange (schema): Q: Approve schema v2, additive? / A: Approve. Proposal status set to approved (2026-11-29T19:53:36Z).
- Scope Lock (happy path): Claude logs a turn, Haiku extracts in the background, expanded search finds linked memories, and the CLI answers with context. [source: draft-accepted]
- Scope Lock (first-run path): the core backs up a 0.1.0 brain, upgrades it to schema 2, and marks old interactions pending. [source: draft-accepted]
- Scope Lock (error path): with no key or no credit, extraction pauses, storage and search work, it retries hourly, and the CLI exits non-zero. [source: draft-accepted]
- Scope Lock (cross-session continuity): pending status drives extraction after a crash, and memories go through the journal, so each lands once. [source: draft-accepted]
- Scope Lock complete. All four scenario paths captured.
- Run mode: autonomous (2026-11-29T19:53:36Z)
- Run speed: standard (2026-11-29T19:53:36Z)
- Design confirmed by the human: "Yes, I agree" (2026-11-29T21:36:37Z). Server-side refusal fallbacks stay on for the CLI.
- Complete: P0 (2026-11-29T21:36:37Z)

### P1: Plan

| Field | Value |
|-------|-------|
| Start | `2026-11-29T21:36:37Z` |
| End | `2026-11-29T21:45:01Z` |
| Wall clock | `8` |
| Model tier | primary |
| Skills loaded | ravintio-plan, claude-api |
| Agents spawned | `0` |
| MCP calls | `0` |
| Parallel task batches | `0` |
| Notes | `Q-001 open on the version-files pack suites` |
- Baseline recorded: plan/current/baseline-failures.md from the clean-clone run started at P0 (2026-11-29T21:36:46Z).
- Pause point: the human asked to clear context after P0. P1 has an open block and no artefacts yet. Resume continues P1 in autonomous mode (2026-11-29T21:36:46Z).
- Resume: the agent resumed P1 after the context clear. Migrations 0007 and 0009 stay not applicable.
- Artefacts: story map, REQ-001 to REQ-007, scope, risk register, glossary, ADR-0007 to ADR-0011, OpenAPI 0.2.0, cost model, operational model, data contract M-002, and manifest updates.
- Story map gap: the upgrade step became US-007 and REQ-007. Re-extraction of a `failed` interaction went out of scope.
- Deviation: backlog entry 0000036 left the backlog at P0, so REQ-006 routes the pack fix note to the 0.2.0 changelog.
- Deviation: `da-brain status` reads counts from `GET /v1/health` (ADR-0011). The design named no route.
- Test impact: removing `ravintio-zero/component.yml` from `version-files.txt` fails `test-0000378-req-001-version-files.sh` and `test-0000420-req-001-optional-version-files.sh`. Both pass at base. Q-001 asks the human.
- Consistency check: clean (2026-11-29T21:45:01Z).
- Complete: P1 (2026-11-29T21:45:01Z)
- P1 exchange (Q-001): Q: Accept the two version-file pack suites as expected failures? / A: Yes, option 1 (2026-12-05T10:41:12Z).

### P2: Implement

| Field | Value |
|-------|-------|
| Start | `2026-12-05T10:42:43Z` |
| End | `2026-12-05T11:17:10Z` |
| Wall clock | `34` |
| Model tier | primary and cheaper |
| Skills loaded | ravintio-implement |
| Agents spawned | `11` |
| MCP calls | `0` |
| Parallel task batches | `5` |
| Notes | `Nine units. Batch 3 review fixed two prompt-injection gaps and three loss paths` |
- Batches: five, from the execution plan's concurrency plan.
- Library audit: `argparse` is on the Python avoid list. The CLI keeps `argparse`, because `typer` is not an approved dependency. `quirks.md` records it.
- Departure: U3 and U4 run inline. Each is a config edit with one check.
- RED: U4 (2026-12-05T10:42:55Z)
- GREEN: U4 (2026-12-05T10:43:07Z)
- Done: U4 (content, inline, none, 2026-12-05T10:43:07Z)

- Tests run: REQ-006: tests/test_pipeline_fixes.py, test-0000319, test-0000394, test-0000378, test-0000420 (2026-12-05T10:43:07Z)
- RED: U3 (2026-12-05T10:43:17Z)
- GREEN: U3 (2026-12-05T10:43:59Z)
- Done: U3 (config, inline, none, 2026-12-05T10:43:59Z)

- Tests run: REQ-005: tests/test_lint.py, tests/test_client.py (2026-12-05T10:43:59Z)
- Deviation: U3 also wrapped two long lines in `tests/test_client.py` for ruff and added `tests/test_lint.py`. The execution plan lists both. Locked versions: `anthropic` 2.17.0, `ruff` 0.17.6.

- Departure: each code unit runs as one TDD track subagent that loads test-writer, implementer, and refactor in sequence. One fresh-context reviewer per batch runs the improvement loop for the batch's units.
- In progress: U1 TDD track (2026-12-05T10:44:07Z)
- In progress: U2 TDD track (2026-12-05T10:44:07Z)
- RED: U2 (2026-12-05T10:46:19Z)
- GREEN: U2 (2026-12-05T10:46:34Z)
- RED: U1 (2026-12-05T10:47:26Z)

- Done: U2 TDD track (code, primary, high, 2026-12-05T10:47:41Z)
- Deviation: U2 review found the SDK's 402 `linked_organization_spend_limit_reached`, the error a Max-linked organisation returns. `is_credit_error` now treats any 402, and a 429 with a spend-limit `error_code`, as a credit error. REQ-002 and ADR-0009 match (2026-12-05T10:47:41Z).
- Tests run: REQ-002: tests/test_keys.py, 27 passed (2026-12-05T10:47:41Z)
- GREEN: U1 (2026-12-05T10:48:16Z)

- Done: U1 TDD track (code, primary, high, 2026-12-05T10:50:22Z)
- Tests run: REQ-007, REQ-003: tests/test_storage.py, tests/test_upgrade.py, tests/test_keys.py, 124 passed (2026-12-05T10:50:22Z)
- Deviation: U1 updated four release 1 storage tests that assumed schema version 1. The backup goes through a `.v1.bak.partial` file. `storage.py` holds 674 lines, over the 300-line guideline. U9 files it as tech debt.
- In progress: U5 TDD track (2026-12-05T10:50:22Z)
- In progress: U6 TDD track (2026-12-05T10:50:22Z)
- In progress: batch 2 improvement reviewer (2026-12-05T10:50:22Z)
- RED: U6 (2026-12-05T10:52:36Z)
- GREEN: U6 (2026-12-05T10:53:37Z)

- Done: batch 2 improvement reviewer (code, primary, high, 2026-12-05T10:53:59Z)
- Improve: U2 cycle 1: strip `ANTHROPIC_API_KEY`. A value ending in a newline put the key into an SDK header error and its traceback. Read `exc.error_code` directly (2026-12-05T10:53:59Z)
- Tests run: REQ-002: tests/test_keys.py, 30 passed (2026-12-05T10:53:59Z)
- Done: U6 TDD track (code, primary, high, 2026-12-05T10:53:59Z)
- Improve: U1 cycle 1: pending. Through a hub entity, expansion grows as N to the power of hops. It took 11.3 s for 150 memories at 3 hops, under the storage lock. The fix waits for U5, which writes `storage.py` now (2026-12-05T10:53:59Z)

- Departure: U8 starts during batch 3. U2 and U6 have finished, and U8 shares no write target with U5 (2026-12-05T10:54:16Z)
- In progress: U8 TDD track (2026-12-05T10:54:16Z)
- RED: U5 (2026-12-05T10:54:57Z)
- RED: U8 (2026-12-05T10:56:01Z)
- GREEN: U8 (2026-12-05T10:56:32Z)
- GREEN: U5 (2026-12-05T10:57:35Z)

- Done: U8 TDD track (code, primary, high, 2026-12-05T10:58:03Z)
- Tests run: REQ-004: tests/test_cli.py, 18 passed (2026-12-05T10:58:03Z)
- Deviation: argparse usage errors exit 1, so they never collide with exit 2 for a missing key. An answer with no text exits 1. The CLI prints the answering model, so a fallback answer is visible.

- Done: U5 TDD track (code, primary, high, 2026-12-05T10:58:50Z)
- Tests run: REQ-001, REQ-002: tests/test_extractor.py, tests/test_extraction_durability.py, tests/test_storage.py, tests/test_core.py, tests/test_durability.py, 187 passed (2026-12-05T10:58:50Z)
- Deviation: the request sends `anthropic.transform_schema(SCHEMA)`, which moves `maxItems` and number bounds into descriptions. Pydantic checks the bounds, and the extractor keeps 10 memories at most. The first `run_once` resumes paused rows after a restart. A quarantined extraction entry never triggers a second call.
- In progress: U7 TDD track (2026-12-05T10:58:50Z)

- Improve: U1 cycle 1: expansion now walks breadth-first with a visited set, one query per hop. The hub test with 150 memories at 3 hops runs under 1 s. `_normalise_text` reuses `normalise_name` (2026-12-05T11:00:29Z)
- Rework: REQ-001: a plain 429 or a 408 after the SDK retries marked the interaction `failed` for good. Both now leave it `pending`. REQ-001 and ADR-0008 match (2026-12-05T11:00:29Z)
- Tests run: REQ-001, REQ-003: tests/test_extractor.py, tests/test_extraction_durability.py, tests/test_storage.py, tests/test_search_expand.py, 157 passed (2026-12-05T11:00:29Z)
- RED: U7 (2026-12-05T11:02:27Z)
- GREEN: U7 (2026-12-05T11:05:27Z)
- Improve: U5, U6, U8: the batch 3 reviewer found two prompt-injection gaps and three extraction loss paths. One agent applies the fixes test-first (2026-12-05T11:05:19Z)
- Deviation: REQ-001, ADR-0009: a 401 or 403 now pauses the queue like a missing key, instead of failing each interaction. (2026-12-05T11:05:19Z)
- Deferred: expansion gets no room when direct hits fill the limit. Filed as backlog 0000042. (2026-12-05T11:05:19Z)
- Improve: U5, U6, U8 cycle 1: four fix commits (66a5edf, 20a8f6c, 3fa8b5f, bcc15f1) (2026-12-05T11:09:05Z)
- Tests run: REQ-001, REQ-002, REQ-003, REQ-004: tests/test_extractor.py, tests/test_extraction_durability.py, tests/test_cli.py, tests/test_search_expand.py, tests/test_storage.py, tests/test_keys.py, 218 passed (2026-12-05T11:09:05Z)
- Done: U7 (code, primary, high, 2026-12-05T11:09:56Z)
- Rework: REQ-009: the release 1 health test expected the old body. It now expects the `extraction` counts (2026-12-05T11:09:56Z)
- Tests run: REQ-001, REQ-003, REQ-009: tests/test_core_v2.py, tests/test_core.py, tests/test_durability.py, tests/test_config.py, 76 passed (2026-12-05T11:09:56Z)
- RED: U9 (2026-12-05T11:10:04Z)
- Deviation: REQ-002, ADR-0009: a pause covers every pending interaction, and after the hour all resume with the first call as the probe (2026-12-05T11:14:48Z)
- Deviation: REQ-003, ADR-0010, OpenAPI: expansion walks breadth-first, and the core checks `hops` even with `expand` false (2026-12-05T11:14:48Z)
- Deviation: REQ-004: `Sources:` lists every result id, usage errors exit 1, and a failed log write still exits 0 (2026-12-05T11:14:48Z)
- GREEN: U9 (2026-12-05T11:14:55Z)
- Done: U9 (docs, primary, high, 2026-12-05T11:14:55Z)
- Tests run: full suite: 451 passed, 0 failed, 1 skipped (Azure endpoint unset). ruff check clean (2026-12-05T11:17:10Z)
- Postmortem: plan/postmortems/2026-12-05-p2-rework-error-classes-and-pinned-health.md REQ-001 REQ-009 (2026-12-05T11:18:11Z)
- Departure: check 10 flags the P2 start against P1 commit `6ca0fe5`, which wrote `src/da-brain/component.yml`. Backlog 0000034 records this known false positive (2026-12-05T11:18:11Z)
- Complete: P2 (2026-12-05T11:17:10Z)

### P3: Validate and accept

| Field | Value |
|-------|-------|
| Start | `2026-12-05T11:18:27Z` |
| End | `2026-12-05T11:59:32Z` |
| Wall clock | `41` |
| Model tier | primary and cheaper |
| Skills loaded | ravintio-validate-and-accept |
| Agents spawned | `5` |
| MCP calls | `0` |
| Parallel task batches | `2` |
| Notes | `S-015 stop, mitigated with origin labels. pip-audit refused by the permission check` |
- In progress: P3 batch 1: library audit, semantic coverage, lint, pack suite in a clean clone, security review, execution verification, docs edit pass (2026-12-05T11:18:27Z)
- Check: library audit: pass. The install holds no avoided library. `argparse` (stdlib) and the transitive `requests` keep their recorded quirks (2026-12-05T11:19:29Z)
- Check: semantic coverage: pass. All 17 acceptance criteria of REQ-001 to REQ-007 map to a named test (2026-12-05T11:19:29Z)
- Check: lint: pass. `uv run ruff check` exits 0. Typecheck: none declared for the stack (2026-12-05T11:19:29Z)
- Check: archetype gates: pass. No gates installed (2026-12-05T11:19:29Z)
- Check: docs edit pass: 1 cycle, 27 docs reviewed, 10 changed in `8db61d5`. `prose-check.mjs` exits 0 (2026-12-05T11:21:18Z)
- Deviation: domain glossary: Pause now names a rejected key, to match `extractor.py` (2026-12-05T11:21:18Z)
- Check: security review: rating high. 1 high (S-015), 2 medium, 7 low, 2 info. `pip-audit` did not run, because the session permission check refused it (2026-12-05T11:24:13Z)
- Tests run: pack suite in a clean clone: feature 396 passed, 78 failed. Regression 17 passed, 2 failed. 28 PowerShell suites skipped, because pwsh is absent (2026-12-05T11:35:16Z)
- Check: baseline: 78 inherited. The 2 new failures are the REQ-006 expected failures from Q-001: test-0000378-req-001 and test-0000420-req-001 (2026-12-05T11:35:16Z)
- Check: execution verification: 17 of 17 criteria verified, 0 failed. Live Haiku and Opus calls are not-verifiable without a key (2026-12-05T11:35:16Z)
- Blocked: P3: 1 unmitigated high security finding, S-015. Extracted memories reach search and recent context with no review (2026-12-05T11:24:13Z)
- Resolved: P3: the human chose option 1 for S-015. Each result carries an origin label, and recent context leaves out extracted preferences and decisions (2026-12-05T11:50:25Z)
- In progress: S-015 mitigation unit, test-first (2026-12-05T11:50:25Z)
- Rework: REQ-003: S-015. Results now carry `origin`, MCP and the CLI mark extracted memories unverified, and recent context drops extracted preferences and decisions (4280202) (2026-12-05T11:58:05Z)
- Tests run: REQ-003, REQ-004: full suite 456 passed, 1 skipped. ruff check clean (2026-12-05T11:58:05Z)
- Deviation: OpenAPI: SearchResult and the recent-context Memory gain `origin`. REQ-003 adds the rule (2026-12-05T11:58:05Z)
- Postmortem: plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md REQ-003 (2026-12-05T11:58:05Z)
- Postmortem: plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md (2026-12-05T11:59:40Z)
- Check: build: pass. `uv build` makes the sdist and the wheel (2026-12-05T11:59:32Z)
- Check: dependency audit: not run. The session permission check refused `pip-audit` (2026-12-05T11:59:32Z)
- Acceptance evidence: plan/current/acceptance-evidence.md, autonomous run (2026-12-05T11:59:32Z)
- Complete: P3 (2026-12-05T11:59:32Z)

### P4: Ship

| Field | Value |
|-------|-------|
| Start | `2026-12-05T12:00:11Z` |
| End | `2026-12-05T12:00:28Z` |
| Wall clock | `0` |
| Model tier | primary |
| Skills loaded | ravintio-ship, ravintio-retrospective |
| Agents spawned | `0` |
| MCP calls | `0` |
| Parallel task batches | `0` |
| Notes | `Changelog, archive, build report, version 0.2.0, PR` |
- Blocked: P4: build-log-check fails on the P2 start against P1 commit `6ca0fe5`, the known false positive in backlog 0000034 (2026-12-05T12:00:35Z)
- Resolved: P4: the human chose option 1. The P2 start finding is the known check 10 false positive, so ship proceeds (2026-12-06T00:06:22Z)
- Postmortem: plan/postmortems/2026-11-29-build-log-check-p1-manifest.md (2026-12-06T00:06:22Z)
- Complete: P4 (2026-12-06T00:06:22Z)

## Summary (filled at ship, P4)

| Metric | Value |
|--------|-------|
| Total phases completed | `5` |
| Total wall clock | `204` |
| Total agents spawned | `16` |
| Total MCP calls | `0` |
| Phases using parallelism | `P2, P3` |
| Primary tier agent calls | `2` |
| Cheaper tier agent calls | `14` |
| Self-corrections | `3 (REQ-001, REQ-009, REQ-003)` |
| Phases skipped | `0` |
