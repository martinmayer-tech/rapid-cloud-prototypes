---
title: "Requirement: REQ-002 - Key provider and credit safety"
summary: "The key comes from the Keychain or the environment, and extraction pauses with no key or on a credit error."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-002 - Key provider and credit safety

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-002
**Priority:** must-have

## User Story

As the human, I rely on extraction to stop when the Max API credit runs out, so that I pay nothing extra.

## Functional Requirements
- The key provider runs `security find-generic-password -s da-brain -a anthropic -w` with a 5-second timeout. On a non-zero exit, a missing command, or a timeout, it reads `ANTHROPIC_API_KEY`. It returns `None` when neither holds a key.
- The key lives only in memory. No log line, error message, exception text, or vault file holds it.
- With no key, the extractor sets every `pending` interaction to `paused` and logs `extraction_paused` with reason `no_key`. A 401 or 403 does the same with reason `auth`.
- A credit error sets every `pending` interaction `paused` and logs `extraction_paused` with reason `credit`. Three responses count as a credit error:
  - any HTTP 402, including the linked organisation's `linked_organization_spend_limit_reached`
  - HTTP 429 whose `error_code` or message names a spend limit
  - HTTP 400 `invalid_request_error` whose message says the credit balance is too low
- After a pause, the extractor makes no API call for 1 hour. Then it sets every `paused` interaction back to `pending` and reads the key again. The first call acts as the probe. A second credit error pauses them all again, so a failed probe costs one call.
- The client sets `max_retries` to 2, so one interaction makes at most 3 requests.

## Acceptance Criteria
- [ ] AC-1: Pause and resume (brief AC-3)
  - Given a stub client that raises the exact 402 `billing_error` body and then the 400 "credit balance is too low" body
  - When a client logs two interactions
  - Then both stay stored with status `paused`, and no further call happens within the hour
  - And when a fake clock passes 1 hour and the stub succeeds, both reach `done`
- [ ] AC-2: Key order (brief AC-4)
  - Given a fake `security` command that prints a key, then one that exits 44
  - When the key provider runs with `ANTHROPIC_API_KEY` set to a different value
  - Then it returns the Keychain key first, and the environment key second
  - And with neither, it returns `None` and the extractor pauses with reason `no_key`
- [ ] AC-3: No key in logs (security NFR)
  - Given a sentinel key from the fake `security` command
  - When an extraction succeeds, fails, and pauses
  - Then no line of `core.log` and no exception text holds the sentinel

## Dependencies
- REQ-001 for the extractor loop.
