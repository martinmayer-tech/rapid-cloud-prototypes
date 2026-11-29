---
title: "Acceptance Evidence - 0000007-da-brain-core"
summary: "P3 results for the autonomous run: checks, security, execution, and docs."
---
# Acceptance Evidence - 0000007-da-brain-core

## Checks

| Check | Result |
|-------|--------|
| Library audit | Pass. No avoided library installed directly. `requests` arrives through `azure-core` and `msal`, required by the approved `azure-identity` (quirk 13). |
| Semantic coverage | Pass. All 10 requirements map to named tests. See `plan/current/verification-report.md`. |
| Lint (ruff) | Pass after cycle 1. Two deliberate broad catches keep a reasoned `noqa` that cites ADR-0004 (`src/da-brain/da_brain/embedder.py`). |
| Typecheck | Skipped. The stack declares none. |
| Tests (da-brain) | 255 passed, 1 skipped. The skipped test needs real Azure settings. |
| Tests (pack suite, clean clone) | 0 new failures, 78 inherited. The human accepted `test-0000493-req-004-handoff-text.sh` as inherited, a pack defect filed as entry 0000031. 28 PowerShell suites skipped, `pwsh` not found. |
| Build | Pass. `uv build` makes the sdist and the wheel. |
| Archetype gates | Pass. None installed. |
| CI | Runs on the pull request through `.github/workflows/da-brain.yml`. |

Self-correction cycles: 4.

1. Lint findings fixed.
2. The MCP adapter's stderr held search text, from the `httpx2` INFO log. Fixed in `src/da-brain/da_brain/client.py`.
3. A missing fallback log line (risk R-001) and a core start that a module in the caller's folder could shadow (finding S-009). Fixed in `src/da-brain/da_brain/storage.py` and `src/da-brain/da_brain/client.py`.
4. The pack wording suite flagged the template key `stack.framework` in `src/da-brain/component.yml`. The manifest now uses `api`.

One stop: a new failing pack suite. The human accepted it as inherited. Postmortems: `plan/postmortems/2026-11-29-pack-handoff-suite-product-yml.md` and `plan/postmortems/2026-11-29-p3-rework-lint-and-log-hygiene.md`.

## Security

Overall risk: medium. 0 critical, 0 high, 3 medium, 10 low, 1 informational. The full report is `plan/current/security-report.md`.

| Finding | Severity | State |
|---------|----------|-------|
| S-001 `--http` mode has no authentication (`src/da-brain/da_brain/mcp_server.py`) | Medium | Open. Entry 0000026. The run guide warns against it. |
| S-002 hooks capture every prompt verbatim (`src/da-brain/da_brain/hook.py`) | Medium | Open. Entry 0000027. The hooks are opt-in. |
| S-003 stored text returns with no untrusted label (`src/da-brain/da_brain/search.py`) | Medium | Open. Entry 0000028. |
| S-004 to S-007 resource limits | Low | Open. Entry 0000029. |
| S-009 a module in the caller's folder could shadow the core | Low | Fixed in cycle 3. |
| S-008, S-010 to S-014 config and supply chain | Low and informational | Open. Entry 0000030. |

The dependency audit (`pip-audit` over the locked set) found no known vulnerabilities. A control run on an old `requests` found 10, which shows the service answered.

## Execution

A script ran the real core, the MCP adapter over stdio, and the hook client, then inspected the database, files, modes, and logs.

- 21 criteria verified by observation. Examples: 300 writes survived a SIGKILL with 177 queued, and left exactly 300 rows. A second core exited with code 3. Folder mode 700 and socket mode 600. 0 listening TCP sockets. 0 sentinel hits in `core.log`.
- 3 criteria rest on tests alone: REQ-004 AC-3, REQ-005 AC-2, and REQ-007 AC-2.
- 3 criteria are not verifiable in this session:
  - Claude Desktop end to end, because it needs the human's Mac.
  - CI, because it needs the pull request.
  - Real Azure embeddings, because the session has no Azure credentials.

## Search evidence

No program counted as missing. The run used `uv` 0.11.32, `node`, `sqlite3` from Python, and `curl`, all found on `PATH`. Docker is present, but no daemon runs. No check needed Docker.

## Docs edit pass

27 changed docs reviewed in 1 cycle, with about 25 edits. Final `prose-check.mjs` exit code: 0.

## For the human after merge

1. Follow `docs/da-brain/run-guide.md` on the Mac: Azure OpenAI deployment and role, `az login`, `uv sync`, and the Claude config.
2. Ask Claude to save a memory, then check the row and the vault file as the guide shows.
3. Optional: run `uv run pytest -m azure` with the Azure settings exported.
