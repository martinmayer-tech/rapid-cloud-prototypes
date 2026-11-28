"""Embedder interface and chunking (U4, ADR-0004).

Backends:

- ``AzureEmbedder``: Azure OpenAI ``text-embedding-3-small`` through the
  ``openai`` SDK, with Entra ID tokens from ``azure-identity``. No API key.
- ``FakeEmbedder``: deterministic and offline, for tests. It hashes word
  tokens into a vector, so texts that share words land close together.
"""

from __future__ import annotations

from typing import Protocol

from da_brain.config import Settings


class EmbeddingError(Exception):
    """The embedder could not produce vectors. The message holds no input text."""


class Embedder(Protocol):
    model: str
    dimensions: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in order. Raise EmbeddingError on failure."""
        ...


class FakeEmbedder:
    """Contract for U4: ``model = "fake-hash-v1"``, unit-length vectors of
    ``dimensions`` numbers, the same output for the same input every run."""

    def __init__(self, dimensions: int = 1536) -> None:
        raise NotImplementedError

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


class AzureEmbedder:
    """Contract for U4: ``model = "text-embedding-3-small"``. Builds an
    ``openai.AzureOpenAI`` client with ``azure_ad_token_provider`` from
    ``azure.identity.get_bearer_token_provider(DefaultAzureCredential(),
    "https://cognitiveservices.azure.com/.default")``. Wraps every SDK or auth
    failure in EmbeddingError. Builds the client lazily on first use."""

    def __init__(self, endpoint: str, deployment: str, dimensions: int = 1536) -> None:
        raise NotImplementedError

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


def make_embedder(settings: Settings) -> Embedder:
    """Return FakeEmbedder for ``fake``. For ``azure``, return AzureEmbedder, or
    an embedder whose ``embed`` raises EmbeddingError when the endpoint or
    deployment is missing."""
    raise NotImplementedError


def chunk_text(text: str, max_words: int = 300, overlap: int = 40) -> list[str]:
    """Split text into overlapping chunks of at most ``max_words`` words.

    About 300 words is about 400 tokens. Short text returns one chunk. Empty or
    blank text returns an empty list.
    """
    raise NotImplementedError
