"""Storage tests (U3): schema, writes, keyword and vector search (REQ-004, REQ-009)."""

from __future__ import annotations

import math
import sqlite3
import time

import pytest

from da_brain import storage as storage_module
from da_brain.config import Settings
from da_brain.models import (
    EXTRACTION_STATUSES,
    ChunkInput,
    ExtractedEntity,
    ExtractedMemory,
    ExtractedRelation,
    normalise_name,
)
from da_brain.storage import SCHEMA_VERSION, Storage

DIMS = 8
MODEL = "fake-model"


def vec(*head: float) -> list[float]:
    """Return a DIMS-long vector that starts with ``head`` and pads with zeros."""
    return list(head) + [0.0] * (DIMS - len(head))


@pytest.fixture
def store(settings: Settings) -> Storage:
    storage = Storage(settings.db_path, dimensions=DIMS)
    storage.migrate()
    return storage


def _table_names(storage: Storage) -> list[str]:
    conn = storage.connect()
    try:
        rows = conn.execute(
            "select name from sqlite_master where type in ('table', 'view') order by name"
        ).fetchall()
    finally:
        conn.close()
    return [r[0] for r in rows]


def _add_memory(storage: Storage, n: int, text: str = "alpha", category: str = "fact",
                created_at: str | None = None, embedding: list[float] | None = None) -> str:
    return storage.store_memory(
        request_id=f"req-m{n}",
        memory_id=f"mem-{n}",
        created_at=created_at or f"2026-01-01T00:00:{n:02d}Z",
        category=category,
        content=text,
        tags=["t1"],
        importance_score=0.5,
        source_interaction_id=None,
        chunks=[ChunkInput(seq=0, text=text, embedding=embedding,
                           model=MODEL if embedding is not None else None)],
    )


def _add_interaction(storage: Storage, n: int, text: str = "hello world",
                     embedding: list[float] | None = None) -> str:
    return storage.store_interaction(
        request_id=f"req-i{n}",
        interaction_id=f"int-{n}",
        session_id="sess-1",
        timestamp=f"2026-01-01T00:01:{n:02d}Z",
        user_request=text,
        assistant_output="reply",
        tags=[],
        chunks=[ChunkInput(seq=0, text=text, embedding=embedding,
                           model=MODEL if embedding is not None else None)],
    )


# --- schema and connection ---------------------------------------------------


def test_req_009_migrate_creates_schema_and_returns_version(settings: Settings) -> None:
    storage = Storage(settings.db_path, dimensions=DIMS)
    assert storage.migrate() == SCHEMA_VERSION == 2
    names = _table_names(storage)
    for expected in ("interactions", "memories", "chunks", "chunk_fts", "chunk_vec",
                     "schema_version"):
        assert expected in names
    assert storage.schema_version() == 2


def test_req_009_second_migrate_changes_nothing(settings: Settings) -> None:
    storage = Storage(settings.db_path, dimensions=DIMS)
    storage.migrate()
    before = _table_names(storage)
    assert storage.migrate() == 2
    assert _table_names(storage) == before
    conn = storage.connect()
    try:
        assert conn.execute("select count(*) from schema_version").fetchone()[0] == 2
    finally:
        conn.close()


def test_req_009_new_storage_object_reopens_existing_db(settings: Settings) -> None:
    Storage(settings.db_path, dimensions=DIMS).migrate()
    again = Storage(settings.db_path, dimensions=DIMS)
    assert again.migrate() == 2


def test_req_009_connection_uses_wal_and_pragmas(store: Storage) -> None:
    conn = store.connect()
    try:
        assert conn.execute("pragma journal_mode").fetchone()[0] == "wal"
        assert conn.execute("pragma foreign_keys").fetchone()[0] == 1
        assert conn.execute("pragma busy_timeout").fetchone()[0] == 5000
    finally:
        conn.close()


def test_req_009_connection_allows_other_threads(store: Storage) -> None:
    import threading

    conn = store.connect()
    result: list[int] = []

    def work() -> None:
        result.append(conn.execute("select 1").fetchone()[0])

    thread = threading.Thread(target=work)
    thread.start()
    thread.join()
    conn.close()
    assert result == [1]


def test_req_009_vector_backend_is_sqlite_vec_normally(store: Storage) -> None:
    store.connect().close()
    assert store.vector_backend == "sqlite-vec"


# --- writes ------------------------------------------------------------------


