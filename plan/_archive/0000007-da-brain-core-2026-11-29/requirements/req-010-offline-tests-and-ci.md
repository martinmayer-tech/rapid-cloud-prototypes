---
title: "Requirement: REQ-010 - Offline tests and CI"
summary: "The test suite runs with no network, and GitHub Actions runs it on every PR."
status: "draft"
version: "0.1.0"
---
# Requirement: REQ-010 - Offline tests and CI

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000007-da-brain-core
**Source:** US-010
**Priority:** must-have

## User Story

As the human, I run the da-brain tests offline and in CI, so that changes stay safe without Azure access.

## Functional Requirements
- `DA_BRAIN_EMBEDDER=fake` selects a deterministic fake embedder. It hashes word tokens into a 1,536-number vector, so texts that share words land close together.
- The test suite sets the fake embedder and a temporary `DA_BRAIN_HOME` for every test.
- One test marked `azure` calls Azure OpenAI. It skips when `DA_BRAIN_AZURE_ENDPOINT` is unset.
- `.github/workflows/da-brain.yml` runs `uv sync` and `uv run pytest -m "not azure"` in `src/da-brain/` on every pull request and on pushes to `main`.

## Acceptance Criteria
- [ ] AC-1: Tests run offline (brief AC-10)
  - Given a machine with no route to Azure OpenAI
  - When `uv run pytest -m "not azure"` runs in `src/da-brain/`
  - Then every test passes, and no test opens a network connection outside the local socket
- [ ] AC-2: CI runs the tests (brief AC-11)
  - Given a pull request that changes `src/da-brain/`
  - When GitHub Actions runs
  - Then the `da-brain` workflow runs the tests and reports their result on the PR

## Dependencies
- All other requirements supply the tests this one runs.
