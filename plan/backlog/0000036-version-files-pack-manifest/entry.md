---
title: "Backlog Entry: 0000036 - Version file list holds the pack manifest"
summary: "A consumer repo's version check reads the vendored pack's own version."
status: "open"
priority: "high"
theme: "pack-upstream"
---
# Backlog Entry: 0000036 - Version file list holds the pack manifest

**Source feature:** 0000007-da-brain-core

**Source phase:** P4

**Deferral source:** human request

**Date filed:** 2026-11-29

---

## Problem

`ravintio-zero/version-files.txt` lists `ravintio-zero/component.yml` as a required version file. In the pack's own repo the pack is the product, so that is right. In a consumer repo the product version differs from the pack version. Ship Step 6 then fails `version-files.mjs check`. In 0000007 the product was 0.1.0 and the vendored pack was 0.152.0. Running `version-files.mjs set` would write the product version into the pack manifest and misstate the pack.

## Suggested Action

Two parts, both from the human's decision on 2026-11-29:

1. Upstream in `RAVINTIO/ravintio-zero`: mark `ravintio-zero/component.yml` optional with `? `, or let a consumer repo supply its own list, so the next pack version fixes it. File this text as a backlog entry in Zero. This session could not push there, because the RAVINTIO organisation has no Claude GitHub App installed.
2. Here, in the next da-brain feature run: remove `ravintio-zero/component.yml` from `ravintio-zero/version-files.txt` with no version change. List `ravintio-zero/` in that design's Component Paths. Then run the setup refresh and `version-files.mjs check`.

## Why Deferred

`gate-write` blocks the local edit once ship archives the design. The human chose the next feature run for it.
