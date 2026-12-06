---
title: "Backlog Entry: 0000050 - Standing permission for the P3 dependency audit"
summary: "P3 could not run pip-audit, because the session permission check refused it."
status: "open"
priority: "medium"
theme: "pipeline"
---
# Backlog Entry: 0000050 - Standing permission for the P3 dependency audit

**Source feature:** 0000037-da-brain-memory-capture

**Source phase:** P4

**Deferral source:** retrospective action

**Date filed:** 2026-12-06

---

## Problem

Source: `plan/retrospectives/0000037-da-brain-memory-capture-2026-12-06.md`. The P3 security review needs a known-CVE scan of the lock file. The session permission check refused `pip-audit` twice, so 0.2.0 shipped without the scan. Release 0.1.0 ran the same audit without trouble.

## Suggested Action

Add a project permission rule that allows `uvx pip-audit` against an exported requirements file. Alternatively, run the audit as a CI step in `.github/workflows/da-brain.yml`, so it no longer depends on a session decision.

## Why Deferred

A permission rule or a new CI step needs the human's approval.