def test_req_009_store_memory_inserts_row_chunks_and_vectors(store: Storage) -> None:
    chunks = [
        ChunkInput(seq=0, text="first chunk", embedding=vec(1.0), model=MODEL),
        ChunkInput(seq=1, text="second chunk", embedding=None, model=None),
    ]
    result = store.store_memory("r1", "m1", "2026-01-01T00:00:00Z", "fact", "body",
                                ["a", "b"], 0.7, None, chunks)
    assert result == "m1"
    row = store.get_memory("m1")
    assert row is not None
    assert row.request_id == "r1"
    assert row.category == "fact"
    assert row.content == "body"
    assert row.tags == ["a", "b"]
    assert row.importance_score == 0.7
    assert row.source_interaction_id is None
    assert row.created_at == row.updated_at == "2026-01-01T00:00:00Z"
    assert store.count_rows() == {"interactions": 0, "memories": 1, "chunks": 2}
    conn = store.connect()
    try:
        assert conn.execute("select count(*) from chunk_vec").fetchone()[0] == 1
        assert conn.execute("select count(*) from chunk_fts where chunk_fts match 'chunk'"
                            ).fetchone()[0] == 2
    finally:
        conn.close()


def test_req_009_store_interaction_inserts_row_and_chunks(store: Storage) -> None:
    result = store.store_interaction(
        "r1", "i1", "sess", "2026-01-01T00:00:00Z", "what is x", "x is y", ["t"],
        [ChunkInput(seq=0, text="what is x x is y", embedding=vec(0.0, 1.0), model=MODEL)],
    )
    assert result == "i1"
    row = store.get_interaction("i1")
    assert row is not None
    assert (row.session_id, row.user_request, row.assistant_output, row.tags) == (
        "sess", "what is x", "x is y", ["t"])
    assert store.count_rows() == {"interactions": 1, "memories": 0, "chunks": 1}


def test_req_009_get_missing_rows_return_none(store: Storage) -> None:
    assert store.get_memory("nope") is None
    assert store.get_interaction("nope") is None


def test_req_009_same_request_id_returns_existing_id_and_inserts_nothing(store: Storage) -> None:
    first = _add_memory(store, 1, "alpha", embedding=vec(1.0))
    again = store.store_memory("req-m1", "other-id", "2026-02-02T00:00:00Z", "fact",
                               "different", [], 0.1, None,
                               [ChunkInput(seq=0, text="different", embedding=vec(0.0, 1.0),
                                           model=MODEL)])
    assert first == again == "mem-1"
    assert store.count_rows() == {"interactions": 0, "memories": 1, "chunks": 1}
    assert store.get_memory("other-id") is None
    conn = store.connect()
    try:
        assert conn.execute("select count(*) from chunk_vec").fetchone()[0] == 1
    finally:
        conn.close()


def test_req_009_same_request_id_for_interaction_is_idempotent(store: Storage) -> None:
    first = _add_interaction(store, 1)
    again = store.store_interaction("req-i1", "new-id", "s", "2026-01-01T00:00:00Z", "q", "a",
                                    [], [ChunkInput(seq=0, text="q a")])
    assert first == again == "int-1"
    assert store.count_rows()["interactions"] == 1
    assert store.count_rows()["chunks"] == 1


def test_req_009_request_id_clash_across_tables_returns_existing_owner_id(store: Storage) -> None:
    _add_interaction(store, 1)
    result = store.store_memory("req-i1", "m-new", "2026-01-01T00:00:00Z", "fact", "x", [],
                                0.5, None, [ChunkInput(seq=0, text="x")])
    assert result == "int-1"
    assert store.count_rows()["memories"] == 0


def test_req_009_failed_write_leaves_nothing_behind(store: Storage) -> None:
    chunks = [
        ChunkInput(seq=0, text="good chunk", embedding=vec(1.0), model=MODEL),
        ChunkInput(seq=0, text="duplicate seq breaks the unique index", embedding=vec(0.0, 1.0),
                   model=MODEL),
    ]
    with pytest.raises(sqlite3.Error):
        store.store_memory("r1", "m1", "2026-01-01T00:00:00Z", "fact", "body", [], 0.5, None,
                           chunks)
    assert store.count_rows() == {"interactions": 0, "memories": 0, "chunks": 0}
    assert store.find_by_request("r1") is None
    conn = store.connect()
    try:
        assert conn.execute("select count(*) from chunk_vec").fetchone()[0] == 0
        assert conn.execute("select count(*) from chunk_fts where chunk_fts match 'good'"
                            ).fetchone()[0] == 0
    finally:
        conn.close()


def test_req_009_wrong_vector_size_rolls_back_whole_write(store: Storage) -> None:
    chunks = [
        ChunkInput(seq=0, text="ok", embedding=vec(1.0), model=MODEL),
        ChunkInput(seq=1, text="bad", embedding=[1.0, 2.0], model=MODEL),
    ]
    with pytest.raises(Exception):  # noqa: B017 - the vec0 error type is not public
        store.store_interaction("r1", "i1", "s", "2026-01-01T00:00:00Z", "q", "a", [], chunks)
    assert store.count_rows() == {"interactions": 0, "memories": 0, "chunks": 0}


