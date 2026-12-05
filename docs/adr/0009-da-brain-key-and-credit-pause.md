---
title: "ADR 0009: da-brain Claude API key and credit pause"
summary: "The key comes from the macOS Keychain or the environment, never a file, and extraction pauses for an hour on a credit error."
status: "proposed"
component: "da-brain"
version: "0.2.0"
---
# ADR-0009 - da-brain Claude API key and credit pause

**Skill:** [plan](../../.claude/skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Component:** da-brain
**File:** `docs/adr/0009-da-brain-key-and-credit-pause.md`
**Date:** 2026-11-29

## Context

The human pays for Claude through the Max plan's monthly API credit, with auto-reload off. Extraction must stop when the credit runs out and must never put the key in a file or a log. The core and the CLI both need the key.

## Decision

- The key provider runs `security find-generic-password -s da-brain -a anthropic -w` with a 5-second timeout.
- On failure, it reads `ANTHROPIC_API_KEY`. It returns `None` when neither holds a key.
- The key stays in process memory. Logs and errors name the cause only.
- Three responses count as a credit error:
  - any 402. The Max plan's linked organisation answers 402 `linked_organization_spend_limit_reached` when it lacks credit.
  - a 429 whose `error_code` or message names a spend limit
  - a 400 whose message says the credit balance is too low
- A 401 or 403 counts as no key, so a bad or revoked key never burns the queue.
- On a credit error or no key, the extractor sets every pending interaction `paused` and makes no call for 1 hour. It then moves them back to `pending` and reads the key again. The first call acts as the probe, so a failed probe costs one call.
- The client sets `max_retries` to 2. The SDK does not retry 400 or 402.

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|-------------|
| Key in a `.env` file | No Keychain step | A file holds the key | Breaks the security constraint |
| `ant auth login` profile | No key at all | Stores a token on disk, and Max credit needs a Console key | The design chose the Keychain |
| Retry with backoff on credit errors | Recovers sooner | Each retry hits the API | One try an hour caps the noise |

## Affected Components

| Component | Impact |
|-----------|--------|
| da-brain | Key provider module, pause logic in the extractor, CLI exit codes |

## Consequences

**Positive:**
- No spend beyond the credit, and no key on disk.

**Negative:**
- Extraction can lag up to an hour after the credit renews.
- The Keychain path works on macOS only. Linux and CI use the environment.

**Risks:**
- The API changes its credit error text (R-016).

Oldest shell: not applicable. The core runs `security` as a subprocess, not through a shell.

## Related ADRs

- ADR-0008 - related-to
