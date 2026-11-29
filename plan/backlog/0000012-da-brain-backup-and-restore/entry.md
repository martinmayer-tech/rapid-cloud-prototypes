---
title: "Backlog Entry: 0000012 - da-brain backup and restore"
summary: "Back up the da-brain database and vault, and prove a restore works."
status: "open"
priority: "high"
theme: "da-brain"
---
# Backlog Entry: 0000012 - da-brain backup and restore

**Source feature:** none (human request)

**Source phase:** none (human request)

**Deferral source:** human request

**Date filed:** 2026-11-27

---

## Problem

The da-brain SQLite file and the Markdown vault hold all the human's memories. Nothing backs them up, so a lost disk or a corrupt file on a network share loses the whole brain.

## Suggested Action

- Take consistent snapshots with the SQLite online backup API or `VACUUM INTO`, never a plain file copy of a live database.
- Consider continuous replication with Litestream to Azure Blob Storage or Amazon S3. That needs a dependency row.
- Back up the `vault/` folder beside each snapshot.
- Keep a retention policy, such as daily for 7 days and weekly for 4 weeks.
- Encrypt backups at rest, because they hold personal data.

Done when a test restores a snapshot into an empty data folder and `search_brain` returns the same results as before.

## Why Deferred

The human asked to add backup later. It fits after step 5 of initiative 0000001, once the cloud storage targets exist.
