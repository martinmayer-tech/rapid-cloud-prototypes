# Security Report - da-brain core

**Skill:** [validate-and-accept](../skills/ravintio-validate-and-accept/SKILL.md)
**Feature:** 0000007-da-brain-core
**Wave:** none
**Version:** 0.1.0

> It is advisory - the review makes no code changes. All findings require human review before action.

## Summary

**Overall Risk Assessment:** medium
**Components Reviewed:** da-brain
**Review Scope:** all (code review, dependency audit, CI and config review, threat model)

The default setup is sound. The core opens no TCP port, the data folder is `0700`, and the socket ends at `0600`. All SQL uses bound parameters. FTS5 input stays quoted. Paths built from payload fields cannot escape the data folder.

The review found no Critical and no High finding. Three Medium findings need a decision before anyone uses da-brain beyond one trusted Mac.

| Severity | Count | IDs |
|----------|-------|-----|
| Critical | 0 | none |
| High | 0 | none |
| Medium | 3 | S-001, S-002, S-003 |
| Low | 10 | S-004 to S-013 |
| Informational | 1 | S-014 |

The reviewer ran the code in a temporary data folder with the fake embedder. Each test used throwaway data. The reviewer changed no source file and removed every process it started.

## Method

- Read the design security section, the risk register, the OpenAPI spec, ADRs 0002 to 0004, and every module under `src/da-brain/da_brain/`.
- Ran the core and the `--http` adapter. Sent adversarial requests over the socket and over TCP. Tested access as a second user (`uid 65534`).
- Ran 28 adversarial FTS5 queries against `Storage`. Wrote adversarial memories through `Vault`.
- Ran `pip-audit` on the exported lock file. Ran `zizmor --offline` and `actionlint` on the workflow.
- Did not test against real Azure OpenAI. Did not test on macOS. The sandbox runs Linux.

## Findings

