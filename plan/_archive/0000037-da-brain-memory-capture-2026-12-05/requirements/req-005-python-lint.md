---
title: "Requirement: REQ-005 - Python lint"
summary: "ruff runs in development and in the da-brain CI workflow."
status: "draft"
version: "0.2.0"
---
# Requirement: REQ-005 - Python lint

**Skill:** [plan](../skills/ravintio-plan/SKILL.md)
**Feature:** 0000037-da-brain-memory-capture
**Source:** US-005
**Priority:** should-have

## User Story

As the human, I run lint in development and CI, so that style defects never reach validation.

## Functional Requirements
- `ruff` joins the `dev` dependency group in `src/da-brain/pyproject.toml`, pinned with `~=`, and `uv.lock` updates.
- `[tool.ruff]` sets `target-version` `py312` and `line-length` 120. `[tool.ruff.lint]` selects `E`, `F`, `W`, `I`, `B`, and `UP`.
- `.github/workflows/da-brain.yml` runs `uv run ruff check` in `src/da-brain` before `pytest`.
- `.gitignore` excludes `src/da-brain/.ruff_cache/`.

## Acceptance Criteria
- [ ] AC-1: Lint passes and runs in CI (brief AC-11)
  - Given the release 2 code
  - When `uv run ruff check` runs in `src/da-brain`
  - Then it exits 0
  - And `da-brain.yml` holds a step that runs `uv run ruff check` before the test step

## Dependencies
- None
