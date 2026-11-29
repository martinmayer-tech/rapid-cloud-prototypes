---
title: "Requirement: REQ-005 - Recent context resource"
summary: "The brain://recent-context resource returns recent memories and active projects."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-005 - Recent context resource

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-005
**Priority:** should-have

## User Story

As a Claude user, I let Claude read my last 10 memories and active projects first, so that it starts with context.

## Functional Requirements
- The MCP resource `brain://recent-context` calls `GET /v1/recent-context`.
- The response holds the 10 most recent memories by `created_at`, newest first.
- It also holds every memory with category `project`, newest first, up to 20.
- The resource renders both lists as Markdown text.

## Acceptance Criteria
- [ ] AC-1: Recent memories and projects returned (brief AC-7)
  - Given a brain with 15 memories, 3 of them with category `project`
  - When a client reads `brain://recent-context`
  - Then it lists the 10 newest memories, newest first
  - And it lists all 3 project memories
- [ ] AC-2: Empty brain
  - Given a new brain with no memories
  - When a client reads `brain://recent-context`
  - Then it returns text that says the brain holds no memories yet, with no error

## Dependencies
- REQ-009 (core service), REQ-002
