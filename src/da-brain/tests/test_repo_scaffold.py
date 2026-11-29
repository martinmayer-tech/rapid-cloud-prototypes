"""req-001-repo-scaffold: product id, prototype layout, and the prose baseline."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]


def test_req_001_product_yml_declares_the_product_id() -> None:
    text = (REPO / "product.yml").read_text()
    assert 'id: "rapid-cloud-prototypes"' in text
    assert "src/da-brain/component.yml" in text


def test_req_001_layout_instruction_names_the_prototype_folders() -> None:
    text = (REPO / "ravintio-overrides/instructions/prototype-layout.md").read_text()
    for path in ("src/{id}/", "docs/{id}/", "docs/{id}/migrations/"):
        assert path in text


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_req_001_backlog_index_passes_the_prose_check() -> None:
    assert (REPO / "plan/state/prose-baseline.json").is_file()
    result = subprocess.run(
        ["node", "ravintio-zero/scripts/prose-check.mjs", "check", "--files", "plan/backlog/index.md"],
        cwd=REPO, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
