---
title: "Backlog Entry: 0000030 - da-brain config and supply chain hardening"
summary: "Harden configuration and the CI supply chain."
status: "open"
priority: "low"
theme: "da-brain"
---
# Backlog Entry: 0000030 - da-brain config and supply chain hardening

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-28

---

## Problem

Security findings S-008, S-010, S-011, S-012, and S-014. Nothing validates `DA_BRAIN_HOME`, and `ensure_home` tightens an existing folder. Nothing validates the Azure endpoint either. The Claude configs run `uv run` without `--locked`. CI has no dependency audit or secret scan, and installs uv with no hash. Vault and journal writes follow symlinks, and the id pattern accepts a trailing newline.

## Suggested Action

Validate `DA_BRAIN_HOME` and the endpoint. Add `--locked` to the configs. Add `pip-audit` and Dependabot to CI, and pin uv by hash. Use `fullmatch` for ids and `O_NOFOLLOW` for opens.

## Why Deferred

Each item is low severity on a single-user Mac. Grouped so one release can harden them together.
