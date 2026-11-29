"""req-004-search-brain and risk R-004: an Azure sign-in failure logs a hint that names az login."""

from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest
from azure.core.exceptions import ClientAuthenticationError

from da_brain.embedder import AzureEmbedder, EmbeddingAuthError, EmbeddingError
from da_brain.journal import Journal
from da_brain.storage import Storage
from da_brain.vault import Vault
from da_brain.writer import Writer

SENTINEL = "sentinel-text-9f3a"


class _FailingCreate:
    def __init__(self, exc: Exception) -> None:
        self._exc = exc

    def create(self, **_: object) -> None:
        raise self._exc


def _embedder_raising(exc: Exception) -> AzureEmbedder:
    embedder = AzureEmbedder("https://example.invalid/", "deployment")
    embedder._client = SimpleNamespace(embeddings=_FailingCreate(exc))
    return embedder


def test_req_004_sign_in_failure_raises_the_auth_error() -> None:
    embedder = _embedder_raising(ClientAuthenticationError("token expired"))
    with pytest.raises(EmbeddingAuthError):
        embedder.embed(["hello"])


def test_req_004_auth_error_is_still_an_embedding_error() -> None:
    assert issubclass(EmbeddingAuthError, EmbeddingError)


def test_req_004_other_failures_stay_plain_embedding_errors() -> None:
    embedder = _embedder_raising(TimeoutError("slow"))
    with pytest.raises(EmbeddingError) as caught:
        embedder.embed(["hello"])
    assert not isinstance(caught.value, EmbeddingAuthError)


class _AuthFailingEmbedder:
    model = "text-embedding-3-small"
    dimensions = 8

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingAuthError("Azure sign-in failed (ClientAuthenticationError).")


def test_req_004_writer_logs_a_hint_that_names_az_login(settings, caplog: pytest.LogCaptureFixture) -> None:
    settings.ensure_home()
    storage = Storage(settings.db_path, dimensions=8)
    storage.migrate()
    journal = Journal(settings.journal_dir)
    writer = Writer(storage, _AuthFailingEmbedder(), journal, Vault(settings.vault_dir))
    entry = journal.append("00000000-0000-4000-8000-000000000001", "interaction", "2026-11-28T00:00:00Z",
                           {"request": SENTINEL, "output": SENTINEL, "session_id": "s1", "tags": []})
    with caplog.at_level(logging.WARNING, logger="da_brain"):
        writer.start()
        writer.submit(entry)
        assert writer.drain(10)
        writer.stop()
    storage.close()
    text = caplog.text
    assert "az login" in text
    assert SENTINEL not in text
    assert storage.count_rows()["interactions"] == 1
