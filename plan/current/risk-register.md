---
title: "Risk Register - da-brain core"
summary: "Technical, operational, and security risks with their mitigations."
status: "active"
version: "0.1.0"
---
# Risk Register - da-brain core

**Skill:** [plan](../skills/ravintio-plan/SKILL.md) (updated by any agent that identifies a new risk)
**Feature:** 0000007-da-brain-core
**Version:** 0.1.0
**Overall Risk Level:** medium

## Risks

| ID | Category | Description | Likelihood | Impact | Mitigation | Status |
|----|----------|------------|------------|--------|-----------|--------|
| R-001 | technical | The `sqlite-vec` extension fails to load in the Python build on the Mac or in CI | medium | medium | Use the `uv`-managed Python. Fall back to cosine similarity in Python behind the same search interface. The core logs `event=vector_backend_fallback`. | open |
| R-002 | technical | The journal replay stores a write twice after a forced stop between commit and journal delete | medium | high | A unique index on `request_id`. Replay skips stored ids. REQ-009 AC-2 counts rows after `SIGKILL`. | open |
| R-003 | operational | The release fills its 8-point budget exactly and overruns | high | medium | Streamable HTTP and the `launchd` file go first. `launchd` is already out of scope. | open |
| R-004 | operational | Azure OpenAI is unreachable or the `az login` refresh token expires | medium | low | Rows store without vectors. Keyword search works. The writer fills vectors later and logs a warning naming `az login`. | open |
| R-005 | security | Another local user reads the brain or connects to the socket | low | high | Data folder at `0700`, socket at `0600`, no TCP port. REQ-009 AC-1 checks the modes. | open |
| R-006 | security | Personal text reaches git, logs, or a third party | medium | high | `.gitignore` excludes the data folder files. Logs hold ids and lengths only. Only Azure OpenAI receives text, for embedding. | open |
| R-007 | security | Vault files synced to iCloud or Obsidian Sync leave the Mac | medium | medium | The run guide warns about it. The default data folder sits outside iCloud Drive. | open |
| R-008 | operational | Chat capture depends on Claude choosing to call `log_interaction` | high | medium | Claude Code hooks capture every turn. Instructions steer chat. | accepted |
| R-009 | technical | Two MCP adapters start the core at the same moment | medium | low | The `fcntl` lock lets one core win. The loser exits 3, and both adapters connect to the winner. | open |
| R-010 | technical | The Claude Code hook payload or transcript format changes | medium | medium | The hook exits 0 on any error, so Claude Code never blocks. A test pins the sample payload. | open |
| R-011 | compliance | Azure OpenAI processing terms apply to the embedded text | low | medium | The human owns the Azure subscription and its data terms. The run guide names the data flow. | accepted |
| R-012 | security | A stored memory holds instructions that steer a later session (finding S-003) | low | medium | Entry 0000028 labels returned text as stored data | open |
| R-013 | security | The hooks capture a secret typed into Claude Code (finding S-002) | medium | high | Entry 0000027 adds a filter and an opt-out. The hooks are opt-in. | open |
| R-014 | security | `--http` mode exposes the brain to other local users (finding S-001) | low | high | Entry 0000026. The run guide warns against it. | open |

## Assumptions Logged as Risks

| ID | Assumption | Impact if Wrong | Status |
|----|-----------|----------------|--------|
| A-001 | One person uses one brain | Concurrent users would need auth and per-user data | open |
| A-002 | The human has an Azure subscription, a `text-embedding-3-small` deployment, and a role that allows calls | Semantic search stays off until it exists. Keyword search still works. | open |
| A-003 | The `mcp` SDK installs Starlette and uvicorn | They become direct dependencies, which the approved list already covers | open |
| A-004 | Claude Code hook payloads carry `session_id`, `prompt`, and `transcript_path` | REQ-008 needs a different source for the turn text | open |
