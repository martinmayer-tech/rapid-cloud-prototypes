# Baseline failures

Suites that fail on the base commit. P3 reports these as inherited and stops only on other failures.

- `test-0000005-pack-governance.sh`
- `test-0000019-req-005-self-description-check.sh`
- `test-0000027-req-003-005-007-008-governance-docs.sh`
- `test-0000028-req-004-install-refresh-registration.sh`
- `test-0000029-req-001-003-boot-file-regeneration.sh`
- `test-0000031-req-001-rename.sh`
- `test-0000032-req-005-layout-docs-updated.sh`
- `test-0000034-req-003-atomic-settings-writes.sh`
- `test-0000035-req-005-leftover-temp-file.sh`
- `test-0000036-req-005-windows-ci-job.sh`
- `test-0000037-req-001-drop-telemetry-ci-job.sh`
- `test-0000037-req-004-remove-old-folder.sh`
- `test-0000037-req-006-bash-suites-ci-job.sh`
- `test-0000040-req-004-005-park.sh`
- `test-0000042-req-006-phase-guard-and-stale-cites.sh`
- `test-0000042-req-007-product-name-ravintio-zero.sh`
- `test-0000042-req-008-pack-prose.sh`
- `test-0000042-req-009-pack-identifiers.sh`
- `test-0000043-req-009-roadmap-resume-and-prefixes.sh`
- `test-0000043-req-010-merge-carve-out-governance.sh`
- `test-0000151-req-005-setup-write-error-line.sh`
- `test-0000151-req-007-dispatch-model-tiers.sh`
- `test-0000151-req-015-faster-powershell-ci.sh`
- `test-0000160-req-004-brand-prose.sh`
- `test-0000160-req-006-brand-guard.sh`
- `test-0000169-req-006-release-tag-ci-and-ship-flow.sh`
- `test-0000185-req-002-strict-mode-links.sh`
- `test-0000199-req-001-003-reserve-ids-from-counter.sh`
- `test-0000200-req-004-setup-wires-the-stop-hook.sh`
- `test-0000202-req-002-improve-marker.sh`
- `test-0000203-req-002-trigger-and-report.sh`
- `test-0000204-req-003-living-docs.sh`
- `test-0000205-req-005-living-docs-and-counts.sh`
- `test-0000207-req-004-codex-ci-check.sh`
- `test-0000218-req-001-002-skill-owner-banner.sh`
- `test-0000245-req-003-004-repo-skills-and-size-cap.sh`
- `test-0000317-req-001-003-004-rules-ignores-checks.sh`
- `test-0000321-req-003-ci-index-check.sh`
- `test-0000321-req-004-pickup-text.sh`
- `test-0000321-req-005-applied.sh`
- `test-0000355-req-001-codeql-workflow.sh`
- `test-0000378-req-002-003-merge-queue.sh`
- `test-0000379-req-007-worktree-rule.sh`
- `test-0000394-req-001-community-files.sh`
- `test-0000394-req-002-pinned-actions.sh`
- `test-0000397-req-003-ci-uses-source.sh`
- `test-0000409-req-002-workflow-shards.sh`
- `test-0000450-req-004-report-format.sh`
- `test-0000458-req-001-refuse-step-merge.sh`
- `test-0000460-req-001-exact-path-skip.sh`
- `test-0000466-req-001-version-list-complete.sh`
- `test-0000493-req-004-handoff-text.sh`
- `test-0000501-req-001-004-sweep.sh`
- `test-0000503-req-001-003-restart-exit.sh`
- `test-0000509-req-001-003-clear-ready.sh`
- `test-0000511-req-001-003-stop-summary.sh`
- `test-0000519-req-001-ship-removal-command.sh`
- `test-0000534-req-001-003-step-clock.sh`
- `test-0000548-req-001-suite-marker.sh`
- `test-0000558-req-001-concurrency.sh`
- `test-0000562-req-001-003-pack-file-edit-cause.sh`
- `test-0000563-req-001-output-order-cause.sh`
- `test-0000564-req-001-hook-change-cause.sh`
- `test-0000565-req-001-path-move-cause.sh`
- `test-0000566-req-001-history-move-cause.sh`
- `test-0000567-req-001-002-size-cap-frozen-lines.sh`
- `test-0000568-req-001-prose-rewrite-cause.sh`
- `test-0000569-req-001-pack-content-cause.sh`
- `test-0000570-req-001-sibling-copy-line.sh`
- `test-0000571-req-001-skill-wide-grep-pin.sh`
- `test-0000572-req-001-repo-root-helpers.sh`
- `test-0000572-req-002-standard-and-adoption.sh`
- `test-0000573-req-001-unit-report-fields.sh`
- `test-0000577-req-001-diff-reader-cause.sh`
- `test-0000578-req-001-pass-signal-paths.sh`
- `test-0000583-req-001-private-step-temp.sh`
- `regression/test-0000005-pack-governance.sh`
- `regression/test-0000034-req-003-atomic-settings-writes.sh`

## Expected by REQ-006

These suites pass on the base commit. REQ-006 removes `ravintio-zero/component.yml` from `ravintio-zero/version-files.txt`, so they fail by design. The human accepted this on 2026-12-05 (Q-001). P3 reports them as expected and does not stop on them.

- `test-0000378-req-001-version-files.sh`: it pins the pack's shipped list line by line.
- `test-0000420-req-001-optional-version-files.sh`: its AC-3 requires the installed copy in the list.
