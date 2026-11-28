"""req-010-offline-tests-and-ci: the harness gives each test its own data folder."""

from __future__ import annotations

import socket
import stat

import pytest

from da_brain.config import Settings
from da_brain.models import InteractionCreate, MemoryCreate


def test_req_010_settings_read_the_test_data_folder(brain_home, settings: Settings) -> None:
    assert settings.home == brain_home
    assert settings.embedder == "fake"
    assert settings.socket_path.name == "core.sock"


def test_req_010_ensure_home_sets_mode_0700(settings: Settings) -> None:
    settings.ensure_home()
    assert stat.S_IMODE(settings.home.stat().st_mode) == 0o700


def test_req_010_network_guard_blocks_outside_hosts() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with pytest.raises(RuntimeError, match="network access blocked"):
            sock.connect(("203.0.113.1", 443))


def test_req_002_memory_model_rejects_an_unknown_category() -> None:
    with pytest.raises(ValueError, match="category"):
        MemoryCreate(content="x", category="other")


def test_req_002_memory_model_lowercases_tags() -> None:
    assert MemoryCreate(content="x", category="fact", tags=["Da-Brain"]).tags == ["da-brain"]


def test_req_003_interaction_model_rejects_a_bad_session_id() -> None:
    with pytest.raises(ValueError, match="session_id"):
        InteractionCreate(request="a", output="b", session_id="bad id")
