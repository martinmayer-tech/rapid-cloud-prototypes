---
title: "Risk Register - da-brain memory capture"
summary: "Technical, operational, security, and compliance risks with their mitigations."
status: "active"
version: "0.2.0"
---
# Risk Register - da-brain memory capture

**Skill:** [plan](../skills/ravintio-plan/SKILL.md) (updated by any agent that identifies a new risk)
**Feature:** 0000037-da-brain-memory-capture
**Version:** 0.2.0
**Overall Risk Level:** medium

Release 1 risks R-001 to R-013 stay open as recorded in `plan/_archive/0000007-da-brain-core-2026-11-29/risk-register.md`. This register adds release 2 risks.

## Risks

| ID | Category | Description | Likelihood | Impact | Mitigation | Status |
|----|----------|------------|------------|--------|-----------|--------|
| R-014 | compliance | Extraction sends every interaction to the Claude API a second time | high | medium | The run guide names the data flow. The hooks stay opt-in. | open |
| R-015 | technical | Haiku returns duplicates or noise | medium | medium | Cosine 0.92 dedupe, a cap of 10 memories per interaction, and REQ-001 AC-2 | open |
| R-016 | operational | The extractor misreads a credit error as a fatal error and marks it `failed` | medium | medium | REQ-002 AC-1 replays the exact 402 and 400 error bodies | open |
| R-017 | operational | A pack setup refresh restores the `ravintio-zero/component.yml` line in `version-files.txt` | low | low | REQ-006 AC-1 runs in CI. The 0.2.0 changelog names the fix for the pack source. | open |
| R-018 | operational | The release is about 9 points, over the 8-point budget | high | medium | The CLI (REQ-004) goes first if P2 overruns | open |
| R-019 | security | The key leaks through a log line, an exception, or a test fixture | low | high | The key stays in memory. REQ-002 AC-3 greps logs for a sentinel. Tests use fake keys only. | open |
| R-020 | technical | The upgrade damages a 0.1.0 brain | low | high | The core copies `brain.db.v1.bak` first. Version 2 applies in one transaction. REQ-007 AC-1 counts rows. | open |
| R-021 | technical | A recursive expansion over a dense graph slows search | medium | medium | `hops` stops at 3. The query keeps the first path to each memory. Results stay within `limit`. | open |
| R-022 | security | Extracted text holds instructions that steer a later session, as finding S-003 | medium | medium | Origin labels mitigate it (S-015, 4280202). Every result carries `origin`. The MCP adapter and recent context mark extracted memories as unverified, and recent context leaves out extracted preferences and decisions. The CLI labels context as stored data. | mitigated |
| R-023 | operational | Editing `version-files.txt` makes two pack suites fail that pass on the base commit | high | medium | The human accepted both as expected failures of REQ-006 (Q-001). `baseline-failures.md` lists them. | accepted |
| R-024 | technical | Haiku 5.5 rejects `output_config.format` | low | medium | Assumption A-002. Fall back to a strict tool with `tool_choice` `auto`. | open |
| R-025 | technical | The `security` command is missing or prompts for access | low | low | Assumption A-003. The 5-second timeout falls back to the environment. | open |