def test_req_009_invalid_category_is_rejected(store: Storage) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        store.store_memory("r1", "m1", "2026-01-01T00:00:00Z", "bogus", "x", [], 0.5, None,
                           [ChunkInput(seq=0, text="x")])
    assert store.count_rows()["memories"] == 0


def test_req_009_source_interaction_must_exist(store: Storage) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        store.store_memory("r1", "m1", "2026-01-01T00:00:00Z", "fact", "x", [], 0.5, "missing",
                           [ChunkInput(seq=0, text="x")])
    assert store.count_rows()["memories"] == 0


def test_req_009_memory_can_link_to_source_interaction(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_memory("r1", "m1", "2026-01-01T00:00:00Z", "fact", "x", [], 0.5, "int-1",
                       [ChunkInput(seq=0, text="x")])
    row = store.get_memory("m1")
    assert row is not None and row.source_interaction_id == "int-1"


def test_req_009_find_by_request(store: Storage) -> None:
    _add_memory(store, 1)
    _add_interaction(store, 2)
    assert store.find_by_request("req-m1") == ("memory", "mem-1")
    assert store.find_by_request("req-i2") == ("interaction", "int-2")
    assert store.find_by_request("unknown") is None


# --- listings ----------------------------------------------------------------


def test_req_009_recent_memories_newest_first_with_limit(store: Storage) -> None:
    for n in (1, 3, 2):
        _add_memory(store, n)
    assert [m.id for m in store.recent_memories(limit=2)] == ["mem-3", "mem-2"]
    assert [m.id for m in store.recent_memories()] == ["mem-3", "mem-2", "mem-1"]


def test_req_009_project_memories_only_project_category(store: Storage) -> None:
    _add_memory(store, 1, category="fact")
    _add_memory(store, 2, category="project")
    _add_memory(store, 3, category="project")
    assert [m.id for m in store.project_memories()] == ["mem-3", "mem-2"]
    assert [m.id for m in store.project_memories(limit=1)] == ["mem-3"]


def test_req_009_all_memories_and_counts(store: Storage) -> None:
    assert store.all_memories() == []
    assert store.count_rows() == {"interactions": 0, "memories": 0, "chunks": 0}
    _add_memory(store, 1)
    _add_memory(store, 2)
    _add_interaction(store, 3)
    assert {m.id for m in store.all_memories()} == {"mem-1", "mem-2"}
    assert store.count_rows() == {"interactions": 1, "memories": 2, "chunks": 3}


# --- keyword search ----------------------------------------------------------


def test_req_004_keyword_search_finds_chunks_without_vectors(store: Storage) -> None:
    _add_memory(store, 1, "the quick brown fox")
    _add_interaction(store, 2, "lazy dog sleeps")
    hits = store.keyword_search("fox", 10)
    assert [(h.owner_type, h.owner_id, h.rank) for h in hits] == [("memory", "mem-1", 1)]
    hits = store.keyword_search("dog", 10)
    assert [(h.owner_type, h.owner_id) for h in hits] == [("interaction", "int-2")]
    assert isinstance(hits[0].chunk_id, int)


def test_req_004_keyword_search_ranks_by_bm25_starting_at_one(store: Storage) -> None:
    _add_memory(store, 1, "apple banana cherry date elderberry fig grape apple")
    _add_memory(store, 2, "apple")
    hits = store.keyword_search("apple", 10)
    assert [h.rank for h in hits] == [1, 2]
    assert hits[0].owner_id == "mem-2"


def test_req_004_keyword_search_uses_or_between_words(store: Storage) -> None:
    _add_memory(store, 1, "red apple")
    _add_memory(store, 2, "green pear")
    ids = {h.owner_id for h in store.keyword_search("apple pear", 10)}
    assert ids == {"mem-1", "mem-2"}


def test_req_004_keyword_search_respects_limit(store: Storage) -> None:
    for n in range(1, 6):
        _add_memory(store, n, "common word")
    assert len(store.keyword_search("common", 3)) == 3


@pytest.mark.parametrize("query", [
    "AND", "OR NOT", "foo*", 'say "hello"', "col:val", "-minus", "a AND b", "(unclosed",
    "NEAR(a b)", "it's", "^start", "a+b",
])
def test_req_004_keyword_search_never_raises_on_fts_syntax(store: Storage, query: str) -> None:
    _add_memory(store, 1, "hello world and more")
    result = store.keyword_search(query, 10)
    assert isinstance(result, list)


def test_req_004_keyword_search_treats_operator_words_as_plain_words(store: Storage) -> None:
    _add_memory(store, 1, "this AND that")
    assert [h.owner_id for h in store.keyword_search("AND", 10)] == ["mem-1"]


@pytest.mark.parametrize("query", ["", "   ", "!!!", "*-:", '""'])
def test_req_004_keyword_search_empty_or_punctuation_returns_empty(store: Storage,
                                                                  query: str) -> None:
    _add_memory(store, 1, "hello world")
    assert store.keyword_search(query, 10) == []


def test_req_004_keyword_search_on_empty_db_returns_empty(store: Storage) -> None:
    assert store.keyword_search("anything", 10) == []


# --- vector search and embedding fill ---------------------------------------


def test_req_004_vector_search_returns_nearest_first(store: Storage) -> None:
    _add_memory(store, 1, "one", embedding=vec(1.0, 0.0))
    _add_memory(store, 2, "two", embedding=vec(0.0, 1.0))
    _add_interaction(store, 3, "three", embedding=vec(0.9, 0.1))
    hits = store.vector_search(vec(1.0, 0.0), 3)
    assert [(h.owner_type, h.owner_id, h.rank) for h in hits] == [
        ("memory", "mem-1", 1), ("interaction", "int-3", 2), ("memory", "mem-2", 3)]
    assert store.vector_search(vec(1.0, 0.0), 1)[0].owner_id == "mem-1"


def test_req_004_vector_search_on_empty_db_returns_empty(store: Storage) -> None:
    assert store.vector_search(vec(1.0), 5) == []


def test_req_004_unembedded_chunk_has_no_model_and_no_vector(store: Storage) -> None:
    _add_memory(store, 1, "no embedding yet")
    conn = store.connect()
    try:
        assert conn.execute("select model from chunks").fetchone()[0] is None
        assert conn.execute("select count(*) from chunk_vec").fetchone()[0] == 0
    finally:
        conn.close()
    assert store.vector_search(vec(1.0), 5) == []
    assert len(store.keyword_search("embedding", 5)) == 1


def test_req_004_unembedded_chunks_lists_only_missing_ones(store: Storage) -> None:
    _add_memory(store, 1, "has vector", embedding=vec(1.0))
    _add_memory(store, 2, "needs vector")
    missing = store.unembedded_chunks()
    assert [text for _, text in missing] == ["needs vector"]
    assert len(store.unembedded_chunks(limit=0)) == 0


def test_req_004_unembedded_chunks_respects_limit(store: Storage) -> None:
    for n in range(1, 5):
        _add_memory(store, n, f"text {n}")
    assert len(store.unembedded_chunks(limit=2)) == 2


def test_req_004_set_chunk_embedding_makes_chunk_searchable(store: Storage) -> None:
    _add_memory(store, 1, "late embedding")
    chunk_id, _ = store.unembedded_chunks()[0]
    store.set_chunk_embedding(chunk_id, vec(0.0, 0.0, 1.0), MODEL)
    assert store.unembedded_chunks() == []
    hits = store.vector_search(vec(0.0, 0.0, 1.0), 3)
    assert [(h.owner_id, h.chunk_id) for h in hits] == [("mem-1", chunk_id)]
    conn = store.connect()
    try:
        assert conn.execute("select model from chunks where id = ?", (chunk_id,)
                            ).fetchone()[0] == MODEL
    finally:
        conn.close()


def test_req_004_set_chunk_embedding_twice_replaces_vector(store: Storage) -> None:
    _add_memory(store, 1, "again")
    chunk_id, _ = store.unembedded_chunks()[0]
    store.set_chunk_embedding(chunk_id, vec(1.0), MODEL)
    store.set_chunk_embedding(chunk_id, vec(0.0, 1.0), "model-2")
    conn = store.connect()
    try:
        assert conn.execute("select count(*) from chunk_vec").fetchone()[0] == 1
        assert conn.execute("select model from chunks").fetchone()[0] == "model-2"
    finally:
        conn.close()


# --- fallback (risk R-001) ---------------------------------------------------


@pytest.fixture
def python_store(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> Storage:
    def boom(conn: sqlite3.Connection) -> None:
        raise sqlite3.OperationalError("sqlite-vec cannot load")

    monkeypatch.setattr(storage_module.sqlite_vec, "load", boom)
    storage = Storage(settings.db_path, dimensions=DIMS)
    storage.migrate()
    return storage


def test_req_004_fallback_sets_python_backend_and_plain_table(python_store: Storage) -> None:
    python_store.connect().close()
    assert python_store.vector_backend == "python"
    names = _table_names(python_store)
    assert "chunk_vec_py" in names
    assert "chunk_vec" not in names


def test_req_004_fallback_vector_search_uses_cosine(python_store: Storage) -> None:
    _add_memory(python_store, 1, "one", embedding=vec(1.0, 0.0))
    _add_memory(python_store, 2, "two", embedding=vec(0.0, 1.0))
    _add_interaction(python_store, 3, "three", embedding=vec(0.9, 0.1))
    hits = python_store.vector_search(vec(2.0, 0.0), 2)
    assert [(h.owner_type, h.owner_id, h.rank) for h in hits] == [
        ("memory", "mem-1", 1), ("interaction", "int-3", 2)]


def test_req_004_fallback_embedding_fill_and_keyword_search(python_store: Storage) -> None:
    _add_memory(python_store, 1, "plain fallback text")
    assert [h.owner_id for h in python_store.keyword_search("fallback", 5)] == ["mem-1"]
    assert python_store.vector_search(vec(1.0), 5) == []
    chunk_id, _ = python_store.unembedded_chunks()[0]
    python_store.set_chunk_embedding(chunk_id, vec(1.0), MODEL)
    assert python_store.unembedded_chunks() == []
    assert [h.owner_id for h in python_store.vector_search(vec(1.0), 5)] == ["mem-1"]


def test_req_009_fallback_write_error_rolls_back(python_store: Storage) -> None:
    chunks = [
        ChunkInput(seq=0, text="a", embedding=vec(1.0), model=MODEL),
        ChunkInput(seq=0, text="b", embedding=vec(1.0), model=MODEL),
    ]
    with pytest.raises(sqlite3.Error):
        python_store.store_memory("r1", "m1", "2026-01-01T00:00:00Z", "fact", "x", [], 0.5,
                                  None, chunks)
    assert python_store.count_rows() == {"interactions": 0, "memories": 0, "chunks": 0}
    conn = python_store.connect()
    try:
        assert conn.execute("select count(*) from chunk_vec_py").fetchone()[0] == 0
    finally:
        conn.close()


def test_req_009_fallback_migrate_is_idempotent(python_store: Storage) -> None:
    before = _table_names(python_store)
    assert python_store.migrate() == 2
    assert _table_names(python_store) == before


def test_req_004_fallback_logs_a_warning(brain_home, monkeypatch: pytest.MonkeyPatch,
                                         caplog: pytest.LogCaptureFixture) -> None:
    """Risk R-001 promises a log line when the core falls back to Python vectors."""
    import logging

    import da_brain.storage as storage_module

    def boom(conn):
        raise OSError("no extension")

    monkeypatch.setattr(storage_module.sqlite_vec, "load", boom)
    with caplog.at_level(logging.WARNING, logger="da_brain"):
        Storage(brain_home / "fb.db", dimensions=4).connect().close()
    assert "vector_backend=python" in caplog.text


# --- extraction status (REQ-001) ---------------------------------------------


def test_req_001_new_interaction_is_pending(store: Storage) -> None:
    _add_interaction(store, 1)
    assert store.extraction_status("int-1") == "pending"
    assert store.extraction_status("missing") is None


def test_req_001_pending_interactions_oldest_first_with_limit(store: Storage) -> None:
    for n in (3, 1, 2):
        _add_interaction(store, n)
    assert [r.id for r in store.pending_interactions(limit=10)] == ["int-1", "int-2", "int-3"]
    assert [r.id for r in store.pending_interactions()] == ["int-1"]
    assert [r.id for r in store.pending_interactions(limit=2)] == ["int-1", "int-2"]


def test_req_001_pending_interactions_break_timestamp_ties_by_insert_order(store: Storage) -> None:
    for n in (2, 1):
        store.store_interaction(f"req-t{n}", f"int-t{n}", "s", "2026-01-01T00:00:00Z",
                                "q", "a", [], [ChunkInput(seq=0, text="q")])
    assert [r.id for r in store.pending_interactions(limit=5)] == ["int-t2", "int-t1"]


def test_req_001_pending_interactions_skip_other_statuses(store: Storage) -> None:
    for n in (1, 2, 3, 4):
        _add_interaction(store, n)
    store.set_extraction_status("int-1", "done")
    store.set_extraction_status("int-2", "paused")
    store.set_extraction_status("int-3", "failed")
    assert [r.id for r in store.pending_interactions(limit=10)] == ["int-4"]


def test_req_001_set_extraction_status_rejects_unknown_status(store: Storage) -> None:
    _add_interaction(store, 1)
    with pytest.raises(ValueError, match="status"):
        store.set_extraction_status("int-1", "running")
    assert store.extraction_status("int-1") == "pending"


def test_req_001_set_extraction_status_rejects_unknown_interaction(store: Storage) -> None:
    with pytest.raises(ValueError, match="interaction_id"):
        store.set_extraction_status("missing", "done")


def test_req_001_resume_paused_moves_paused_to_pending(store: Storage) -> None:
    for n in (1, 2, 3):
        _add_interaction(store, n)
    store.set_extraction_status("int-1", "paused")
    store.set_extraction_status("int-2", "paused")
    store.set_extraction_status("int-3", "failed")
    assert store.resume_paused() == 2
    assert store.extraction_status("int-1") == "pending"
    assert store.extraction_status("int-3") == "failed"
    assert store.resume_paused() == 0


def test_req_002_pause_pending_pauses_every_pending_interaction_and_returns_the_count(store: Storage) -> None:
    for n in (1, 2, 3):
        _add_interaction(store, n)
    store.set_extraction_status("int-2", "done")
    assert store.pause_pending() == 2
    assert [store.extraction_status(f"int-{n}") for n in (1, 2, 3)] == ["paused", "done", "paused"]
    assert store.pause_pending() == 0


def test_req_001_extraction_counts_include_zeros(store: Storage) -> None:
    assert store.extraction_counts() == dict.fromkeys(EXTRACTION_STATUSES, 0)
    for n in (1, 2, 3):
        _add_interaction(store, n)
    store.set_extraction_status("int-2", "done")
    assert store.extraction_counts() == {"pending": 2, "done": 1, "paused": 0, "failed": 0}


# --- normalised names --------------------------------------------------------


def test_req_003_normalise_name_lowers_strips_and_collapses_whitespace() -> None:
    assert normalise_name("  Azure \t OpenAI\n") == "azure openai"
    assert normalise_name("azure openai") == "azure openai"


# --- store_extraction (REQ-001, REQ-003) ---------------------------------------


def _extracted(n: int, text: str = "alpha", entities: list[tuple[str, str]] | None = None,
               relations: list[tuple[str, str, str]] | None = None,
               embedding: list[float] | None = None, importance: float = 0.5) -> ExtractedMemory:
    return ExtractedMemory(
        memory_id=f"xmem-{n}",
        request_id=f"xreq-{n}",
        category="fact",
        content=text,
        importance_score=importance,
        chunks=[ChunkInput(seq=0, text=text, embedding=embedding,
                           model=MODEL if embedding is not None else None)],
        entities=[ExtractedEntity(name=name, type=kind) for name, kind in entities or []],
        relations=[ExtractedRelation(subject=s, predicate=p, object=o) for s, p, o in relations or []],
        tags=["x"],
    )


def _count(store: Storage, table: str) -> int:
    conn = store.connect()
    try:
        return conn.execute(f"select count(*) from {table}").fetchone()[0]
    finally:
        conn.close()


def test_req_001_store_extraction_inserts_memories_and_marks_done(store: Storage) -> None:
    _add_interaction(store, 1)
    stored = store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, "first memory", embedding=vec(1.0)), _extracted(2, "second memory")])
    assert stored == ["xmem-1", "xmem-2"]
    row = store.get_memory("xmem-1")
    assert row is not None
    assert row.source_interaction_id == "int-1"
    assert row.created_at == row.updated_at == "2026-02-01T00:00:00Z"
    assert row.request_id == "xreq-1"
    assert row.tags == ["x"]
    assert store.extraction_status("int-1") == "done"
    assert store.count_rows()["memories"] == 2
    assert [h.owner_id for h in store.vector_search(vec(1.0), 1)] == ["xmem-1"]
    assert [h.owner_id for h in store.keyword_search("second", 5)] == ["xmem-2"]