| ID | Severity | Category | Component | Description | Recommendation | Status |
|----|----------|----------|-----------|-------------|----------------|--------|
| S-001 | medium | auth | da-brain (`mcp_server.py:111-112`) | `--http` serves MCP on `127.0.0.1:8765` with no authentication. Any local user or process reads and writes the whole brain. This bypasses the `0600` socket and `0700` folder. | Remove `--http` for now, or add a random bearer token kept in a `0600` file. Pass explicit `TransportSecuritySettings` that allow only the exact port. | open |
| S-002 | medium | data-exposure | da-brain (`hook.py:273-285`, `claude-code-hooks.json:8,18`) | The hook stores every prompt and answer verbatim, in every project. There is no secret filter and no project opt-out. The text lands in plaintext in SQLite and goes to Azure OpenAI. | Add a project allow-list or deny-list. Skip a turn that matches common key and token patterns. State the capture scope in the run guide. | open |
| S-003 | medium | injection | da-brain (`search.py:286,291-292`, `mcp_server.py:43-91`) | Stored prompt injection. Text that Claude saves as a memory returns later through `search_brain` and `brain://recent-context` with no mark that it is untrusted. | Label results as untrusted data in the tool descriptions and in the resource header. Store the origin (model, hook, or human) with each row. | open |
| S-004 | low | dos | da-brain (`core.py:102`) | The core reads the whole request body before any size check. A 150 MB body raised peak memory from 49 MB to 510 MB. | Reject a `Content-Length` above 1 MB. Read the body in a capped stream. | open |
| S-005 | low | injection | da-brain (`core.py:103`) | Deeply nested JSON raises `RecursionError`, which the handler does not catch. The core returns a bare `500` instead of the documented `422`. | Catch `RecursionError` next to `ValueError` and return `422`. | open |
| S-006 | low | dos | da-brain (`writer.py:402`, `journal.py:164-167`) | The write queue has no bound. The journal and `journal/failed/` have no size cap. No rate limit applies to writes or to Azure calls. | Cap queue depth and journal bytes. Return `503` past the cap. Prune old `failed/` files. | open |
| S-007 | low | dos | da-brain (`storage.py:119-121,322-327`) | A 2,000 character query becomes about 660 OR terms. It took 1.3 s over 20,000 chunks and held the storage lock, which blocks the writer. The Python vector fallback scans every vector per query (`storage.py:350-356`). | Cap the term count at 32. Run reads on a separate read-only connection. | open |
| S-008 | low | config | da-brain (`config.py:312-313,349-351`) | `DA_BRAIN_HOME` has no validation. `ensure_home` runs `chmod 0700` on any existing folder, and accepts a relative path. A folder at `0755` became `0700` in the test. | Require an absolute path. Refuse an existing folder that lacks a da-brain marker file. | open |
| S-009 | low | config | da-brain (`client.py:213-219`, `.mcp.json:5`) | `python -m da_brain.core` runs in the caller's working folder, which Python puts first on `sys.path`. A `sqlite_vec.py` in that folder ran in the test. | Start the core with `-P` and `cwd=settings.home`. Replace `--directory .` with an absolute path. | open |
| S-010 | low | auth | da-brain (`embedder.py:127-134`) | `DefaultAzureCredential` tries many sources, not only `az login`. The endpoint has no check, so a wrong value sends the Entra token and all text to that host, even over `http`. | Use `AzureCliCredential` on the Mac. Require `https` and a `.openai.azure.com` host. | open |
| S-011 | low | config | da-brain (`claude-code-hooks.json:8,18`, `claude_desktop_config.json:4-9`) | The documented commands run `uv run` without `--locked`. A changed `pyproject.toml` makes `uv` re-resolve and install newer versions at hook time, on every prompt. | Use `uv run --locked` in all three configs. | open |
| S-012 | low | dependency | da-brain (`.github/workflows/da-brain.yml:32,39`) | CI has no dependency audit, no secret scan and no Dependabot file. `uv` installs through `pip` with no hash. The `# v4` comment on the checkout SHA is unverified. | Add a `pip-audit` step and a Dependabot file for `pip` and `github-actions`. Verify the checkout SHA against the v4 tag. | open |
| S-013 | low | data-exposure | da-brain (`hook.py:301-323`, `hook.py:342-343`) | `pending/{session_id}.json` keeps the full prompt (up to 1 MB) in plaintext. It never expires. A rejected write (`422`) leaves it for good. A 900 KB prompt stayed on disk in the test. | Delete stale files at hook start. Delete the file when the core answers `422`. | open |
| S-014 | informational | injection | da-brain (`vault.py:20,71-73,46`, `journal.py:144`) | Defence in depth gaps. `$` accepts a trailing newline, so id `a\n` passes. Folder `chmod` and file opens follow symlinks. A `dataviewjs` block in a vault note runs in Obsidian with the Dataview JS plugin on. | Use `fullmatch`. Open with `O_NOFOLLOW`. Document the Obsidian plugin risk. | open |

### Finding details

**S-001. `--http` mode has no authentication.**
- Evidence. The reviewer saved a canary memory through the socket. Then a process running as `uid 65534` called `resources/read` on `brain://recent-context` and `tools/call search_brain` over TCP. Both returned the canary.
- The same user got `Permission denied` on the socket. The folder at `0700` and the socket at `0600` each block it on their own.
- The SDK turns on Host and Origin checks for `127.0.0.1`. A forged Host (`evil.example.com`) got `421`. A forged Origin got `403`. Origin `http://localhost:3000` got `200`, because the SDK allows any `localhost` port.
- `docs/da-brain/risk.md` says R-005 has "no TCP port". That holds for the core only.
- The rating is Medium, because the mode is opt-in and the Mac is probably single-user. On a shared host it is High.

**S-002. Total capture with no filter.**
- The hook runs from `~/.claude/settings.json`, so it covers every project. It stores the prompt and the last assistant text.
- A prompt that holds a pasted key, or an answer that echoes a `.env` file, goes into `brain.db`, the journal, and Azure OpenAI.
- The project rule "no credentials in context" cannot hold here, because the hook sees what Claude Code sees.

**S-003. Stored prompt injection.**
- A web page or file that Claude reads can steer it to call `save_memory` or `log_interaction`. The text then returns in every later session as trusted memory.
- One mitigation works. `render_recent_context` joins each memory onto one line (`search.py:327`). A memory cannot forge a heading.
- Search snippets keep their newlines and return as plain JSON.

**S-004 and S-005. Body handling.**
- Evidence. A 150 MB JSON body got `422` in 0.7 s. Peak resident memory went from 49 MB to 510 MB.
- Evidence. 200,000 opening brackets returned `500`. The core stayed up, and `/v1/health` still answered. The log line held only `exception=RecursionError`.
- Only the socket owner can reach these paths, so the rating is Low.

