---
title: "Backlog Entry: 0000002 - Prototype repo scaffold"
summary: "Declare the product and the per-prototype folder layout."
status: "open"
priority: "high"
theme: "repo-setup"
---
# Backlog Entry: 0000002 - Prototype repo scaffold

**Source feature:** none (human request)

**Source phase:** none (human request)

**Deferral source:** human request

**Date filed:** 2026-11-27

---

## Problem

The repo holds rapid prototypes, one per initiative step. It has no `product.yml`, and no repo instruction sets where each prototype lives. The `gate-write` hook blocked the `product.yml` write at P0.

## Suggested Action

- Write `product.yml` with `id: "rapid-cloud-prototypes"`, `versionPolicy: "max-component-version"`, and an empty `components` list.
- Write `ravintio-overrides/instructions/prototype-layout.md`. It sets code and `component.yml` in `src/{id}/`, docs in `docs/{id}/`, and migration proposals in `docs/{id}/migrations/`.

Done when both files exist and `node ravintio-zero/scripts/resume-detect.mjs` reports no product id gap.

## Why Deferred

Charted as step 1 of initiative 0000001.
