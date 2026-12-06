"""Schema version 2 upgrade tests (REQ-007).

The release 1 schema is copied into this file as a fixture, so the tests build a
genuine version 1 brain without the release 2 code.
"""

from __future__ import annotations

import os
import sqlite3
import stat
from contextlib import closing
from pathlib import Path

import pytest
import sqlite_vec

from da_brain import storage as storage_module
from da_brain.config import Settings
from da_brain.storage import Storage

DIMS = 8
MODEL = "fake-model"

V1_SCHEMA = (
    """create table interactions (
        id text primary key, request_id text not null, session_id text not null,
        timestamp text not null, user_request text not null, assistant_output text not null,
        tags text not null default '[]')""",
    "create unique index ux_interactions_request_id on interactions(request_id)",
    "create index ix_interactions_timestamp on interactions(timestamp)",
    """create table memories (
        id text primary key, request_id text not null, created_at text not null,
        updated_at text not null,
        category text not null check (category in ('fact', 'preference', 'project', 'decision')),
        content text not null, source_interaction_id text references interactions(id),
        importance_score real not null default 0.5 check (importance_score between 0 and 1),
        tags text not null default '[]')""",
    "create unique index ux_memories_request_id on memories(request_id)",
    "create index ix_memories_created_at on memories(created_at)",
    "create index ix_memories_category on memories(category)",
    """create table chunks (
        id integer primary key autoincrement,
        owner_type text not null check (owner_type in ('memory', 'interaction')),
        owner_id text not null, seq integer not null, text text not null, model text)""",
    "create unique index ux_chunks_owner on chunks(owner_type, owner_id, seq)",
    "create index ix_chunks_unembedded on chunks(id) where model is null",
    "create virtual table chunk_fts using fts5(text, content='chunks', content_rowid='id')",
    """create trigger chunks_ai after insert on chunks begin
        insert into chunk_fts(rowid, text) values (new.id, new.text); end""",
    """create trigger chunks_ad after delete on chunks begin
        insert into chunk_fts(chunk_fts, rowid, text) values ('delete', old.id, old.text); end""",
    """create trigger chunks_au after update of text on chunks begin
        insert into chunk_fts(chunk_fts, rowid, text) values ('delete', old.id, old.text);
        insert into chunk_fts(rowid, text) values (new.id, new.text); end""",
    "create table schema_version (version integer primary key, applied_at text not null)",
)

# Columns that exist in both schema versions, so the row comparison ignores extraction_status.
DATA_TABLES = {
    "interactions": "id, request_id, session_id, timestamp, user_request, assistant_output, tags",
    "memories": "id, request_id, created_at, updated_at, category, content, "
                "source_interaction_id, importance_score, tags",
    "chunks": "id, owner_type, owner_id, seq, text, model",
    "chunk_vec": "rowid, embedding",
}


def _vector(seed: float) -> bytes:
    return sqlite_vec.serialize_float32([seed] + [0.5] * (DIMS - 1))


def build_v1_brain(db_path: Path) -> None:
    """Write a version 1 brain with interactions, memories, chunks, and vectors."""
    with closing(sqlite3.connect(str(db_path), isolation_level=None)) as conn:
        conn.execute("pragma journal_mode=wal")
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        for statement in V1_SCHEMA:
            conn.execute(statement)
        conn.execute(f"create virtual table chunk_vec using vec0(embedding float[{DIMS}])")
        conn.execute("insert into schema_version values (1, '2026-11-01T00:00:00+00:00')")
        for n in range(3):
            conn.execute("insert into interactions values (?, ?, 's1', ?, ?, ?, '[]')",
                         (f"int-{n}", f"req-i{n}", f"2026-11-01T00:00:0{n}Z", f"ask {n}", f"reply {n}"))
            conn.execute("insert into memories values (?, ?, ?, ?, 'fact', ?, ?, 0.7, '[\"t\"]')",
                         (f"mem-{n}", f"req-m{n}", f"2026-11-01T00:01:0{n}Z",
                          f"2026-11-01T00:01:0{n}Z", f"remember {n}", f"int-{n}"))
        for n in range(3):
            for owner_type, owner_id in (("memory", f"mem-{n}"), ("interaction", f"int-{n}")):
                cursor = conn.execute(
                    "insert into chunks(owner_type, owner_id, seq, text, model) values (?, ?, 0, ?, ?)",
                    (owner_type, owner_id, f"text {owner_id}", MODEL))
                conn.execute("insert into chunk_vec(rowid, embedding) values (?, ?)",
                             (cursor.lastrowid, _vector(n + 1.0)))


def snapshot(db_path: Path) -> dict[str, list[tuple]]:
    """Return the version 1 columns of every data table, in a fixed order."""
    with closing(sqlite3.connect(str(db_path))) as conn:
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        return {table: conn.execute(f"select {columns} from {table} order by 1").fetchall()
                for table, columns in DATA_TABLES.items()}


def versions(db_path: Path) -> list[int]:
    with closing(sqlite3.connect(str(db_path))) as conn:
        return [r[0] for r in conn.execute("select version from schema_version order by version")]