def test_req_001_store_extraction_with_no_memories_still_marks_done(store: Storage) -> None:
    _add_interaction(store, 1)
    assert store.store_extraction("int-1", "2026-02-01T00:00:00Z", []) == []
    assert store.extraction_status("int-1") == "done"


def test_req_001_store_extraction_twice_stores_nothing_new(store: Storage) -> None:
    _add_interaction(store, 1)
    memories = [_extracted(1, entities=[("Azure OpenAI", "tool")],
                           relations=[("Azure OpenAI", "hosts", "Ada")])]
    assert store.store_extraction("int-1", "2026-02-01T00:00:00Z", memories) == ["xmem-1"]
    counts = {t: _count(store, t) for t in ("memories", "chunks", "entities", "memory_entities", "relations")}
    assert store.store_extraction("int-1", "2026-02-02T00:00:00Z", memories) == []
    assert {t: _count(store, t) for t in counts} == counts
    assert store.extraction_status("int-1") == "done"


def test_req_001_store_extraction_failure_rolls_back_everything(python_store: Storage) -> None:
    _add_interaction(python_store, 1)
    memories = [_extracted(1, entities=[("Ada", "person")]),
                _extracted(2, embedding=[1.0, 2.0])]  # wrong size: the python backend rejects it
    with pytest.raises(ValueError, match="dimensions"):
        python_store.store_extraction("int-1", "2026-02-01T00:00:00Z", memories)
    assert python_store.count_rows()["memories"] == 0
    assert _count(python_store, "entities") == 0
    assert python_store.extraction_status("int-1") == "pending"


