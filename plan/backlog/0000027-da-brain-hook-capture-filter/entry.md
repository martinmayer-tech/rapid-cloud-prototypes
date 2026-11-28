---
title: "Backlog Entry: 0000027 - da-brain hook capture filter"
summary: "Let the human filter or opt out of hook capture, and expire pending prompts."
status: "open"
priority: "high"
theme: "da-brain"
---
# Backlog Entry: 0000027 - da-brain hook capture filter

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-28

---

## Problem

Security findings S-002 and S-013. The Claude Code hooks store every prompt and answer verbatim (`src/da-brain/da_brain/hook.py`). Nothing filters secrets, and no project can opt out. The text also goes to Azure OpenAI for embedding. Pending prompt files in `pending/` never expire, and a prompt stays there after a 422.

## Suggested Action

Add a secret pattern filter before the hook sends text, and a per-project opt-out file. Delete pending files older than a day at each hook run.

## Why Deferred

The hooks are opt-in, and the run guide tells the human what they capture. A filter needs its own design and tests.