def backup_path(db_path: Path) -> Path:
    return db_path.with_name(db_path.name + ".v1.bak")


@pytest.fixture
def v1_brain(settings: Settings) -> Path:
    build_v1_brain(settings.db_path)
    return settings.db_path


def test_req_007_upgrade_keeps_every_row_and_marks_interactions_pending(v1_brain: Path) -> None:
    before = snapshot(v1_brain)
    storage = Storage(v1_brain, dimensions=DIMS)
    assert storage.migrate() == 2
    assert versions(v1_brain) == [1, 2]
    assert snapshot(v1_brain) == before
    assert storage.extraction_counts() == {"pending": 3, "done": 0, "paused": 0, "failed": 0}


def test_req_007_upgrade_writes_backup_at_mode_0600(v1_brain: Path) -> None:
    before = snapshot(v1_brain)
    Storage(v1_brain, dimensions=DIMS).migrate()
    backup = backup_path(v1_brain)
    assert backup.name == "brain.db.v1.bak"
    assert stat.S_IMODE(os.stat(backup).st_mode) == 0o600
    assert versions(backup) == [1]
    assert snapshot(backup) == before
    with closing(sqlite3.connect(str(backup))) as conn:
        columns = [r[1] for r in conn.execute("pragma table_info(interactions)")]
    assert "extraction_status" not in columns


def test_req_007_upgrade_creates_the_version_2_objects(v1_brain: Path) -> None:
    Storage(v1_brain, dimensions=DIMS).migrate()
    with closing(sqlite3.connect(str(v1_brain))) as conn:
        names = {r[0] for r in conn.execute("select name from sqlite_master")}
        columns = {r[1]: r for r in conn.execute("pragma table_info(interactions)")}
    assert {"entities", "memory_entities", "relations", "ix_interactions_extraction_status",
            "ix_memory_entities_entity", "ix_relations_subject", "ix_relations_object"} <= names
    status = columns["extraction_status"]
    assert status[2].lower() == "text"
    assert status[3] == 1
    assert status[4] == "'pending'"


def test_req_007_extraction_status_check_rejects_unknown_status(v1_brain: Path) -> None:
    Storage(v1_brain, dimensions=DIMS).migrate()
    with closing(sqlite3.connect(str(v1_brain))) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute("update interactions set extraction_status = 'bogus'")


def test_req_007_second_start_changes_nothing(v1_brain: Path) -> None:
    first = Storage(v1_brain, dimensions=DIMS)
    first.migrate()
    first.close()
    with closing(sqlite3.connect(str(v1_brain))) as conn:
        schema_before = conn.execute("select type, name, sql from sqlite_master order by name").fetchall()
        applied_before = conn.execute("select * from schema_version order by version").fetchall()
    backup_before = backup_path(v1_brain).read_bytes()
    second = Storage(v1_brain, dimensions=DIMS)
    assert second.migrate() == 2
    second.close()
    with closing(sqlite3.connect(str(v1_brain))) as conn:
        assert conn.execute("select type, name, sql from sqlite_master order by name").fetchall() == schema_before
        assert conn.execute("select * from schema_version order by version").fetchall() == applied_before
    assert backup_path(v1_brain).read_bytes() == backup_before


def test_req_007_new_brain_gets_both_versions_and_no_backup(settings: Settings) -> None:
    storage = Storage(settings.db_path, dimensions=DIMS)
    assert storage.migrate() == 2
    assert versions(settings.db_path) == [1, 2]
    assert not backup_path(settings.db_path).exists()
    assert storage.migrate() == 2
    assert not backup_path(settings.db_path).exists()


def test_req_007_existing_backup_is_never_overwritten(v1_brain: Path) -> None:
    backup = backup_path(v1_brain)
    backup.write_bytes(b"earlier backup")
    Storage(v1_brain, dimensions=DIMS).migrate()
    assert backup.read_bytes() == b"earlier backup"
    assert versions(v1_brain) == [1, 2]


def test_req_007_failure_during_upgrade_rolls_back_and_keeps_backup(
        v1_brain: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    before = snapshot(v1_brain)
    good = storage_module._SCHEMA_V2
    monkeypatch.setattr(storage_module, "_SCHEMA_V2", (*good, "this is not sql"))
    storage = Storage(v1_brain, dimensions=DIMS)
    with pytest.raises(sqlite3.OperationalError):
        storage.migrate()
    storage.close()
    assert versions(v1_brain) == [1]
    assert snapshot(v1_brain) == before
    with closing(sqlite3.connect(str(v1_brain))) as conn:
        names = {r[0] for r in conn.execute("select name from sqlite_master")}
        columns = [r[1] for r in conn.execute("pragma table_info(interactions)")]
    assert "entities" not in names
    assert "extraction_status" not in columns
    assert backup_path(v1_brain).exists()
    monkeypatch.setattr(storage_module, "_SCHEMA_V2", good)
    retry = Storage(v1_brain, dimensions=DIMS)
    assert retry.migrate() == 2
    assert snapshot(backup_path(v1_brain)) == before