# --- entity graph storage (REQ-003) ------------------------------------------


def test_req_003_entity_stores_once_per_normalised_name_with_first_spelling(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, "one", entities=[("Azure  OpenAI", "tool")]),
        _extracted(2, "two", entities=[("azure openai", "organisation")]),
    ])
    assert _count(store, "entities") == 1
    assert store.entities_for_memory("xmem-1") == [("Azure  OpenAI", "tool")]
    assert store.entities_for_memory("xmem-2") == [("Azure  OpenAI", "tool")]
    conn = store.connect()
    try:
        assert conn.execute("select normalized_name from entities").fetchall() == [("azure openai",)]
    finally:
        conn.close()
    assert _count(store, "memory_entities") == 2


def test_req_003_same_entity_listed_twice_in_one_memory_links_once(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, entities=[("Ada", "person"), (" ada ", "person")])])
    assert store.entities_for_memory("xmem-1") == [("Ada", "person")]


def test_req_003_relation_stores_once_per_subject_predicate_object(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, "one", entities=[("Ada", "person"), ("Azure OpenAI", "tool")],
                   relations=[("Ada", "uses", "Azure OpenAI")]),
        _extracted(2, "two", entities=[("ada", "person"), ("azure  openai", "tool")],
                   relations=[("ADA", "uses", "azure openai")]),
    ])
    assert store.relation_count() == 1
    conn = store.connect()
    try:
        assert conn.execute("select source_memory_id from relations").fetchall() == [("xmem-1",)]
    finally:
        conn.close()