**S-006 and S-007. Resource limits.**
- Models cap content at 32,000 and 200,000 characters (`models.py:285-286`). The cost of an Azure call stays small, at about 240 chunks for the largest interaction.
- The queue, the journal folder and `journal/failed/` still grow without limit if the writer stalls.

**S-008 to S-011. Configuration.**
- S-008. `test_req_010_ensure_home_sets_mode_0700` pins the tightening on purpose. A typo such as `DA_BRAIN_HOME=$HOME` would still change the mode of the home folder.
- S-009. The documented hook and Desktop configs use `uv --directory`, which sets the working folder to the trusted checkout. The risk applies to other launch paths.
- S-010. The Entra token has the scope `cognitiveservices.azure.com/.default`. It is not an API key, but it is a bearer token for the signed-in identity.
- S-011. The workaround is one flag. The cost is a silent network call and a changed environment when the lock file drifts.

**S-012. CI.**
- Good: `permissions: contents: read` (line 17), `persist-credentials: false` (line 34), a `pull_request` trigger (not `pull_request_target`), a pinned checkout SHA, and a pinned `uv` version.
- `zizmor --offline` reported no findings. `actionlint` exited 0. Online `zizmor` audits could not run (GitHub API returned 401).
- The reviewer could not confirm that the checkout SHA matches the v4 tag. The session had no GitHub API access.

**S-013. Pending files.**
- The file mode is `0600` and the folder is `0700`. The exposure is retention, not access.

## Checked and sound

| Area | Result | Evidence |
|------|--------|----------|
| SQL construction | Parameterised | Every value binds with `?` (`storage.py:234-295`). F-strings insert only fixed column lists, `int(self.dimensions)`, and fixed table names (`storage.py:207,406`). The `in (...)` list builds `?` marks (`storage.py:363-365`). |
| FTS5 query building | Safe | `_fts_query` keeps only `\w+` words and quotes each one (`storage.py:119-121`). No word can hold a quote. 28 adversarial queries ran with no error and no syntax effect. They included `"`, `NEAR(a b)`, `text:x`, `{text}:x`, `a AND NOT b`, `*`, NUL, and 2,000 character input. |
| YAML frontmatter | Safe | `python-frontmatter` dumps with `SafeDumper` and loads with `SafeLoader`. Tags match `^[a-z0-9][a-z0-9-]{0,49}$` (`models.py:282`). Content sits in the body. A memory with fake frontmatter and `!!python/object` text round-tripped unchanged. |
| JSON handling | Safe | `hook.py` caps stdin at 1,000,000 bytes (`hook.py:246,289`) and catches every error. `journal.py:189-201` catches bad files and logs only the name. |
| Path traversal | Blocked | Vault id, category and date go through fixed patterns (`vault.py:31-38`). Ids `../../x`, `a/b`, `..`, and category `fact/../../y` all raised `ValueError`. Hook `session_id` uses `fullmatch` (`hook.py:279`). `../../evil` and `a/b` got skipped. `..` gives the harmless name `...json`. The queue route parses a UUID (`core.py:140`). The journal globs use `glob.escape`. |
| Socket and folder modes | Correct | Folder `0700`, socket `0600`, database, WAL, lock and log `0600`. Journal and vault folders `0700`. The vault files are `0600` (`vault.py:23`). |
| Socket window | Harmless | uvicorn sets `0666` and `_Server.startup` sets `0600` in about 0.1 ms (`core.py:222-227`). The `0700` folder blocks other users in that time. A second user got `Permission denied` with the folder at `0700` and with the folder at `0755`. |
| Stale socket | Safe | `core.py:257` unlinks the socket only after the lock is held (`core.py:249`). `unlink` removes a symlink, not its target. |
| Logs | No text | The canary string never reached `core.log`. The formatter prints the exception type only (`core.py:183-189`). Access logs are off (`core.py:264`). |
| Error bodies | No echo | A canary in a bad key, category, tag, session id and body gave only the field name (`core.py:78-91`). |
| Credentials | None in repo | No API key anywhere. `git ls-files` lists no data file. A pattern search of source, tests, docs and workflow found no secret. |
| SQLite extension loading | Narrow | `enable_load_extension` turns back off right after the load (`storage.py:168-170`). |
| Transcript read | Bounded | The hook reads at most 2,000,000 bytes (`hook.py:247,384-386`) and needs an absolute regular file. |

