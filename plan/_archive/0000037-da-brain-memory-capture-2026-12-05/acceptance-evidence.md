---
title: "Acceptance Evidence - 0000037-da-brain-memory-capture"
summary: "P3 results for the autonomous run: checks, security, execution, and docs."
---
# Acceptance Evidence - 0000037-da-brain-memory-capture

## Checks

| Check | Result |
|-------|--------|
| Library audit | Pass. No avoided library installed directly. The CLI keeps `argparse`, because `typer` is not an approved dependency (quirk). |
| Semantic coverage | Pass. All 17 acceptance criteria of REQ-001 to REQ-007 map to named tests. |
| Lint (ruff) | Pass. `uv run ruff check` exits 0, and CI runs it before the tests. |
| Typecheck | Skipped. The stack declares none. |
| Tests (da-brain) | 456 passed, 1 skipped. The skipped test needs real Azure settings. |
| Tests (pack suite, clean clone) | 78 inherited failures. 2 new failures, both the REQ-006 expected failures the human accepted in Q-001: `test-0000378-req-001-version-files.sh` and `test-0000420-req-001-optional-version-files.sh`. 28 PowerShell suites skipped, because `pwsh` is absent. |
| Build | Pass. `uv build` makes the sdist and the wheel. |
| Archetype gates | Pass. None installed. |
| CI | Runs on the pull request through `.github/workflows/da-brain.yml`. |

Self-correction cycles: 1 in P3, the S-015 mitigation (`4280202`). P2 recorded 2 reworks. Postmortems:

- `plan/postmortems/2026-12-05-p2-rework-error-classes-and-pinned-health.md`
- `plan/postmortems/2026-12-05-p3-rework-unlabelled-extracted-memories.md`

One stop: S-015, a high security finding. The human chose to mitigate it with origin labels.

## Security

Overall risk: medium. 0 critical, 0 high open, 2 medium, 7 low, 2 informational. The full report is `plan/current/security-report.md`.

| Finding | Severity | State |
|---------|----------|-------|
| S-015 extracted memories reach search and recent context unlabelled (`src/da-brain/da_brain/search.py`, `src/da-brain/da_brain/mcp_server.py`) | High | Mitigated in `4280202`. Each result carries `origin`. Recent context drops extracted preferences and decisions. |
| S-016 graph walk grows with the square of memories through a hub entity (`src/da-brain/da_brain/storage.py`) | Medium | Open |
| S-017 transient errors retry every 2 s with no backoff or cap (`src/da-brain/da_brain/extractor.py`) | Medium | Open |
| S-018 to S-024 spend budget, base URL, `security` path, escaping, backup, default-on extractor, length limits | Low | Open |
| S-025, S-026 new SDK release, SDK debug logging | Informational | Open |

Release 1 findings S-001 to S-014 carry forward under entries 0000026 to 0000030.

The dependency audit did not run. The session permission check refused `pip-audit` twice. The lock file pins every package by hash.

## Execution

Scripts ran the real core, the CLI, and the hook, with a stub Claude client and no key. They inspected `brain.db`, the vault, file modes, and `core.log`. The full report is `plan/current/verification-report.md`.

- 17 of 17 criteria verified by observation. Examples:
  - Logging returned `202` in 11 ms while the stub model blocked for 5 s.
  - A `SIGKILL` mid-extraction lost nothing, and the restart stored each memory once.
  - A stub 402 paused both pending interactions after one call.
  - The v1 to v2 upgrade kept every row and wrote the backup at mode 600.
- 4 behaviours rest on tests alone:
  - a crash between the extraction journal write and the store
  - the 401 and 403 pause
  - the MCP `expand` pass-through
  - a failed log write in the CLI
- 2 items are not verifiable in this session:
  - A live Haiku extraction and a live `da-brain ask`, because the run holds no key and must not spend credit.
  - The 0.2.0 changelog entry, because ship writes it.

## Search evidence

No program counted as missing. The run used `uv`, `node`, `sqlite3` from Python, and `curl`, all on `PATH`. `pwsh` is absent, so the PowerShell suites skipped. `pip-audit` exists on PyPI, but the permission check refused the run.

## Docs edit pass

27 changed docs reviewed in 1 cycle, with 10 files changed in `8db61d5`. Final `prose-check.mjs` exit code: 0.

## For the human after merge

1. Store the Claude API key in the Keychain, as step 12 of `docs/da-brain/run-guide.md` shows.
2. Restart the core, log one turn, and check `da-brain status` for a `done` count.
3. Run `da-brain ask` once and check the `Sources:` and `Model:` lines.
4. Run `pip-audit` on the lock file, as the security report recommends.
