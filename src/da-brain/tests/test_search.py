"""Tests for hybrid search and recent context (U6, REQ-004, REQ-005, ADR-0005)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from da_brain.embedder import EmbeddingError, FakeEmbedder, chunk_text
from da_brain.models import ChunkHit, ChunkInput, InteractionRow, MemoryRow
from da_brain.search import (
    CANDIDATES,
    RRF_K,
    hybrid_search,
    recent_context,
    render_recent_context,
)
from da_brain.storage import Storage

DIMENSIONS = 64
BASE_TIME = datetime(2026, 1, 1, 9, 0, 0, tzinfo=UTC)
VOCAB = ["river", "stone", "cloud", "forest", "ember", "harbor", "lantern", "meadow",
         "orchard", "summit", "valley", "willow", "anchor", "bridge", "cipher", "dune",
         "falcon", "glacier", "island", "jungle"]


class DownEmbedder:
    """An embedder that always fails."""

    model = "down"
    dimensions = DIMENSIONS

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingError("The embedder is down.")


class ConstantEmbedder:
    """An embedder that maps every text to one fixed vector."""

    model = "const"
    dimensions = DIMENSIONS

    def __init__(self, vector: list[float]) -> None:
        self.vector = vector

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [list(self.vector) for _ in texts]


class StubStorage:
    """Returns fixed hit lists, to pin ranking rules that real data cannot tie."""

    def __init__(self, keyword: list[ChunkHit], vector: list[ChunkHit],
                 memories: dict[str, MemoryRow]) -> None:
        self._keyword = keyword
        self._vector = vector
        self._memories = memories

    def keyword_search(self, query: str, limit: int) -> list[ChunkHit]:
        return self._keyword

    def vector_search(self, vector: list[float], limit: int) -> list[ChunkHit]:
        return self._vector

    def get_memory(self, memory_id: str) -> MemoryRow | None:
        return self._memories.get(memory_id)

    def get_interaction(self, interaction_id: str) -> InteractionRow | None:
        return None


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder(DIMENSIONS)


@pytest.fixture
def storage(tmp_path: Path) -> Iterator[Storage]:
    store = Storage(tmp_path / "brain.db", DIMENSIONS)
    store.migrate()
    yield store
    store.close()


def stamp(minutes: int) -> str:
    return (BASE_TIME + timedelta(minutes=minutes)).isoformat()


def make_chunks(embedder: FakeEmbedder | None, text: str) -> list[ChunkInput]:
    pieces = chunk_text(text)
    vectors = embedder.embed(pieces) if embedder is not None else [None] * len(pieces)
    model = embedder.model if embedder is not None else None
    return [ChunkInput(seq=i, text=piece, embedding=vector, model=model)
            for i, (piece, vector) in enumerate(zip(pieces, vectors, strict=True))]


def add_memory(storage: Storage, embedder: FakeEmbedder | None, n: int, text: str,
               category: str = "fact", minutes: int | None = None) -> str:
    memory_id = f"mem-{n:03d}"
    storage.store_memory(
        request_id=f"req-{memory_id}", memory_id=memory_id,
        created_at=stamp(n if minutes is None else minutes), category=category,
        content=text, tags=["seed"], importance_score=0.5, source_interaction_id=None,
        chunks=make_chunks(embedder, text))
    return memory_id


def add_interaction(storage: Storage, embedder: FakeEmbedder | None, n: int,
                    request: str, output: str, minutes: int | None = None) -> str:
    interaction_id = f"int-{n:03d}"
    storage.store_interaction(
        request_id=f"req-{interaction_id}", interaction_id=interaction_id,
        session_id="session-1", timestamp=stamp(n if minutes is None else minutes),
        user_request=request, assistant_output=output, tags=[],
        chunks=make_chunks(embedder, f"{request}\n{output}"))
    return interaction_id


def seed_fixed_brain(storage: Storage, embedder: FakeEmbedder) -> str:
    """Seed 35 memories and 15 interactions. Return the id of the unique memory."""
    unique_id = ""
    for n in range(35):
        words = " ".join(VOCAB[(n * 3 + j) % len(VOCAB)] for j in range(6))
        text = f"{words} note{n}"
        if n == 17:
            text += " zebracorn"
        memory_id = add_memory(storage, embedder, n, text)
        if n == 17:
            unique_id = memory_id
    for n in range(15):
        request = " ".join(VOCAB[(n * 5 + j) % len(VOCAB)] for j in range(4))
        output = " ".join(VOCAB[(n * 7 + j) % len(VOCAB)] for j in range(8))
        add_interaction(storage, embedder, 100 + n, request, output)
    return unique_id


def memory_row(memory_id: str, minutes: int) -> MemoryRow:
    return MemoryRow(id=memory_id, request_id=f"req-{memory_id}", created_at=stamp(minutes),
                     updated_at=stamp(minutes), category="fact", content=f"text {memory_id}",
                     source_interaction_id=None, importance_score=0.5, tags=[])


# --- REQ-004 ----------------------------------------------------------------


def test_req_004_ac1_unique_word_ranks_in_top_three(storage: Storage,
                                                    embedder: FakeEmbedder) -> None:
    unique_id = seed_fixed_brain(storage, embedder)

    response = hybrid_search(storage, embedder, "zebracorn")

    ids = [r["id"] for r in response["results"]]
    assert unique_id in ids[:3]
    assert response["vector"] is True
    for result in response["results"]:
        assert result["type"] in ("memory", "interaction")
        assert result["id"]
        assert result["timestamp"]
        assert isinstance(result["score"], float)
        assert "category" in result


def test_req_004_ac2_failing_embedder_returns_keyword_hit(storage: Storage) -> None:
    memory_id = add_memory(storage, None, 1, "the quarterly budget review is on Friday")

    response = hybrid_search(storage, DownEmbedder(), "budget")

    assert response["vector"] is False
    assert [r["id"] for r in response["results"]] == [memory_id]
    assert response["results"][0]["type"] == "memory"
    assert response["results"][0]["category"] == "fact"


def test_req_004_ac3_row_without_embedding_is_found_after_fill(storage: Storage) -> None:
    memory_id = add_memory(storage, None, 1, "an unembedded note about gardens")
    vector = [1.0] + [0.0] * (DIMENSIONS - 1)
    constant = ConstantEmbedder(vector)

    before = hybrid_search(storage, constant, "zzz")
    assert before["results"] == []

    chunk_id, _text = storage.unembedded_chunks()[0]
    storage.set_chunk_embedding(chunk_id, vector, "const")
    after = hybrid_search(storage, constant, "zzz")

    assert [r["id"] for r in after["results"]] == [memory_id]
    assert after["vector"] is True


def test_req_004_row_in_both_lists_outranks_rows_in_one_list(storage: Storage,
                                                             embedder: FakeEmbedder) -> None:
    both = add_memory(storage, embedder, 1, "alpha")
    keyword_only = add_memory(storage, None, 2, "alpha plus several other filler words here")
    vector_only = add_memory(storage, embedder, 3, "completely different content")

    response = hybrid_search(storage, embedder, "alpha")

    results = {r["id"]: r["score"] for r in response["results"]}
    assert response["results"][0]["id"] == both
    assert results[both] > results[keyword_only]
    assert results[both] > results[vector_only]
    assert keyword_only in results
    assert vector_only in results


def test_req_004_score_is_reciprocal_rank_fusion(storage: Storage) -> None:
    add_memory(storage, None, 1, "alpha")

    response = hybrid_search(storage, DownEmbedder(), "alpha")

    assert response["results"][0]["score"] == pytest.approx(1 / (RRF_K + 1))


def test_req_004_chunks_collapse_to_one_result_per_row(storage: Storage) -> None:
    long_text = " ".join(["alpha"] * 700)
    add_memory(storage, None, 1, long_text)
    assert storage.count_rows()["chunks"] > 1

    response = hybrid_search(storage, DownEmbedder(), "alpha")

    assert len(response["results"]) == 1
    assert response["results"][0]["score"] == pytest.approx(1 / (RRF_K + 1))


def test_req_004_equal_scores_sort_newer_first() -> None:
    older = memory_row("old", 1)
    newer = memory_row("new", 2)
    stub = StubStorage(
        keyword=[ChunkHit("memory", "old", 1, 1)],
        vector=[ChunkHit("memory", "new", 2, 1)],
        memories={"old": older, "new": newer})

    response = hybrid_search(stub, FakeEmbedder(DIMENSIONS), "query")  # type: ignore[arg-type]

    assert [r["id"] for r in response["results"]] == ["new", "old"]
    assert response["results"][0]["score"] == response["results"][1]["score"]


def test_req_004_hit_without_a_stored_row_is_skipped() -> None:
    stub = StubStorage(keyword=[ChunkHit("memory", "gone", 1, 1)], vector=[], memories={})

    response = hybrid_search(stub, FakeEmbedder(DIMENSIONS), "query")  # type: ignore[arg-type]

    assert response["results"] == []


def test_req_004_snippet_holds_first_300_characters(storage: Storage) -> None:
    memory_id = add_memory(storage, None, 1, "alpha " + "x" * 500)
    interaction_id = add_interaction(storage, None, 2, "bravo question", "long answer " * 60)

    response = hybrid_search(storage, DownEmbedder(), "alpha bravo")

    by_id = {r["id"]: r for r in response["results"]}
    assert by_id[memory_id]["snippet"] == ("alpha " + "x" * 500)[:300]
    snippet = by_id[interaction_id]["snippet"]
    assert len(snippet) == 300
    assert snippet.startswith("bravo question")
    assert "long answer" in snippet
    assert by_id[interaction_id]["type"] == "interaction"
    assert by_id[interaction_id]["category"] is None


def test_req_004_limit_cuts_and_clamps(storage: Storage, embedder: FakeEmbedder) -> None:
    for n in range(60):
        add_memory(storage, embedder, n, f"common word item{n}")

    assert len(hybrid_search(storage, embedder, "common", limit=3)["results"]) == 3
    assert len(hybrid_search(storage, embedder, "common", limit=0)["results"]) == 1
    assert len(hybrid_search(storage, embedder, "common", limit=-5)["results"]) == 1
    default = hybrid_search(storage, embedder, "common")
    assert len(default["results"]) == 10
    clamped = hybrid_search(storage, embedder, "common", limit=1000)
    assert 10 < len(clamped["results"]) <= 50
    assert CANDIDATES == 50


@pytest.mark.parametrize("query", [
    '"unterminated', "alpha AND", "alpha OR", "alpha*", "-alpha", "NEAR(alpha beta)",
    "alpha:beta", "(alpha", "alpha -", '"alpha" "beta"',
])
def test_req_004_fts_syntax_in_query_does_not_raise(storage: Storage, embedder: FakeEmbedder,
                                                    query: str) -> None:
    add_memory(storage, embedder, 1, "alpha beta gamma")

    response = hybrid_search(storage, embedder, query)

    assert isinstance(response["results"], list)


@pytest.mark.parametrize("query", ["", "   ", "\n\t"])
def test_req_004_blank_query_returns_nothing(storage: Storage, embedder: FakeEmbedder,
                                             query: str) -> None:
    add_memory(storage, embedder, 1, "alpha beta gamma")

    assert hybrid_search(storage, embedder, query) == {"results": [], "vector": False}


def test_req_004_query_without_words_sets_vector_false(storage: Storage,
                                                       embedder: FakeEmbedder) -> None:
    add_memory(storage, embedder, 1, "alpha beta gamma")

    response = hybrid_search(storage, embedder, '"*-"')

    assert response["vector"] is False
    assert response["results"] == []


# --- REQ-005 ----------------------------------------------------------------


def test_req_005_ac1_recent_lists_ten_newest_and_all_projects(storage: Storage) -> None:
    project_numbers = {2, 7, 12}
    for n in range(15):
        category = "project" if n in project_numbers else "fact"
        add_memory(storage, None, n, f"memory number {n}", category=category)

    context = recent_context(storage)

    assert [m["id"] for m in context["recent"]] == [f"mem-{n:03d}" for n in range(14, 4, -1)]
    assert [m["id"] for m in context["projects"]] == ["mem-012", "mem-007", "mem-002"]
    first = context["recent"][0]
    assert set(first) == {"id", "created_at", "category", "content", "tags", "origin"}
    assert first["created_at"] == stamp(14)
    assert first["content"] == "memory number 14"
    assert first["tags"] == ["seed"]


def test_req_005_projects_are_capped_at_twenty(storage: Storage) -> None:
    for n in range(25):
        add_memory(storage, None, n, f"project {n}", category="project")

    context = recent_context(storage)

    assert len(context["recent"]) == 10
    assert len(context["projects"]) == 20


def test_req_005_ac2_empty_brain_renders_no_memories_text(storage: Storage) -> None:
    context = recent_context(storage)

    assert context == {"recent": [], "projects": []}
    text = render_recent_context(context)
    assert "no memories yet" in text.lower()
    assert len(text.strip().splitlines()) == 1


def test_req_005_render_lists_both_sections(storage: Storage) -> None:
    add_memory(storage, None, 1, "Prefers tea over coffee", category="preference")
    add_memory(storage, None, 2, "Ship the prototype\nby Friday", category="project")

    text = render_recent_context(recent_context(storage))

    assert "Recent memories" in text
    assert "Active projects" in text
    assert "2026-01-01" in text
    assert "preference" in text
    assert "Prefers tea over coffee" in text
    assert "project" in text
    assert "Ship the prototype by Friday" in text
    recent_part, projects_part = text.split("Active projects")
    assert "Prefers tea over coffee" in recent_part
    assert "Ship the prototype by Friday" in projects_part
