"""Embedder interface and chunking (U4, ADR-0004).

Backends:

- ``AzureEmbedder``: Azure OpenAI ``text-embedding-3-small`` through the
  ``openai`` SDK, with Entra ID tokens from ``azure-identity``. No API key.
- ``FakeEmbedder``: deterministic and offline, for tests. It hashes word
  tokens into a vector, so texts that share words land close together.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Protocol

from da_brain.config import EMBEDDING_DIMENSIONS, Settings

# The GA Azure OpenAI data-plane version. The SDK needs one, even with Entra ID.
AZURE_API_VERSION = "2024-10-21"
AZURE_MODEL = "text-embedding-3-small"
AZURE_SCOPE = "https://cognitiveservices.azure.com/.default"
FAKE_MODEL = "fake-hash-v1"

_WORD = re.compile(r"\w+")


class EmbeddingError(Exception):
    """The embedder could not produce vectors. The message holds no input text."""


class EmbeddingAuthError(EmbeddingError):
    """Azure refused the sign-in, for example after the az login session ended."""


# Shown in logs when Azure sign-in fails (risk R-004).
AZ_LOGIN_HINT = "Azure sign-in failed. Run az login, then check the role on the Azure OpenAI resource."

_AUTH_ERROR_NAMES = frozenset({
    "ClientAuthenticationError",
    "CredentialUnavailableError",
    "AuthenticationError",
    "PermissionDeniedError",
})


def _is_auth_failure(exc: BaseException) -> bool:
    """True when the error, or an error it wraps, is a sign-in or permission failure."""
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if any(cls.__name__ in _AUTH_ERROR_NAMES for cls in type(current).__mro__):
            return True
        current = current.__cause__ or current.__context__
    return False


class Embedder(Protocol):
    model: str
    dimensions: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in order. Raise EmbeddingError on failure."""
        ...


class FakeEmbedder:
    """An offline embedder for tests.

    It hashes each lowercase word into one slot of the vector, with a sign.
    Texts that share words share slots, so they land close together. The hash
    is ``hashlib``, never ``hash()``, so output is the same in every process.
    Text with no words maps to one fixed slot, so every vector has unit length.
    """

    model = FAKE_MODEL

    def __init__(self, dimensions: int = EMBEDDING_DIMENSIONS) -> None:
        if dimensions < 1:
            raise ValueError("dimensions must be at least 1")
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = _WORD.findall(text.lower()) or [""]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            slot = int.from_bytes(digest[:8], "big") % self.dimensions
            vector[slot] += 1.0 if digest[8] & 1 else -1.0
        length = math.sqrt(sum(x * x for x in vector))
        if length == 0.0:
            # Opposite signs on one slot can cancel. Fall back to a fixed slot.
            vector[0] = 1.0
            return vector
        return [x / length for x in vector]


class AzureEmbedder:
    """Azure OpenAI ``text-embedding-3-small`` with Entra ID sign-in and no API key.

    The client builds on first use, so a missing login fails at embed time and
    not at start. The ``dimensions`` argument goes to the service only when it
    differs from 1536, the model's native size. Every SDK or auth failure
    becomes EmbeddingError. The message holds the error type and never the
    input text, because SDK messages can echo the request.
    """

    model = AZURE_MODEL

    def __init__(self, endpoint: str, deployment: str, dimensions: int = EMBEDDING_DIMENSIONS) -> None:
        self.endpoint = endpoint
        self.deployment = deployment
        self.dimensions = dimensions
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                import azure.identity
                import openai

                provider = azure.identity.get_bearer_token_provider(
                    azure.identity.DefaultAzureCredential(), AZURE_SCOPE
                )
                self._client = openai.AzureOpenAI(
                    azure_endpoint=self.endpoint,
                    azure_ad_token_provider=provider,
                    api_version=AZURE_API_VERSION,
                )
            except Exception as exc:  # noqa: BLE001 - ADR-0004: every setup failure becomes EmbeddingError
                raise EmbeddingError(
                    f"Azure sign-in or client setup failed ({type(exc).__name__})."
                ) from None
        return self._client

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        client = self._get_client()
        options: dict[str, int] = {}
        if self.dimensions != EMBEDDING_DIMENSIONS:
            options["dimensions"] = self.dimensions
        try:
            response = client.embeddings.create(model=self.deployment, input=texts, **options)
            items = list(response.data)
            if items and all(getattr(i, "index", None) is not None for i in items):
                items.sort(key=lambda i: i.index)
            vectors = [list(i.embedding) for i in items]
        except Exception as exc:  # noqa: BLE001 - ADR-0004: every SDK failure becomes EmbeddingError
            if _is_auth_failure(exc):
                raise EmbeddingAuthError(f"Azure sign-in failed ({type(exc).__name__}).") from None
            raise EmbeddingError(f"Azure embedding call failed ({type(exc).__name__}).") from None
        if len(vectors) != len(texts):
            raise EmbeddingError("Azure returned a different number of vectors than texts.")
        return vectors


class _UnconfiguredAzureEmbedder:
    """Stands in for AzureEmbedder when a setting is missing. Every embed fails."""

    model = AZURE_MODEL

    def __init__(self, missing: str, dimensions: int) -> None:
        self.missing = missing
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingError(f"The Azure embedder needs {self.missing}, which is not set.")


def make_embedder(settings: Settings) -> Embedder:
    """Return FakeEmbedder for ``fake``. For ``azure``, return AzureEmbedder, or
    an embedder whose ``embed`` raises EmbeddingError when the endpoint or
    deployment is missing. Raise ValueError for any other value."""
    if settings.embedder == "fake":
        return FakeEmbedder(settings.dimensions)
    if settings.embedder == "azure":
        if not settings.azure_endpoint:
            return _UnconfiguredAzureEmbedder("DA_BRAIN_AZURE_ENDPOINT", settings.dimensions)
        if not settings.azure_deployment:
            return _UnconfiguredAzureEmbedder("DA_BRAIN_AZURE_DEPLOYMENT", settings.dimensions)
        return AzureEmbedder(settings.azure_endpoint, settings.azure_deployment, settings.dimensions)
    raise ValueError(
        f"Unknown embedder {settings.embedder!r}. Set DA_BRAIN_EMBEDDER to azure or fake."
    )


def chunk_text(text: str, max_words: int = 300, overlap: int = 40) -> list[str]:
    """Split text into overlapping chunks of at most ``max_words`` words.

    About 300 words is about 400 tokens. Short text returns one chunk. Empty or
    blank text returns an empty list. Consecutive chunks share ``overlap``
    words. Raise ValueError unless ``0 <= overlap < max_words``.
    """
    if max_words < 1 or overlap < 0 or overlap >= max_words:
        raise ValueError("Need max_words >= 1 and 0 <= overlap < max_words.")
    words = text.split()
    if not words:
        return []
    if len(words) <= max_words:
        return [text.strip()]
    step = max_words - overlap
    chunks: list[str] = []
    start = 0
    while True:
        chunks.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            return chunks
        start += step
