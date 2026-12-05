"""Storage interface: the schema, migrations, and all SQL (U3, ADR-0001).

Only the core service process uses this module (ADR-0002). The schema is in
``docs/da-brain/data-contract.md``. Every write method runs in one transaction.
This module never logs or prints stored text.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import sqlite3
import struct
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import sqlite_vec

from da_brain.models import (
    EXTRACTION_STATUSES,
    ChunkHit,
    ChunkInput,
    ExpandedHit,
    ExtractedMemory,
    InteractionRow,
    MemoryRow,
    OwnerType,
    normalise_name,
)

SCHEMA_VERSION = 2

# Stored vectors are float32, so a cosine of exactly the threshold can come back a few
# millionths short. This slack keeps "at the threshold" a match.
SIMILARITY_SLACK = 1e-6
_MIN_HOPS, _MAX_HOPS = 1, 3

log = logging.getLogger("da_brain.storage")

_WORD = re.compile(r"\w+")

_SCHEMA = (
    """
    create table if not exists interactions (
        id text primary key,
        request_id text not null,
        session_id text not null,
        timestamp text not null,
        user_request text not null,
        assistant_output text not null,
        tags text not null default '[]'
    )
    """,
    "create unique index if not exists ux_interactions_request_id on interactions(request_id)",
    "create index if not exists ix_interactions_timestamp on interactions(timestamp)",
    """
    create table if not exists memories (
        id text primary key,
        request_id text not null,
        created_at text not null,
        updated_at text not null,
        category text not null
            check (category in ('fact', 'preference', 'project', 'decision')),
        content text not null,
        source_interaction_id text references interactions(id),
        importance_score real not null default 0.5
            check (importance_score between 0 and 1),
        tags text not null default '[]'
    )
    """,
    "create unique index if not exists ux_memories_request_id on memories(request_id)",
    "create index if not exists ix_memories_created_at on memories(created_at)",
    "create index if not exists ix_memories_category on memories(category)",
    """
    create table if not exists chunks (
        id integer primary key autoincrement,
        owner_type text not null check (owner_type in ('memory', 'interaction')),
        owner_id text not null,
        seq integer not null,
        text text not null,
        model text
    )
    """,
    "create unique index if not exists ux_chunks_owner on chunks(owner_type, owner_id, seq)",
    "create index if not exists ix_chunks_unembedded on chunks(id) where model is null",
    """
    create virtual table if not exists chunk_fts using fts5(
        text, content='chunks', content_rowid='id'
    )
    """,
    """
    create trigger if not exists chunks_ai after insert on chunks begin
        insert into chunk_fts(rowid, text) values (new.id, new.text);
    end
    """,
    """
    create trigger if not exists chunks_ad after delete on chunks begin
        insert into chunk_fts(chunk_fts, rowid, text) values ('delete', old.id, old.text);
    end
    """,
    """
    create trigger if not exists chunks_au after update of text on chunks begin
        insert into chunk_fts(chunk_fts, rowid, text) values ('delete', old.id, old.text);
        insert into chunk_fts(rowid, text) values (new.id, new.text);
    end
    """,
    """
    create table if not exists schema_version (
        version integer primary key,
        applied_at text not null
    )
    """,
)

_SCHEMA_V2 = (
    "alter table interactions add column extraction_status text not null default 'pending' "
    "check (extraction_status in ('pending', 'done', 'paused', 'failed'))",
    "create index if not exists ix_interactions_extraction_status on interactions(extraction_status)",
    """
    create table if not exists entities (
        id integer primary key autoincrement,
        name text not null,
        normalized_name text not null unique,
        type text not null
    )
    """,
    """
    create table if not exists memory_entities (
        memory_id text not null references memories(id),
        entity_id integer not null references entities(id),
        primary key (memory_id, entity_id)
    )
    """,
    "create index if not exists ix_memory_entities_entity on memory_entities(entity_id)",
    """
    create table if not exists relations (
        id integer primary key autoincrement,
        subject_entity_id integer not null references entities(id),
        predicate text not null,
        object_entity_id integer not null references entities(id),
        source_memory_id text not null references memories(id),
        unique (subject_entity_id, predicate, object_entity_id)
    )
    """,
    "create index if not exists ix_relations_subject on relations(subject_entity_id)",
    "create index if not exists ix_relations_object on relations(object_entity_id)",
)

# One breadth-first step: each frontier memory, a shared entity, and a linked memory.
_EXPAND_STEP_SQL = """
    select own.memory_id, e.name, linked.memory_id
    from memory_entities own
    join entities e on e.id = own.entity_id
    join memory_entities linked on linked.entity_id = e.id and linked.memory_id <> own.memory_id
    where own.memory_id in (select value from json_each(:frontier))
