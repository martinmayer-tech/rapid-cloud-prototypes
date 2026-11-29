"""Tests for the Markdown vault (U7, REQ-006)."""

from __future__ import annotations

import os
import stat
from dataclasses import replace
from pathlib import Path

import frontmatter
import pytest

from da_brain.config import Settings
from da_brain.models import MemoryRow
from da_brain.vault import Vault

MEMORY_ID = "0b6c1f0e-8a52-4c1d-9a55-3f1d2c7e9a10"


def make_memory(**overrides: object) -> MemoryRow:
    base = MemoryRow(
        id=MEMORY_ID,
        request_id="req-1",
        created_at="2026-11-28T14:00:00Z",
        updated_at="2026-11-28T14:05:00Z",
        category="fact",
        content="The sky is blue.",
        source_interaction_id=None,
        importance_score=0.7,
        tags=["sky", "colour"],
    )
    return replace(base, **overrides)


@pytest.fixture
def vault(settings: Settings) -> Vault:
    return Vault(settings.vault_dir)


def test_req_006_ac1_write_creates_readable_file(vault: Vault, settings: Settings) -> None:
    memory = make_memory()
    path = vault.write(memory)
    assert path == settings.vault_dir / "memories" / "fact" / f"2026-11-28-{MEMORY_ID}.md"
    assert path == vault.path_for(memory)
    files = list((settings.vault_dir / "memories").rglob("*.md"))
    assert files == [path]
    post = frontmatter.load(path)
    assert post["id"] == MEMORY_ID
    assert post["category"] == "fact"
    assert post["tags"] == ["sky", "colour"]
    assert post["created_at"] == "2026-11-28T14:00:00Z"
    assert post["updated_at"] == "2026-11-28T14:05:00Z"
    assert post["importance_score"] == 0.7
    assert post["source_interaction_id"] is None
    assert post.content == memory.content


def test_req_006_frontmatter_keys_are_exact(vault: Vault) -> None:
    post = frontmatter.load(vault.write(make_memory(source_interaction_id="abc-123")))
    assert set(post.metadata) == {
        "id",
        "category",
        "tags",
        "created_at",
        "updated_at",
        "importance_score",
        "source_interaction_id",
    }
    assert post["source_interaction_id"] == "abc-123"


def test_req_006_ac2_repair_restores_missing_file(vault: Vault) -> None:
    memory = make_memory()
    path = vault.write(memory)
    before = frontmatter.load(path)
    path.unlink()
    assert vault.repair([memory]) == 1
    assert path.exists()
    after = frontmatter.load(path)
    assert after.metadata == before.metadata
    assert after.content == before.content


def test_req_006_ac2_repair_skips_existing_file(vault: Vault) -> None:
    memory = make_memory()
    path = vault.write(memory)
    path.write_text("edited by hand", encoding="utf-8")
    assert vault.repair([memory]) == 0
    assert path.read_text(encoding="utf-8") == "edited by hand"


def test_req_006_repair_counts_only_missing(vault: Vault) -> None:
    first = make_memory()
    second = make_memory(id="11111111-2222-3333-4444-555555555555", category="decision")
    vault.write(first)
    assert vault.repair([first, second]) == 1
    assert vault.path_for(second).exists()


def test_req_006_tricky_content_round_trips(vault: Vault) -> None:
    content = "---\nkey: value\n---\n\nÜñíçødé ✓ 日本語\n- item: [a, b]\n---\nend"
    path = vault.write(make_memory(content=content))
    assert frontmatter.load(path).content == content


def test_req_006_overwrite_replaces_file(vault: Vault) -> None:
    vault.write(make_memory(content="old"))
    path = vault.write(make_memory(content="new"))
    assert frontmatter.load(path).content == "new"


@pytest.mark.parametrize("category", ["../evil", "notes", "", "fact/../x"])
def test_req_006_bad_category_rejected(vault: Vault, category: str) -> None:
    with pytest.raises(ValueError):
        vault.path_for(make_memory(category=category))


@pytest.mark.parametrize("bad_id", ["../../etc/passwd", "a/b", "", "a b", "..", "x\\y"])
def test_req_006_bad_id_rejected(vault: Vault, bad_id: str, settings: Settings) -> None:
    with pytest.raises(ValueError):
        vault.write(make_memory(id=bad_id))
    assert not settings.vault_dir.exists() or not list(settings.vault_dir.rglob("*.md"))


def test_req_006_no_temp_files_remain(vault: Vault) -> None:
    path = vault.write(make_memory())
    assert [p.name for p in path.parent.iterdir()] == [path.name]


def test_req_006_file_and_folder_modes(vault: Vault, settings: Settings) -> None:
    path = vault.write(make_memory())
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(path.parent).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(path.parent.parent).st_mode) == 0o700


def test_req_006_write_does_not_print_content(
    vault: Vault, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    vault.write(make_memory(content="secret-marker-text"))
    out = capsys.readouterr()
    assert "secret-marker-text" not in out.out + out.err + caplog.text


def test_req_006_directory_is_a_path(settings: Settings) -> None:
    assert isinstance(Vault(Path(settings.vault_dir)).path_for(make_memory()), Path)