def test_req_003_entity_named_only_in_a_relation_gets_type_other(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, entities=[("Ada", "person")], relations=[("Ada", "founded", "Acme")])])
    conn = store.connect()
    try:
        rows = conn.execute("select name, type from entities order by id").fetchall()
    finally:
        conn.close()
    assert rows == [("Ada", "person"), ("Acme", "other")]
    assert store.relation_count() == 1


def test_req_003_entities_for_unknown_memory_is_empty(store: Storage) -> None:
    assert store.entities_for_memory("missing") == []


# --- duplicate lookups (REQ-002) ---------------------------------------------


def _unit_at_cosine(similarity: float) -> list[float]:
    """Return a vector whose cosine similarity with ``vec(1.0)`` is exactly ``similarity``."""
    return vec(similarity, math.sqrt(1.0 - similarity**2))


def test_req_002_find_similar_memory_matches_at_threshold_and_not_below(store: Storage) -> None:
    _add_memory(store, 1, "at threshold", embedding=_unit_at_cosine(0.92))
    _add_memory(store, 2, "below threshold", embedding=_unit_at_cosine(0.91))
    assert store.find_similar_memory(vec(1.0), 0.92) == "mem-1"
    assert store.find_similar_memory(vec(1.0), 0.93) is None
    assert store.find_similar_memory(vec(1.0), 0.91) == "mem-1"


