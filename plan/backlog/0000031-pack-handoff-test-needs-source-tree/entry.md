---
title: "Backlog Entry: 0000031 - Pack handoff test needs the source tree"
summary: "A pack suite fails in any consumer repo that has a product.yml."
status: "open"
priority: "low"
theme: "pack-upstream"
---
# Backlog Entry: 0000031 - Pack handoff test needs the source tree

**Source feature:** 0000007-da-brain-core

**Source phase:** P3

**Deferral source:** discovered mid-flight

**Date filed:** 2026-11-29

---

## Problem

`ravintio-zero/tests/test-0000493-req-004-handoff-text.sh` finds the repo root through `repo_root`, which looks for `product.yml`. It then compares `src/ravintio-zero/` with `ravintio-zero/`. Only the pack's own repo holds `src/ravintio-zero/`. Any consumer repo with a `product.yml` fails AC-3 of the suite. Before 0000007, this repo had no `product.yml`, so both paths were empty and the compare passed by accident.

## Suggested Action

Report it to the RAVINTIO Zero pack upstream. The suite should skip AC-3 when `src/ravintio-zero/` is absent, as the other two-tree suites do through `pack_tree_src`.

## Why Deferred

The fix is a pack edit, outside this repo's component paths. A pack update replaces the vendored tests. The human accepted the suite as inherited on 2026-11-29.
