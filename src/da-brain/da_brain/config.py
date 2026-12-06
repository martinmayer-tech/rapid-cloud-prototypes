"""Settings for da-brain, read from the environment.

Environment variables:

- ``DA_BRAIN_HOME``: the data folder. Default ``~/.da-brain``.
- ``DA_BRAIN_EMBEDDER``: ``azure`` (default) or ``fake``.
- ``DA_BRAIN_AZURE_ENDPOINT``: the Azure OpenAI resource endpoint.
- ``DA_BRAIN_AZURE_DEPLOYMENT``: the deployment name of ``text-embedding-3-small``.
- ``DA_BRAIN_EXTRACTOR``: ``claude`` (default) runs the background memory extractor. ``off`` never
  starts it, so the core reads no API key and makes no call. Any other value raises ``ValueError``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

EMBEDDING_DIMENSIONS = 1536
SOCKET_NAME = "core.sock"
LOCK_NAME = "core.lock"
EXTRACTORS = ("claude", "off")


@dataclass(frozen=True)
class Settings:
    home: Path
    embedder: str = "azure"
    azure_endpoint: str | None = None
    azure_deployment: str | None = None
    dimensions: int = EMBEDDING_DIMENSIONS
    extractor: str = "claude"

    @classmethod
    def from_env(cls) -> Settings:
        home = os.environ.get("DA_BRAIN_HOME") or str(Path.home() / ".da-brain")
        extractor = os.environ.get("DA_BRAIN_EXTRACTOR", "claude")
        if extractor not in EXTRACTORS:
            raise ValueError(f"Unknown extractor {extractor!r}. Set DA_BRAIN_EXTRACTOR to claude or off.")
        return cls(
            home=Path(home).expanduser(),
            embedder=os.environ.get("DA_BRAIN_EMBEDDER", "azure"),
            azure_endpoint=os.environ.get("DA_BRAIN_AZURE_ENDPOINT") or None,
            azure_deployment=os.environ.get("DA_BRAIN_AZURE_DEPLOYMENT") or None,
            extractor=extractor,
        )

    @property
    def db_path(self) -> Path:
        return self.home / "brain.db"

    @property
    def journal_dir(self) -> Path:
        return self.home / "journal"

    @property
    def vault_dir(self) -> Path:
        return self.home / "vault"

    @property
    def pending_dir(self) -> Path:
        return self.home / "pending"

    @property
    def socket_path(self) -> Path:
        return self.home / SOCKET_NAME

    @property
    def lock_path(self) -> Path:
        return self.home / LOCK_NAME

    @property
    def log_path(self) -> Path:
        return self.home / "core.log"

    def ensure_home(self) -> None:
        """Create the data folder at mode 0700, and tighten it if it exists."""
        self.home.mkdir(parents=True, exist_ok=True)
        os.chmod(self.home, 0o700)