## Dependency Audit

**What ran.** `uv export --locked --no-hashes --no-emit-project` wrote 150 lines. Then `uvx pip-audit -r <file> --no-deps --disable-pip` (pip-audit 2.10.1) audited the pins. It printed `No known vulnerabilities found` and exited 0.

**Does the vulnerability service answer?** Yes. As a control, `pip-audit` on `requests==2.19.0` reported 10 known vulnerabilities. So the clean result is real for the date of the run (2026-11-28).

**Lock file.** `uv.lock` pins 50 packages from `https://pypi.org/simple` with 699 `sha256` entries. The lock names no git or URL source. `uv sync --locked` passed with no change to the lock.

| Package | Current Version | Known CVEs | Severity | Action Required |
|---------|----------------|------------|----------|----------------|
| mcp | 2.3.0 | none | low | accept-risk. Direct. Brings Starlette, uvicorn, `pyjwt`, `python-multipart`. |
| openai | 3.60.0 | none | low | accept-risk. Direct. |
| azure-identity | 1.27.0 | none | low | accept-risk. Direct. Also brings `msal`, `cryptography`, `requests`. |
| python-frontmatter | 1.3.0 | none | low | accept-risk. Direct. Uses `pyyaml` 6.0.4 safe loader. |
| sqlite-vec | 0.1.9 | none | low | accept-risk. Pre-1.0 native extension, last release 2026-03-31. PyPI metadata still shows `TODO` as author and home page. Watch it. |
| starlette | 1.10.0 | none | low | accept-risk. Transitive, but `core.py` imports it. Add as a direct dependency (A-003). |
| uvicorn | 0.55.0 | none | low | accept-risk. Transitive, but `core.py` imports it. Add as a direct dependency. |
| httpx2, httpcore2 | 2.16.2 | none | low | accept-risk. PyPI lists Tom Christie as author and a `pydantic/httpx2` repository. Names are new, so keep hash pins. |
| pydantic | 2.14.4 | none | low | accept-risk. |
| pyyaml | 6.0.4 | none | low | accept-risk. |
| cryptography, pyjwt, requests, urllib3, certifi | 50.0.2, 2.15.1, 2.34.2, 2.8.0, 2026.11.20 | none | low | accept-risk. |
| all other pins (34) | see `uv.lock` | none | low | accept-risk. |

**Limits.** `pip-audit` reports known advisories only. It does not judge abandonment. The reviewer checked upload dates for six packages and found no sign of abandonment. `pywin32` and `colorama` are Windows only and do not install on the Mac.

**Permissions.** `azure-identity` can read credentials from the Azure CLI, VS Code, PowerShell and the environment (S-010). `sqlite-vec` loads native code into the core process. No other dependency asks for extra permissions.

## Risk register cross-reference

| ID | Status | Evidence |
|----|--------|----------|
| R-001 | mitigated, with a gap | The fallback exists (`storage.py:172-173`) and tests cover it (`test_storage.py:449`). The register says the core logs the fallback. No code logs it, so a silent switch happens. The Python scan is also slow at scale (S-007). |
| R-002 | mitigated | Unique indexes on `request_id` (`storage.py:41,58`). The writer skips stored ids (`writer.py:509-513`). `test_durability.py:196` counts rows after `SIGKILL`. |
| R-003 | accepted, closed | The release shipped streamable HTTP and dropped `launchd` (`docs/da-brain/risk.md`). A schedule risk, not a security one. |
| R-004 | mitigated | Rows store without vectors on `EmbeddingError` (`writer.py:536-551`). A repair thread fills them every 10 minutes. The log names `az login` (`writer.py:546-547`). |
| R-005 | open for `--http`, mitigated for the core | Folder, socket and no-TCP checks hold for the core (tested). `--http` opens a port with no auth (S-001). The register and `risk.md` do not mention it. |
| R-006 | mitigated, with gaps | `.gitignore` lists the data files. Logs hold ids and counts, and the canary test found none. Text still reaches Azure by design. The hook sends all text with no filter (S-002). Pending files keep prompts (S-013). |
| R-007 | open | Only a warning in `run-guide.md:8`. Nothing in code blocks a sync, and `DA_BRAIN_HOME` accepts any path (S-008). The default folder sits outside iCloud Drive, so the default is safe. |
| R-008 | accepted | The hook captures every Claude Code turn (`hook.py`). Claude Desktop chat still depends on tool calls. |
| R-009 | mitigated | `fcntl.flock` with `LOCK_NB` (`core.py:208`). The loser exits 3. `test_client.py:136` races two adapters. |
| R-010 | mitigated | `main()` catches every exception and exits 0 (`hook.py:258-263`). Tests pin a sample payload. The hook ignores unknown event names. |
| R-011 | accepted, with a gap | The register says the run guide names the data flow. It does not. Only `c4-architecture.md` shows the Azure flow. Add one sentence to the run guide. |

