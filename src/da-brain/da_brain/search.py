"""Hybrid search and recent context (U6, REQ-004, REQ-005, ADR-0005)."""

from __future__ import annotations

import re
from typing import Any

from da_brain.embedder import Embedder, EmbeddingError
from da_brain.models import ChunkHit, MemoryRow
from da_brain.storage import Storage

RRF_K = 60
CANDIDATES = 50
MAX_LIMIT = 50
SNIPPET_CHARS = 300
RECENT_LIMIT = 10
PROJECT_LIMIT = 20

_WORD = re.compile(r"\w+")


def hybrid_search(storage: Storage, embedder: Embedder, query: str, limit: int = 10, *,
                  expand: bool = False, hops: int = 2) -> dict[str, Any]:
    """Return ``{"results": [...], "vector": bool}`` per the OpenAPI ``SearchResponse``.

    Keyword and vector hits merge by reciprocal rank fusion. Each owner row
    scores ``1 / (RRF_K + rank)`` per list, using its best chunk rank. If the
    query has no words, or the embedder fails, only keyword hits count and
    ``vector`` is False. ``limit`` is clamped to 1 through 50.

    Every result carries ``hops`` and ``via``: 0 and ``[]`` for a direct hit.
    With ``expand``, memories linked to the direct memory hits through shared
    entities, up to ``hops`` steps (1 through 3), follow the direct hits with
    score 0.0, until ``limit`` results. A ``hops`` outside 1 through 3 raises
    ``ValueError`` naming ``hops``.
    """
    limit = max(1, min(MAX_LIMIT, limit))
    if expand and not 1 <= hops <= 3:
        raise ValueError("hops: must be between 1 and 3")
    if not _WORD.search(query):
        return {"results": [], "vector": False}

    keyword_hits = storage.keyword_search(query, CANDIDATES)
    vector_hits: list[ChunkHit] = []
    used_vector = False
    try:
        vector_hits = storage.vector_search(embedder.embed([query])[0], CANDIDATES)
        used_vector = True
    except EmbeddingError:
        pass

    scores: dict[tuple[str, str], float] = {}
    for hits in (keyword_hits, vector_hits):
        for key, rank in _best_rank_per_row(hits).items():
            scores[key] = scores.get(key, 0.0) + 1.0 / (RRF_K + rank)

    results = [r for key, score in scores.items() if (r := _result(storage, key, score))]
    results.sort(key=lambda r: r["timestamp"], reverse=True)
    results.sort(key=lambda r: r["score"], reverse=True)
    results = results[:limit]
    if expand:
        results += _expanded_results(storage, results, limit, hops)
    return {"results": results, "vector": used_vector}


def _expanded_results(storage: Storage, direct: list[dict[str, Any]], limit: int,
                      hops: int) -> list[dict[str, Any]]:
    """Memories reached through shared entities from the direct memory hits, nearest first."""
    seeds = [r["id"] for r in direct if r["type"] == "memory"]
    room = limit - len(direct)
    expanded: list[dict[str, Any]] = []
    for hit in storage.expand_memories(seeds, hops)[:max(room, 0)]:
        memory = storage.get_memory(hit.memory_id)
        if memory is not None:
            expanded.append(_memory_result(memory, 0.0, hit.hops, hit.via))
    return expanded


def _best_rank_per_row(hits: list[ChunkHit]) -> dict[tuple[str, str], int]:
    """Collapse chunk hits to owner rows, keeping the lowest rank of each row."""
    best: dict[tuple[str, str], int] = {}
    for hit in hits:
        key = (hit.owner_type, hit.owner_id)
        if key not in best or hit.rank < best[key]:
            best[key] = hit.rank
    return best


def _result(storage: Storage, key: tuple[str, str], score: float) -> dict[str, Any] | None:
    """Build one result dict, or None if the owner row no longer exists."""
    owner_type, owner_id = key
    if owner_type == "memory":
        memory = storage.get_memory(owner_id)
        if memory is None:
            return None
        return _memory_result(memory, score)
    interaction = storage.get_interaction(owner_id)
    if interaction is None:
        return None
    text = f"{interaction.user_request} {interaction.assistant_output}"
    return {"type": "interaction", "id": interaction.id, "timestamp": interaction.timestamp,
            "snippet": text[:SNIPPET_CHARS], "score": float(score), "category": None,
            "hops": 0, "via": [], "origin": "logged"}


def _memory_result(memory: MemoryRow, score: float, hops: int = 0,
                   via: list[str] | None = None) -> dict[str, Any]:
    return {"type": "memory", "id": memory.id, "timestamp": memory.created_at,
            "snippet": memory.content[:SNIPPET_CHARS], "score": float(score),
            "category": memory.category, "hops": hops, "via": via or [],
            "origin": _origin(memory)}


def _origin(memory: MemoryRow) -> str:
    """``extracted`` when the background extractor stored the memory, else ``saved``."""
    return "extracted" if memory.source_interaction_id else "saved"


def origin_label(origin: str | None) -> str | None:
    """Text that tells a reader how far to trust a memory, or None for no label."""
    if origin == "extracted":
        return "extracted, unverified"
    return "saved" if origin == "saved" else None


def label_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Prefix each memory snippet with its origin label, for the MCP adapter."""
    labelled = []
    for result in results:
        label = origin_label(result.get("origin")) if result.get("type") == "memory" else None
        labelled.append({**result, "snippet": f"({label}) {result['snippet']}"} if label else result)
    return labelled


def _memory_dict(memory: MemoryRow) -> dict[str, Any]:
    return {"id": memory.id, "created_at": memory.created_at, "category": memory.category,
            "content": memory.content, "tags": list(memory.tags), "origin": _origin(memory)}


def recent_context(storage: Storage) -> dict[str, Any]:
    """Return ``{"recent": [...10 newest], "projects": [...up to 20]}`` per the
    OpenAPI ``RecentContext``. Each memory: id, created_at, category, content, tags, origin.
    Extracted preferences and decisions stay out, because planted text could pass as a
    confirmed preference."""
    return {"recent": [_memory_dict(m) for m in storage.recent_memories(RECENT_LIMIT)],
            "projects": [_memory_dict(m) for m in storage.project_memories(PROJECT_LIMIT)]}


def render_recent_context(context: dict[str, Any]) -> str:
    """Render recent context as Markdown. An empty brain renders a line saying
    the brain holds no memories yet."""
    if not context["recent"] and not context["projects"]:
        return "The brain holds no memories yet."
    lines = ["# Recent context", ""]
    for heading, memories in (("Recent memories", context["recent"]),
                              ("Active projects", context["projects"])):
        lines.append(f"## {heading}")
        lines.append("")
        lines.extend(_memory_line(m) for m in memories)
        if not memories:
            lines.append("None.")
        lines.append("")
    return "\n".join(lines)


def _memory_line(memory: dict[str, Any]) -> str:
    date = memory["created_at"][:10]
    content = " ".join(memory["content"].split())
    label = origin_label(memory.get("origin"))
    prefix = f"({label}) " if label else ""
    return f"- {date} [{memory['category']}] {prefix}{content}"