"""

_MEMORY_COLUMNS = ("id, request_id, created_at, updated_at, category, content, "
                   "source_interaction_id, importance_score, tags")
_INTERACTION_COLUMNS = ("id, request_id, session_id, timestamp, user_request, "
                        "assistant_output, tags")


def _memory_row(row: tuple) -> MemoryRow:
    return MemoryRow(id=row[0], request_id=row[1], created_at=row[2], updated_at=row[3],
                     category=row[4], content=row[5], source_interaction_id=row[6],
                     importance_score=row[7], tags=json.loads(row[8]))


def _interaction_row(row: tuple) -> InteractionRow:
    return InteractionRow(id=row[0], request_id=row[1], session_id=row[2], timestamp=row[3],
                          user_request=row[4], assistant_output=row[5], tags=json.loads(row[6]))


def _fts_query(text: str) -> str:
    """Quote every word, so FTS5 syntax in user text is plain text."""
    return " OR ".join(f'"{word}"' for word in _WORD.findall(text))


def _unpack_vector(blob: bytes) -> list[float]:
    return list(struct.unpack(f"{len(blob) // 4}f", blob))


_EDGE_NOISE = re.compile(r"^[\W_]+|[\W_]+$")


def _normalise_text(text: str) -> str:
    """Lower case, single spaces, and no edge punctuation or whitespace."""
    return _EDGE_NOISE.sub("", normalise_name(text))


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity of two vectors, 0.0 when either has no length."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return 0.0 if norm == 0.0 else dot / norm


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

    Every method except ``connect`` shares one lazily opened connection,
    guarded by a lock. Call ``close`` to release it.
    """

    def __init__(self, db_path: Path, dimensions: int = 1536) -> None:
        self.db_path = Path(db_path)
        self.dimensions = dimensions
        self.vector_backend: str | None = None
        self._conn: sqlite3.Connection | None = None
        self._lock = threading.RLock()

    # --- connection ---------------------------------------------------------

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False,
                               isolation_level=None)
        conn.execute("pragma journal_mode=wal")
        conn.execute("pragma foreign_keys=ON")
        conn.execute("pragma busy_timeout=5000")
        try:
            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)
            self.vector_backend = "sqlite-vec"
        except Exception as exc:  # noqa: BLE001 - any load failure selects the fallback
            self.vector_backend = "python"
            log.warning("event=vector_backend_fallback vector_backend=python error=%s",
                        type(exc).__name__)
        return conn

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = self.connect()
        return self._conn

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Run one write transaction. Roll back on any error."""
        with self._lock:
            conn = self._connection()
            conn.execute("begin immediate")
            try:
                yield conn
            except BaseException:
                conn.execute("rollback")
                raise
            conn.execute("commit")

    # --- schema -------------------------------------------------------------

    def migrate(self) -> int:
        with self._lock:
            if self.schema_version() == 1:
                self._backup_v1()
            with self._transaction() as conn:
                for statement in _SCHEMA:
                    conn.execute(statement)
                if self.vector_backend == "sqlite-vec":
                    conn.execute("create virtual table if not exists chunk_vec using vec0("
                                 f"embedding float[{int(self.dimensions)}])")
                else:
                    conn.execute("create table if not exists chunk_vec_py ("
                                 "chunk_id integer primary key, embedding blob not null)")
                applied = conn.execute("select max(version) from schema_version").fetchone()[0] or 0
                self._record_version(conn, 1)
                if applied < 2:
                    for statement in _SCHEMA_V2:
                        conn.execute(statement)
                    self._record_version(conn, 2)
        return self.schema_version()

    @staticmethod
    def _record_version(conn: sqlite3.Connection, version: int) -> None:
        conn.execute("insert or ignore into schema_version(version, applied_at) values (?, ?)",
                     (version, datetime.now(UTC).isoformat()))

    def _backup_v1(self) -> None:
        """Copy a version 1 brain to ``{db_path}.v1.bak`` at mode 0600. Never overwrite a backup."""
        backup = self.db_path.with_name(self.db_path.name + ".v1.bak")
        if backup.exists():
            return
        partial = backup.with_name(backup.name + ".partial")
        partial.unlink(missing_ok=True)
        os.close(os.open(partial, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        target = sqlite3.connect(str(partial))
        try:
            self._connection().backup(target)
        finally:
            target.close()
        partial.chmod(0o600)
        partial.replace(backup)

    def schema_version(self) -> int:
        with self._lock:
            conn = self._connection()
            try:
                row = conn.execute("select max(version) from schema_version").fetchone()
            except sqlite3.OperationalError:
                return 0
            return row[0] or 0

    # --- writes -------------------------------------------------------------

    def store_memory(self, request_id: str, memory_id: str, created_at: str, category: str,
                     content: str, tags: list[str], importance_score: float,
                     source_interaction_id: str | None, chunks: list[ChunkInput]) -> str:
        with self._transaction() as conn:
            existing = self._find_by_request(conn, request_id)
            if existing is not None:
                return existing[1]
            conn.execute(
                f"insert into memories({_MEMORY_COLUMNS}) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (memory_id, request_id, created_at, created_at, category, content,
                 source_interaction_id, importance_score, json.dumps(tags)))
            self._insert_chunks(conn, "memory", memory_id, chunks)
        return memory_id

    def store_interaction(self, request_id: str, interaction_id: str, session_id: str,
                          timestamp: str, user_request: str, assistant_output: str,
                          tags: list[str], chunks: list[ChunkInput]) -> str:
        with self._transaction() as conn:
            existing = self._find_by_request(conn, request_id)
            if existing is not None:
                return existing[1]
            conn.execute(
                f"insert into interactions({_INTERACTION_COLUMNS}) values (?, ?, ?, ?, ?, ?, ?)",
                (interaction_id, request_id, session_id, timestamp, user_request,
                 assistant_output, json.dumps(tags)))
            self._insert_chunks(conn, "interaction", interaction_id, chunks)
        return interaction_id

    def find_by_request(self, request_id: str) -> tuple[str, str] | None:
        """Return ``(owner_type, row_id)`` for a stored request id, or None."""
        with self._lock:
            return self._find_by_request(self._connection(), request_id)

    @staticmethod
    def _find_by_request(conn: sqlite3.Connection, request_id: str) -> tuple[str, str] | None:
        row = conn.execute("select id from memories where request_id = ?",
                           (request_id,)).fetchone()
        if row is not None:
            return ("memory", row[0])
        row = conn.execute("select id from interactions where request_id = ?",
                           (request_id,)).fetchone()
        if row is not None:
            return ("interaction", row[0])
        return None

    def _insert_chunks(self, conn: sqlite3.Connection, owner_type: str, owner_id: str,
                       chunks: list[ChunkInput]) -> None:
        for chunk in chunks:
            embedded = chunk.embedding is not None
            model = (chunk.model or "unknown") if embedded else None
            cursor = conn.execute(
                "insert into chunks(owner_type, owner_id, seq, text, model) "
                "values (?, ?, ?, ?, ?)",
                (owner_type, owner_id, chunk.seq, chunk.text, model))
            if embedded:
                self._put_vector(conn, cursor.lastrowid, chunk.embedding)

    def _put_vector(self, conn: sqlite3.Connection, chunk_id: int,
                    vector: list[float]) -> None:
        blob = sqlite_vec.serialize_float32(vector)
        if self.vector_backend == "sqlite-vec":
            conn.execute("delete from chunk_vec where rowid = ?", (chunk_id,))
            conn.execute("insert into chunk_vec(rowid, embedding) values (?, ?)",
                         (chunk_id, blob))
        else:
            if len(vector) != self.dimensions:
                raise ValueError("embedding: wrong number of dimensions")
            conn.execute("insert or replace into chunk_vec_py(chunk_id, embedding) "
                         "values (?, ?)", (chunk_id, blob))

    # --- embedding fill -----------------------------------------------------

    def unembedded_chunks(self, limit: int = 100) -> list[tuple[int, str]]:
        """Return ``(chunk_id, text)`` for chunks with no embedding."""
        with self._lock:
            rows = self._connection().execute(
                "select id, text from chunks where model is null order by id limit ?",
                (limit,)).fetchall()
        return [(r[0], r[1]) for r in rows]

    def set_chunk_embedding(self, chunk_id: int, vector: list[float], model: str) -> None:
        with self._transaction() as conn:
            cursor = conn.execute("update chunks set model = ? where id = ?",
                                  (model, chunk_id))
            if cursor.rowcount == 0:
                raise ValueError("chunk_id: no such chunk")
            self._put_vector(conn, chunk_id, vector)

    # --- search -------------------------------------------------------------

    def keyword_search(self, query: str, limit: int) -> list[ChunkHit]:
        """FTS5 search. Quote each query word so FTS syntax in user text never errors."""
        match = _fts_query(query)
        if not match or limit <= 0:
            return []
        with self._lock:
            rows = self._connection().execute(
                "select c.id, c.owner_type, c.owner_id from chunk_fts "
                "join chunks c on c.id = chunk_fts.rowid "
                "where chunk_fts match ? order by bm25(chunk_fts), c.id limit ?",
                (match, limit)).fetchall()
        return [ChunkHit(owner_type=r[1], owner_id=r[2], chunk_id=r[0], rank=i)
                for i, r in enumerate(rows, start=1)]

    def vector_search(self, vector: list[float], limit: int) -> list[ChunkHit]:
        if limit <= 0:
            return []
        with self._lock:
            conn = self._connection()
            if self.vector_backend == "sqlite-vec":
                rows = conn.execute(
                    "select rowid, distance from chunk_vec "
                    "where embedding match ? and k = ? order by distance",
                    (sqlite_vec.serialize_float32(vector), limit)).fetchall()
                ids = [r[0] for r in rows]
            else:
                ids = self._python_nearest(conn, vector, limit)
            owners = self._chunk_owners(conn, ids)
        return [ChunkHit(owner_type=owners[cid][0], owner_id=owners[cid][1], chunk_id=cid,
                         rank=i)
                for i, cid in enumerate((c for c in ids if c in owners), start=1)]

    @staticmethod
    def _python_nearest(conn: sqlite3.Connection, vector: list[float], limit: int) -> list[int]:
        scored: list[tuple[float, int]] = []
        for chunk_id, blob in conn.execute("select chunk_id, embedding from chunk_vec_py"):
            scored.append((1.0 - cosine_similarity(vector, _unpack_vector(blob)), chunk_id))
        scored.sort()
        return [chunk_id for _, chunk_id in scored[:limit]]

    @staticmethod
    def _chunk_owners(conn: sqlite3.Connection,
                      ids: list[int]) -> dict[int, tuple[OwnerType, str]]:
        if not ids:
            return {}
        marks = ", ".join("?" for _ in ids)
        rows = conn.execute(
            f"select id, owner_type, owner_id from chunks where id in ({marks})", ids)
        return {r[0]: (r[1], r[2]) for r in rows}

    # --- reads --------------------------------------------------------------

    def get_memory(self, memory_id: str) -> MemoryRow | None:
        with self._lock:
            row = self._connection().execute(
                f"select {_MEMORY_COLUMNS} from memories where id = ?",
                (memory_id,)).fetchone()
        return None if row is None else _memory_row(row)

    def get_interaction(self, interaction_id: str) -> InteractionRow | None:
        with self._lock:
            row = self._connection().execute(
                f"select {_INTERACTION_COLUMNS} from interactions where id = ?",
                (interaction_id,)).fetchone()
        return None if row is None else _interaction_row(row)

    def recent_memories(self, limit: int = 10) -> list[MemoryRow]:
        """Newest first by ``created_at``. Leaves out extracted preferences and decisions."""
        return self._memories("where not (source_interaction_id is not null "
                              "and category in ('preference', 'decision'))", (), limit)

    def project_memories(self, limit: int = 20) -> list[MemoryRow]:
        """Category ``project``, newest first."""
        return self._memories("where category = 'project'", (), limit)

    def all_memories(self) -> list[MemoryRow]:
        return self._memories("", (), -1)

    def _memories(self, where: str, params: tuple, limit: int) -> list[MemoryRow]:
        with self._lock:
            rows = self._connection().execute(
                f"select {_MEMORY_COLUMNS} from memories {where} "
                "order by created_at desc, id desc limit ?", (*params, limit)).fetchall()
        return [_memory_row(r) for r in rows]

    def count_rows(self) -> dict[str, int]:
        """Return counts for ``interactions``, ``memories``, and ``chunks``."""
        with self._lock:
            conn = self._connection()
            return {table: conn.execute(f"select count(*) from {table}").fetchone()[0]
                    for table in ("interactions", "memories", "chunks")}

    # --- extraction status --------------------------------------------------

    def pending_interactions(self, limit: int = 1) -> list[InteractionRow]:
        """Interactions awaiting extraction, oldest first."""
        with self._lock:
            rows = self._connection().execute(
                f"select {_INTERACTION_COLUMNS} from interactions where extraction_status = 'pending' "
                "order by timestamp, rowid limit ?", (limit,)).fetchall()
        return [_interaction_row(r) for r in rows]

    def extraction_status(self, interaction_id: str) -> str | None:
        with self._lock:
            row = self._connection().execute(
                "select extraction_status from interactions where id = ?",
                (interaction_id,)).fetchone()
        return None if row is None else row[0]

    def set_extraction_status(self, interaction_id: str, status: str) -> None:
        if status not in EXTRACTION_STATUSES:
            raise ValueError("status: must be one of " + ", ".join(EXTRACTION_STATUSES))
        with self._transaction() as conn:
            cursor = conn.execute("update interactions set extraction_status = ? where id = ?",
                                  (status, interaction_id))
            if cursor.rowcount == 0:
                raise ValueError("interaction_id: no such interaction")

    def resume_paused(self) -> int:
        """Move every paused interaction back to pending. Return how many moved."""
        with self._transaction() as conn:
            return conn.execute("update interactions set extraction_status = 'pending' "
                                "where extraction_status = 'paused'").rowcount

    def pause_pending(self) -> int:
        """Move every pending interaction to paused. Return how many moved."""
        with self._transaction() as conn:
            return conn.execute("update interactions set extraction_status = 'paused' "
                                "where extraction_status = 'pending'").rowcount

    def extraction_counts(self) -> dict[str, int]:
        counts = dict.fromkeys(EXTRACTION_STATUSES, 0)
        with self._lock:
            rows = self._connection().execute(
                "select extraction_status, count(*) from interactions group by extraction_status")
            counts.update(dict(rows.fetchall()))
        return counts

    # --- extraction results and the entity graph ------------------------------

    def store_extraction(self, interaction_id: str, created_at: str,
                         memories: list[ExtractedMemory]) -> list[str]:
        """Store the memories of one extraction and mark the interaction done, in one transaction.

        A memory whose ``request_id`` exists already is skipped. Return the ids it stored.
        """
        stored: list[str] = []
        with self._transaction() as conn:
            for memory in memories:
                if self._find_by_request(conn, memory.request_id) is not None:
                    continue
                self._insert_extracted_memory(conn, interaction_id, created_at, memory)
                stored.append(memory.memory_id)
            conn.execute("update interactions set extraction_status = 'done' where id = ?",
                         (interaction_id,))
        return stored

    def _insert_extracted_memory(self, conn: sqlite3.Connection, interaction_id: str,
                                 created_at: str, memory: ExtractedMemory) -> None:
        conn.execute(
            f"insert into memories({_MEMORY_COLUMNS}) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (memory.memory_id, memory.request_id, created_at, created_at, memory.category,
             memory.content, interaction_id, memory.importance_score, json.dumps(memory.tags)))
        self._insert_chunks(conn, "memory", memory.memory_id, memory.chunks)
        for entity in memory.entities:
            entity_id = self._entity_id(conn, entity.name, entity.type)
            conn.execute("insert or ignore into memory_entities(memory_id, entity_id) values (?, ?)",
                         (memory.memory_id, entity_id))
        for relation in memory.relations:
            conn.execute(
                "insert or ignore into relations(subject_entity_id, predicate, object_entity_id, "
                "source_memory_id) values (?, ?, ?, ?)",
                (self._entity_id(conn, relation.subject, "other"), relation.predicate,
                 self._entity_id(conn, relation.object, "other"), memory.memory_id))

    @staticmethod
    def _entity_id(conn: sqlite3.Connection, name: str, entity_type: str) -> int:
        """Return the entity row for a name. The first spelling and type seen stay."""
        normalized = normalise_name(name)
        conn.execute("insert or ignore into entities(name, normalized_name, type) values (?, ?, ?)",
                     (name, normalized, entity_type))
        return conn.execute("select id from entities where normalized_name = ?",
                            (normalized,)).fetchone()[0]

    def entities_for_memory(self, memory_id: str) -> list[tuple[str, str]]:
        """Return ``(name, type)`` for each entity a memory links to."""
        with self._lock:
            rows = self._connection().execute(
                "select e.name, e.type from memory_entities me join entities e on e.id = me.entity_id "
                "where me.memory_id = ? order by e.id", (memory_id,)).fetchall()
        return [(r[0], r[1]) for r in rows]

    def relation_count(self) -> int:
        with self._lock:
            return self._connection().execute("select count(*) from relations").fetchone()[0]

    def expand_memories(self, seed_memory_ids: list[str], hops: int) -> list[ExpandedHit]:
        """Follow memory to entity to memory links up to ``hops`` steps from the seeds.

        Each memory appears once, at its smallest hop count. ``via`` holds the entity names
        along that path. The seeds are not in the result.
        """
        if not _MIN_HOPS <= hops <= _MAX_HOPS:
            raise ValueError(f"hops: must be between {_MIN_HOPS} and {_MAX_HOPS}")
        if not seed_memory_ids:
            return []
        # A breadth-first walk with a visited set. One query per hop keeps the cost linear
        # in the links, where a path-per-row recursive query grows as N to the power of hops.
        paths: dict[str, list[str]] = {memory_id: [] for memory_id in seed_memory_ids}
        found: dict[str, tuple[int, list[str]]] = {}
        frontier = list(paths)
        with self._lock:
            conn = self._connection()
            for hop in range(1, hops + 1):
                step: dict[str, list[str]] = {}
                rows = conn.execute(_EXPAND_STEP_SQL, {"frontier": json.dumps(frontier)}).fetchall()
                for source, entity_name, target in rows:
                    if target in paths:
                        continue
                    via = paths[source] + [entity_name]
                    # Keep the smallest path by its JSON text, so the choice is stable.
                    if target not in step or json.dumps(via) < json.dumps(step[target]):
                        step[target] = via
                if not step:
                    break
                for target, via in step.items():
                    paths[target] = via
                    found[target] = (hop, via)
                frontier = list(step)
            importance = dict(conn.execute(
                "select id, importance_score from memories where id in (select value from json_each(?))",
                (json.dumps(list(found)),)).fetchall())
        ordered = sorted(found, key=lambda m: (found[m][0], -importance.get(m, 0.0), m))
        return [ExpandedHit(memory_id=m, hops=found[m][0], via=found[m][1]) for m in ordered]

    # --- duplicate lookups ----------------------------------------------------

    def find_similar_memory(self, vector: list[float], threshold: float) -> str | None:
        """Return the memory with a chunk at cosine similarity ``threshold`` or more, closest first."""
        best_id, best_similarity = None, threshold - SIMILARITY_SLACK
        for memory_id, stored in self._memory_vectors():
            similarity = cosine_similarity(vector, stored)
            if similarity >= best_similarity:
                best_id, best_similarity = memory_id, similarity
        return best_id

    def _memory_vectors(self) -> list[tuple[str, list[float]]]:
        table, key = (("chunk_vec", "rowid") if self.vector_backend == "sqlite-vec"
                      else ("chunk_vec_py", "chunk_id"))
        with self._lock:
            rows = self._connection().execute(
                f"select c.owner_id, v.embedding from chunks c join {table} v on v.{key} = c.id "
                "where c.owner_type = 'memory'").fetchall()
        return [(r[0], _unpack_vector(r[1])) for r in rows]

    def find_memory_by_normalised_text(self, text: str) -> str | None:
        """Return a memory whose content equals ``text`` after normalising both."""
        wanted = _normalise_text(text)
        if not wanted:
            return None
        with self._lock:
            rows = self._connection().execute(
                "select id, content from memories order by created_at, id").fetchall()
        return next((row[0] for row in rows if _normalise_text(row[1]) == wanted), None)