## Threat Model

| Threat | Attack Vector | Affected Component | Likelihood | Impact | Existing Mitigation | Gap |
|--------|--------------|-------------------|------------|--------|--------------------|----|
| Another local user reads or writes the brain | TCP to `127.0.0.1:8765` in `--http` mode | da-brain MCP adapter | low | high | Loopback bind. Host and Origin checks. | No authentication (S-001) |
| Another local user reaches the core | Connect to `core.sock` | da-brain core | low | high | Folder `0700`. Socket `0600`. No TCP port. | None found in tests |
| Process of the same user reads the brain | Open the socket or the files | da-brain core | medium | high | None. Accepted by A-001. | No per-client identity |
| Poisoned memory steers Claude later | Injected text calls `save_memory` | MCP adapter, search | medium | medium | One-line rendering of recent context | No provenance or untrusted label (S-003) |
| Secret enters the store | Pasted key or echoed `.env` in a turn | hook client, core | medium | high | Files at `0600`. Logs hold no text. | No filter (S-002) |
| Text goes to the wrong host | Bad endpoint value or hijacked env block | embedder | low | high | `https` URL in the docs | No validation (S-010) |
| Path traversal through payload fields | `session_id`, `category`, `id`, `transcript_path` | hook client, vault | low | high | Fixed patterns. UUID ids. | Trailing newline in id pattern (S-014) |
| Injection into SQL or FTS5 | Crafted query or content | storage | low | high | Bound parameters. Quoted words. | None found |
| Local denial of service | Huge or deeply nested body. Costly query. | core, writer | low | low | Field limits after parse | Body read first (S-004 to S-007) |
| Vault leaves the Mac | iCloud or Obsidian Sync on the vault | vault | medium | medium | Run guide warning. Safe default folder. | No technical block (R-007) |
| Malicious dependency or CI change | Compromised package or action | build, CI | low | high | Hash-pinned lock. Pinned checkout SHA. Read-only token. | No audit or Dependabot in CI (S-012) |
| Code runs from the launch folder | Shadow module in the working folder | client, core start | low | high | `uv --directory` in the docs | `-m` with an inherited folder (S-009) |

## Recommendations

Ordered by priority (critical first):

1. Decide on `--http` before any use outside a trusted Mac. Remove it, or add a per-start bearer token and exact-port host checks (S-001).
2. Add a capture filter to the hook. Offer a project allow-list and a secret-pattern skip. Say in the run guide that the hook captures every turn and sends it to Azure (S-002, R-011).
3. Mark recalled text as untrusted in the tool descriptions and the resource header. Store the origin of each row (S-003).
4. Cap the request body at 1 MB before parsing. Catch `RecursionError` and return `422` (S-004, S-005).
5. Bound the write queue and the journal. Return `503` past the limit. Cap the FTS term count (S-006, S-007).
6. Validate `DA_BRAIN_HOME` and the Azure endpoint. Use `AzureCliCredential` on the Mac (S-008, S-010).
7. Start the core with `-P` and `cwd=settings.home`. Use `uv run --locked` in every config (S-009, S-011).
8. Add `pip-audit` and Dependabot to CI. Verify the checkout SHA. List `starlette` and `uvicorn` as direct dependencies (S-012).
9. Expire pending files. Switch the vault id check to `fullmatch`. Log the sqlite-vec fallback (S-013, S-014, R-001).
10. Update `risk-register.md` and `docs/da-brain/risk.md` so R-005 and R-011 match the code.
