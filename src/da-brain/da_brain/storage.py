"""Storage interface: the schema, migrations, and all SQL (U3, ADR-0001).

Only the core service process uses this module (ADR-0002). The schema is in
``docs/da-brain/data-contract.md``. Every write method runs in one transaction.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from da_brain.models import ChunkHit, ChunkInput, InteractionRow, MemoryRow

SCHEMA_VERSION = 1


class Storage:
    """SQLite store with FTS5 and sqlite-vec.

    Contract for U3:

    - ``__init__(db_path, dimensions)`` stores settings and opens nothing.
    - ``connect()`` returns a new connection with write-ahead logging, foreign
      keys on, ``check_same_thread=False``, and sqlite-vec loaded. If the
      extension fails to load, set ``self.vector_backend = "python"`` and keep
      vectors in a plain table, with cosine similarity in Python (risk R-001).
      Otherwise ``self.vector_backend = "sqlite-vec"``.
    - ``migrate()`` creates the schema if missing and returns the schema
      version. A second call changes nothing.
    - ``store_memory`` and ``store_interaction`` insert the row, its chunks,
      their FTS rows, and the vectors of embedded chunks, in one transaction.
      If ``request_id`` exists already, they insert nothing and return the
      existing row id.
    """

    def __init__(self, db_path: Path, dimensions: int = 1536) -> None:
        raise NotImplementedError

    def connect(self) -> sqlite3.Connection:
        raise NotImplementedError

    def migrate(self) -> int:
        raise NotImplementedError

    def schema_version(self) -> int:
        raise NotImplementedError

    def store_memory(self, request_id: str, memory_id: str, created_at: str, category: str,
                     content: str, tags: list[str], importance_score: float,
                     source_interaction_id: str | None, chunks: list[ChunkInput]) -> str:
        raise NotImplementedError

    def store_interaction(self, request_id: str, interaction_id: str, session_id: str,
                          timestamp: str, user_request: str, assistant_output: str,
                          tags: list[str], chunks: list[ChunkInput]) -> str:
        raise NotImplementedError

    def find_by_request(self, request_id: str) -> tuple[str, str] | None:
        """Return ``(owner_type, row_id)`` for a stored request id, or None."""
        raise NotImplementedError

    def unembedded_chunks(self, limit: int = 100) -> list[tuple[int, str]]:
        """Return ``(chunk_id, text)`` for chunks with no embedding."""
        raise NotImplementedError

    def set_chunk_embedding(self, chunk_id: int, vector: list[float], model: str) -> None:
        raise NotImplementedError

    def keyword_search(self, query: str, limit: int) -> list[ChunkHit]:
        """FTS5 search. Quote each query word so FTS syntax in user text never errors."""
        raise NotImplementedError

    def vector_search(self, vector: list[float], limit: int) -> list[ChunkHit]:
        raise NotImplementedError

    def get_memory(self, memory_id: str) -> MemoryRow | None:
        raise NotImplementedError

    def get_interaction(self, interaction_id: str) -> InteractionRow | None:
        raise NotImplementedError

    def recent_memories(self, limit: int = 10) -> list[MemoryRow]:
        """Newest first by ``created_at``."""
        raise NotImplementedError

    def project_memories(self, limit: int = 20) -> list[MemoryRow]:
        """Category ``project``, newest first."""
        raise NotImplementedError

    def all_memories(self) -> list[MemoryRow]:
        raise NotImplementedError

    def count_rows(self) -> dict[str, int]:
        """Return counts for ``interactions``, ``memories``, and ``chunks``."""
        raise NotImplementedError
