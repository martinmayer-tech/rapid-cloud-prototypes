"""Shared test setup for da-brain (REQ-010).

Every test gets a fresh data folder, the fake embedder, the extractor switched off, and a network guard
that blocks TCP and UDP connections to anything but the loopback address.
Unix sockets stay allowed, because the core API runs on one.
"""

from __future__ import annotations

import socket
from pathlib import Path

import pytest

from da_brain.config import Settings

_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex


def _guard(sock: socket.socket, address) -> None:
    if sock.family in (socket.AF_INET, socket.AF_INET6):
        host = address[0] if isinstance(address, tuple) else str(address)
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise RuntimeError("network access blocked in tests")


@pytest.fixture(autouse=True)
def no_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.node.get_closest_marker("azure"):
        return

    def connect(self, address):
        _guard(self, address)
        return _real_connect(self, address)

    def connect_ex(self, address):
        _guard(self, address)
        return _real_connect_ex(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)


@pytest.fixture
def brain_home(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A fresh data folder. The path stays short, because a Unix socket path
    must stay under about 100 characters."""
    home = Path(tmp_path_factory.mktemp("b", numbered=True))
    monkeypatch.setenv("DA_BRAIN_HOME", str(home))
    monkeypatch.setenv("DA_BRAIN_EMBEDDER", "fake")
    # No test core reads the human's Keychain or calls the API. Subprocess cores inherit this.
    monkeypatch.setenv("DA_BRAIN_EXTRACTOR", "off")
    monkeypatch.delenv("DA_BRAIN_AZURE_ENDPOINT", raising=False)
    monkeypatch.delenv("DA_BRAIN_AZURE_DEPLOYMENT", raising=False)
    return home


@pytest.fixture
def settings(brain_home: Path) -> Settings:
    return Settings.from_env()


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    import os

    if os.environ.get("DA_BRAIN_AZURE_ENDPOINT"):
        return
    skip = pytest.mark.skip(reason="DA_BRAIN_AZURE_ENDPOINT is not set")
    for item in items:
        if item.get_closest_marker("azure"):
            item.add_marker(skip)
