---
title: "Story Map - 0000037-da-brain-memory-capture"
summary: "The backbone of activities and steps, with the requirement that covers each step."
---
# Story Map - 0000037-da-brain-memory-capture

> Each row is one step under an activity. The Requirement cell names a requirement or a gap.

## Backbone

| Activity | Step | Story | Requirement |
|----------|------|-------|-------------|
| Upgrade the brain | Back up a 0.1.0 `brain.db` before the upgrade | US-007 | gap: added as US-007 |
| Upgrade the brain | Apply schema version 2 and keep every row | US-007 | REQ-007 |
| Upgrade the brain | Mark existing interactions `pending` for extraction | US-007 | REQ-007 |
| Capture | Log an interaction without waiting for extraction | US-001 | REQ-001 |
| Capture | Extract memories in the background with Haiku 5.5 | US-001 | REQ-001 |
| Capture | Drop a candidate that duplicates a stored memory | US-001 | REQ-001 |
| Capture | Store each extraction once through the journal | US-001 | REQ-001 |
| Capture | Mark an extraction `failed` on a refusal or bad output | US-001 | REQ-001 |
| Pay nothing extra | Read the key from the Keychain, else the environment | US-002 | REQ-002 |
| Pay nothing extra | Pause extraction with no key or on a credit error | US-002 | REQ-002 |
| Pay nothing extra | Retry paused extraction at most once an hour | US-002 | REQ-002 |
| Pay nothing extra | Keep the key out of every log line | US-002 | REQ-002 |
| Link | Store entities and relations with normalised names | US-003 | REQ-003 |
| Recall | Expand search through shared entities up to 3 hops | US-003 | REQ-003 |
| Ask from the terminal | Ask a question and get an answer with brain context | US-004 | REQ-004 |
| Ask from the terminal | Log the CLI question and answer tagged `cli` | US-004 | REQ-004 |
| Ask from the terminal | Report a refusal, a missing key, or a credit error | US-004 | REQ-004 |
| Ask from the terminal | Show extraction counts and key presence | US-004 | REQ-004 |
| Maintain | Run `ruff check` locally and in CI | US-005 | REQ-005 |
| Maintain | Pass the version check without touching the vendored pack | US-006 | REQ-006 |
| Maintain | Re-run PR checks when a PR description changes | US-006 | REQ-006 |
| Maintain | Update or delete a stored memory | none | gap: out of scope |
| Maintain | Re-extract an interaction marked `failed` | none | gap: out of scope |

## Gaps

- Back up and upgrade a 0.1.0 brain: AC-12 and the first-run scope path imply it. It became US-007 and REQ-007.
- Update or delete a stored memory: entry 0000022, out of scope in the design.
- Re-extract an interaction marked `failed`: no story or criterion asks for it. Out of scope. A `failed` interaction stays stored and searchable.