def test_req_002_find_similar_memory_returns_the_closest_match(store: Storage) -> None:
    _add_memory(store, 1, "near", embedding=_unit_at_cosine(0.95))
    _add_memory(store, 2, "nearer", embedding=_unit_at_cosine(0.99))
    assert store.find_similar_memory(vec(1.0), 0.92) == "mem-2"


def test_req_002_find_similar_memory_ignores_interaction_chunks_and_empty_store(store: Storage) -> None:
    assert store.find_similar_memory(vec(1.0), 0.92) is None
    _add_interaction(store, 1, embedding=vec(1.0))
    _add_memory(store, 2, "unembedded")
    assert store.find_similar_memory(vec(1.0), 0.92) is None


def test_req_002_find_similar_memory_works_on_the_python_backend(python_store: Storage) -> None:
    _add_memory(python_store, 1, "at threshold", embedding=_unit_at_cosine(0.92))
    assert python_store.find_similar_memory(vec(1.0), 0.92) == "mem-1"
    assert python_store.find_similar_memory(vec(0.0, 1.0), 0.92) is None


def test_req_002_find_memory_by_normalised_text_ignores_case_spacing_and_edge_punctuation(store: Storage) -> None:
    _add_memory(store, 1, "The  Brain uses SQLite.")
    _add_memory(store, 2, "other memory")
    assert store.find_memory_by_normalised_text("  the brain\tuses sqlite!! ") == "mem-1"
    assert store.find_memory_by_normalised_text("(The brain uses SQLite)") == "mem-1"
    assert store.find_memory_by_normalised_text("the brain uses postgres") is None
    assert store.find_memory_by_normalised_text("...") is None


