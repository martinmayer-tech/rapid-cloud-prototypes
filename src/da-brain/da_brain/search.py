"""Hybrid search and recent context (U6, REQ-004, REQ-005, ADR-0005)."""

from __future__ import annotations

from typing import Any

from da_brain.embedder import Embedder
from da_brain.storage import Storage

RRF_K = 60
CANDIDATES = 50


def hybrid_search(storage: Storage, embedder: Embedder, query: str, limit: int = 10) -> dict[str, Any]:
    """Return ``{"results": [...], "vector": bool}`` per the OpenAPI ``SearchResponse``.

    Contract for U6:

    - Keyword hits from ``storage.keyword_search(query, CANDIDATES)``.
    - Vector hits from ``storage.vector_search(embedder.embed([query])[0], CANDIDATES)``.
      If the embedder raises EmbeddingError, skip vectors and set ``vector`` False.
    - Score each owner row by the sum of ``1 / (RRF_K + rank)`` over both lists,
      taking the best chunk rank per row in each list.
    - Each result: ``type``, ``id``, ``timestamp`` (memory ``created_at`` or
      interaction ``timestamp``), ``snippet`` (first 300 characters), ``score``,
      and ``category`` (memories only, else None). Highest score first, ties by
      newer timestamp, cut to ``limit``.
    """
    raise NotImplementedError


def recent_context(storage: Storage) -> dict[str, Any]:
    """Return ``{"recent": [...10 newest], "projects": [...up to 20]}`` per the
    OpenAPI ``RecentContext``. Each memory: id, created_at, category, content, tags."""
    raise NotImplementedError


def render_recent_context(context: dict[str, Any]) -> str:
    """Render recent context as Markdown. An empty brain renders a line saying
    the brain holds no memories yet."""
    raise NotImplementedError
