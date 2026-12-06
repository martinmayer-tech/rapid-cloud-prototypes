"""req-006-pipeline-fixes: the version check skips the vendored pack, and edited PRs re-run checks."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_req_006_version_check_passes_and_keeps_the_pack_version() -> None:
    result = subprocess.run(
        ["node", "ravintio-zero/scripts/version-files.mjs", "check"],
        cwd=REPO, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'version: "0.152.0"' in (REPO / "ravintio-zero/component.yml").read_text()


def test_req_006_version_list_omits_the_vendored_pack_manifest() -> None:
    lines = (REPO / "ravintio-zero/version-files.txt").read_text().splitlines()
    assert "ravintio-zero/component.yml" not in lines


def test_req_006_ravintio_workflow_runs_on_edited_pull_requests() -> None:
    workflow = yaml.safe_load((REPO / ".github/workflows/ravintio.yml").read_text())
    # PyYAML reads the bare key "on" as the boolean True.
    triggers = workflow.get("on", workflow.get(True))
    assert "edited" in triggers["pull_request"]["types"]