# --- expansion (REQ-003) -----------------------------------------------------


def _chain(store: Storage) -> None:
    """A links X. B links X and Y. C links Y only. D links nothing."""
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, "memory a", entities=[("X", "tool")], importance=0.1),
        _extracted(2, "memory b", entities=[("X", "tool"), ("Y", "tool")], importance=0.2),
        _extracted(3, "memory c", entities=[("Y", "tool")], importance=0.3),
        _extracted(4, "memory d", importance=0.9),
    ])


def test_req_003_expand_reaches_c_in_two_hops_via_x_and_y(store: Storage) -> None:
    _chain(store)
    hits = store.expand_memories(["xmem-1"], hops=2)
    assert [(h.memory_id, h.hops, h.via) for h in hits] == [
        ("xmem-2", 1, ["X"]), ("xmem-3", 2, ["X", "Y"])]


def test_req_003_expand_with_one_hop_excludes_c(store: Storage) -> None:
    _chain(store)
    hits = store.expand_memories(["xmem-1"], hops=1)
    assert [h.memory_id for h in hits] == ["xmem-2"]


def test_req_003_expand_via_uses_the_stored_name(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, entities=[("Azure  OpenAI", "tool")]),
        _extracted(2, entities=[("azure openai", "tool")])])
    assert [h.via for h in store.expand_memories(["xmem-1"], hops=1)] == [["Azure  OpenAI"]]


def test_req_003_expand_excludes_seeds_and_lists_each_memory_once_at_its_smallest_hops(store: Storage) -> None:
    _add_interaction(store, 1)
    # A-X-B, B-Y-C, A-Z-C: C is 1 hop from A through Z and 2 hops through X and Y.
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, entities=[("X", "tool"), ("Z", "tool")]),
        _extracted(2, entities=[("X", "tool"), ("Y", "tool")]),
        _extracted(3, entities=[("Y", "tool"), ("Z", "tool")])])
    hits = store.expand_memories(["xmem-1", "xmem-2"], hops=3)
    assert [(h.memory_id, h.hops) for h in hits] == [("xmem-3", 1)]
    assert [h.memory_id for h in store.expand_memories(["xmem-1"], hops=3)] == ["xmem-2", "xmem-3"]


def test_req_003_expand_orders_by_hops_then_importance_descending(store: Storage) -> None:
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(1, entities=[("X", "tool")]),
        _extracted(2, entities=[("X", "tool")], importance=0.2),
        _extracted(3, entities=[("X", "tool"), ("Y", "tool")], importance=0.8),
        _extracted(4, entities=[("Y", "tool")], importance=1.0)])
    hits = store.expand_memories(["xmem-1"], hops=2)
    assert [(h.memory_id, h.hops) for h in hits] == [("xmem-3", 1), ("xmem-2", 1), ("xmem-4", 2)]


def test_req_003_expand_with_no_seeds_or_no_links_returns_empty(store: Storage) -> None:
    _chain(store)
    assert store.expand_memories([], hops=2) == []
    assert store.expand_memories(["xmem-4"], hops=3) == []


@pytest.mark.parametrize("hops", [0, 4, -1])
def test_req_003_expand_rejects_hops_outside_one_to_three(store: Storage, hops: int) -> None:
    with pytest.raises(ValueError, match="hops"):
        store.expand_memories(["xmem-1"], hops=hops)


def test_req_003_expand_through_a_hub_entity_stays_fast(store: Storage) -> None:
    """150 memories share one entity. A path-per-row walk grows as N to the power of hops."""
    _add_interaction(store, 1)
    store.store_extraction("int-1", "2026-02-01T00:00:00Z", [
        _extracted(n, f"hub memory {n}", entities=[("Claude", "tool"), (f"own-{n}", "other")])
        for n in range(150)])
    started = time.monotonic()
    hits = store.expand_memories(["xmem-0"], hops=3)
    assert time.monotonic() - started < 1.0
    assert len(hits) == 149
    assert {h.hops for h in hits} == {1}
    assert all(h.via == ["Claude"] for h in hits)
