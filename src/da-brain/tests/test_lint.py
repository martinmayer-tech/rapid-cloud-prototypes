"""req-005-python-lint: ruff passes locally and runs in the da-brain CI workflow."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

PROJECT = Path(__file__).resolve().parents[1]
REPO = PROJECT.parents[1]


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")
def test_req_005_ruff_check_passes() -> None:
    result = subprocess.run(
        ["uv", "run", "--frozen", "ruff", "check"],
        cwd=PROJECT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_req_005_ci_runs_ruff_before_the_tests() -> None:
    workflow = yaml.safe_load((REPO / ".github/workflows/da-brain.yml").read_text())
    commands = [step.get("run", "") for step in workflow["jobs"]["test"]["steps"]]
    lint = next(i for i, command in enumerate(commands) if "uv run ruff check" in command)
    tests = next(i for i, command in enumerate(commands) if "uv run pytest" in command)
    assert lint < tests


def test_req_005_ruff_config_is_declared() -> None:
    text = (PROJECT / "pyproject.toml").read_text()
    assert "[tool.ruff]" in text
    assert "[tool.ruff.lint]" in text
