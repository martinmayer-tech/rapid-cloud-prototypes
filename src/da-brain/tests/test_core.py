"""U5 tests: the core API, the write journal, and the single writer.

The tests build the real app, storage, journal, and writer in a temporary
folder. They use the fake embedder and a fake vault, so they do not depend on
the vault or search code.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from da_brain import core, search
from da_brain.config import Settings
from da_brain.embedder import EmbeddingError, FakeEmbedder
from da_brain.journal import Journal
from da_brain.storage import Storage
from da_brain.writer import Writer

DIMENSIONS = 16
SENTINEL = "ZQXJ-SENTINEL-7731"
FILE_NAME = re.compile(r"^\d{20}-[0-9a-f-]{36}\.json$")


class FakeVault:
    """Records calls, and fails on demand."""

    def __init__(self) -> None:
        self.written: list[str] = []
        self.repaired: list[int] = []
        self.fail = False

    def write(self, memory) -> Path:
        if self.fail:
            raise OSError("vault disk is full")
        self.written.append(memory.id)
        return Path("fake")

    def repair(self, memories) -> int:
        self.repaired.append(len(memories))
        return 0


class FailingEmbedder:
    model = "failing"
    dimensions = DIMENSIONS

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingError("The embedder is down.")


@dataclass
class Stack:
    settings: Settings
    storage: Storage
    embedder: object
    journal: Journal
    vault: FakeVault
    writer: Writer
    client: TestClient


@pytest.fixture
def build(settings: Settings):
    """Return a factory for a running stack. Stop every writer at teardown."""
    made: list[Stack] = []

    def factory(embedder=None, vault=None, start: bool = True) -> Stack:
        settings.ensure_home()
        storage = Storage(settings.db_path, DIMENSIONS)
        storage.migrate()
        embedder = embedder or FakeEmbedder(DIMENSIONS)
        journal = Journal(settings.journal_dir)
        vault = vault or FakeVault()
        writer = Writer(storage, embedder, journal, vault)
        app = core.create_app(settings, storage, embedder, journal, writer)
        stack = Stack(settings, storage, embedder, journal, vault, writer, TestClient(app))
        made.append(stack)
        if start:
            writer.start()
        return stack

    yield factory
    for stack in made:
        stack.writer.hold.clear()
        stack.writer.stop()
        stack.storage.close()


@pytest.fixture
def stack(build) -> Stack:
    return build()


MEMORY = {"content": "Prefers tabs over spaces", "category": "preference", "tags": ["style"]}
INTERACTION = {"request": "What is the plan?", "output": "Ship the core first.", "session_id": "s-1"}


def wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


# --- REQ-002 save memory ------------------------------------------------------


def test_req_002_post_memory_journals_then_stores_row(stack: Stack) -> None:
    stack.writer.hold.set()
    response = stack.client.post("/v1/memories", json=MEMORY)

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "queued"
    uuid.UUID(body["request_id"])
    files = list(stack.settings.journal_dir.glob("*.json"))
    assert len(files) == 1
    assert FILE_NAME.match(files[0].name)
    assert files[0].name.endswith(f"-{body['request_id']}.json")
    saved = json.loads(files[0].read_text())
    assert set(saved) == {"request_id", "kind", "received_at", "payload"}
    assert saved["kind"] == "memory"
    assert saved["received_at"].endswith("Z")

    stack.writer.hold.clear()
    assert stack.writer.drain(5)
    found = stack.storage.find_by_request(body["request_id"])
    assert found is not None and found[0] == "memory"
    row = stack.storage.get_memory(found[1])
    assert row.content == MEMORY["content"]
    assert row.tags == ["style"]
    assert row.created_at == saved["received_at"]
    assert stack.vault.written == [row.id]
    assert list(stack.settings.journal_dir.glob("*.json")) == []


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({**MEMORY, "content": ""}, "content"),
        ({**MEMORY, "content": "   "}, "content"),
        ({**MEMORY, "category": f"nope-{SENTINEL}"}, "category"),
        ({**MEMORY, "tags": ["Bad Tag"]}, "tags"),
        ({**MEMORY, "importance_score": 2}, "importance_score"),
        ({"category": "fact"}, "content"),
    ],
)
def test_req_002_invalid_memory_returns_422_and_journals_nothing(stack: Stack, body: dict, field: str) -> None:
    response = stack.client.post("/v1/memories", json=body)

    assert response.status_code == 422
    assert response.json()["field"] == field
    assert response.json()["error"]
    assert SENTINEL not in response.text
    assert stack.journal.count() == 0
    assert stack.storage.count_rows()["memories"] == 0


def test_req_002_invalid_json_body_returns_422(stack: Stack) -> None:
    response = stack.client.post(
        "/v1/memories", content=b"{not json", headers={"content-type": "application/json"}
    )

    assert response.status_code == 422
    assert "error" in response.json()
    assert stack.journal.count() == 0


# --- REQ-003 log interaction ----------------------------------------------------


def test_req_003_post_interaction_stores_row_with_chunks(stack: Stack) -> None:
    response = stack.client.post("/v1/interactions", json=INTERACTION)

    assert response.status_code == 202
    assert stack.writer.drain(5)
    found = stack.storage.find_by_request(response.json()["request_id"])
    assert found is not None and found[0] == "interaction"
    interaction = stack.storage.get_interaction(found[1])
    assert interaction.user_request == INTERACTION["request"]
    assert interaction.assistant_output == INTERACTION["output"]
    assert interaction.session_id == "s-1"
    assert stack.storage.count_rows()["chunks"] == 2
    assert stack.storage.unembedded_chunks() == []
    assert stack.vault.written == []


def test_req_003_long_interaction_chunks_request_and_output_separately(stack: Stack) -> None:
    long_request = " ".join(f"word{i}" for i in range(700))
    stack.client.post("/v1/interactions", json={**INTERACTION, "request": long_request})

    assert stack.writer.drain(5)
    conn = stack.storage.connect()
    seqs = [r[0] for r in conn.execute("select seq from chunks order by id")]
    conn.close()
    assert seqs == list(range(len(seqs)))
    assert len(seqs) >= 4


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({**INTERACTION, "session_id": "bad id with spaces"}, "session_id"),
        ({**INTERACTION, "request": ""}, "request"),
        ({**INTERACTION, "output": ""}, "output"),
        ({"request": "x", "output": "y"}, "session_id"),
    ],
)
def test_req_003_invalid_interaction_returns_422_and_journals_nothing(
    stack: Stack, body: dict, field: str
) -> None:
    response = stack.client.post("/v1/interactions", json=body)

    assert response.status_code == 422
    assert response.json()["field"] == field
    assert stack.journal.count() == 0


def test_req_003_post_returns_202_fast_while_writer_is_held(stack: Stack) -> None:
    stack.writer.hold.set()

    started = time.monotonic()
    response = stack.client.post("/v1/interactions", json=INTERACTION)
    elapsed = time.monotonic() - started

    assert response.status_code == 202
    assert elapsed < 1.0
    assert stack.storage.count_rows()["interactions"] == 0
    stack.writer.hold.clear()
    assert stack.writer.drain(5)
    assert stack.storage.count_rows()["interactions"] == 1


# --- queue status ----------------------------------------------------------------


def test_req_003_queue_status_moves_from_queued_to_stored(stack: Stack) -> None:
    stack.writer.hold.set()
    request_id = stack.client.post("/v1/interactions", json=INTERACTION).json()["request_id"]

    queued = stack.client.get(f"/v1/queue/{request_id}")
    assert queued.status_code == 200
    assert queued.json()["status"] == "queued"
    assert queued.json()["request_id"] == request_id

    stack.writer.hold.clear()
    assert stack.writer.drain(5)
    stored = stack.client.get(f"/v1/queue/{request_id}").json()
    assert stored["status"] == "stored"
    assert stored["row_id"] == stack.storage.find_by_request(request_id)[1]


def test_req_003_queue_status_unknown_id_returns_404(stack: Stack) -> None:
    response = stack.client.get(f"/v1/queue/{uuid.uuid4()}")

    assert response.status_code == 404
    assert "error" in response.json()
    assert stack.client.get("/v1/queue/not-a-uuid").status_code == 404


# --- failure handling ------------------------------------------------------------


def test_req_002_embedding_failure_still_stores_row_without_vector(build, caplog) -> None:
    stack = build(embedder=FailingEmbedder())
    caplog.set_level(logging.WARNING)

    response = stack.client.post("/v1/memories", json={**MEMORY, "content": f"note {SENTINEL}"})

    assert response.status_code == 202
    assert stack.writer.drain(5)
    request_id = response.json()["request_id"]
    assert stack.writer.status(request_id) == "stored"
    assert stack.storage.count_rows()["memories"] == 1
    assert len(stack.storage.unembedded_chunks()) == 1
    assert any("embedding_failed" in r.getMessage() for r in caplog.records)
    assert SENTINEL not in caplog.text


def test_req_009_repair_fills_missing_embeddings_and_calls_vault_repair(build) -> None:
    stack = build(embedder=FailingEmbedder())
    stack.client.post("/v1/memories", json=MEMORY)
    assert stack.writer.drain(5)
    assert len(stack.storage.unembedded_chunks()) == 1

    stack.writer.embedder = FakeEmbedder(DIMENSIONS)
    result = stack.writer.repair()

    assert result["embedded"] == 1
    assert stack.storage.unembedded_chunks() == []
    assert stack.vault.repaired[-1] == 1


def test_req_009_repair_with_embedder_down_keeps_chunks_and_does_not_raise(build) -> None:
    stack = build(embedder=FailingEmbedder())
    stack.client.post("/v1/memories", json=MEMORY)
    assert stack.writer.drain(5)

    result = stack.writer.repair()

    assert result["embedded"] == 0
    assert len(stack.storage.unembedded_chunks()) == 1


def test_req_006_vault_failure_keeps_row_and_logs_warning(build, caplog) -> None:
    vault = FakeVault()
    vault.fail = True
    stack = build(vault=vault)
    caplog.set_level(logging.WARNING)

    response = stack.client.post("/v1/memories", json=MEMORY)

    assert stack.writer.drain(5)
    request_id = response.json()["request_id"]
    assert stack.writer.status(request_id) == "stored"
    assert stack.storage.count_rows()["memories"] == 1
    assert stack.journal.count() == 0
    assert any("vault_failed" in r.getMessage() for r in caplog.records)


def test_req_009_unexpected_store_error_moves_entry_to_failed_and_continues(
    stack: Stack, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = stack.storage.store_interaction
    calls = {"n": 0}

    def flaky(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError(f"boom {SENTINEL}")
        return real(*args, **kwargs)

    monkeypatch.setattr(stack.storage, "store_interaction", flaky)
    stack.writer.hold.set()
    first = stack.client.post("/v1/interactions", json=INTERACTION).json()["request_id"]
    second = stack.client.post("/v1/interactions", json=INTERACTION).json()["request_id"]
    stack.writer.hold.clear()

    assert stack.writer.drain(5)
    assert stack.writer.status(first) == "failed"
    assert stack.writer.status(second) == "stored"
    failed = list((stack.settings.journal_dir / "failed").glob("*.json"))
    assert len(failed) == 1 and failed[0].name.endswith(f"-{first}.json")
    assert stack.journal.count() == 0
    assert stack.client.get(f"/v1/queue/{first}").json()["status"] == "failed"


def test_req_009_writer_logs_hold_no_request_text(stack: Stack, caplog) -> None:
    caplog.set_level(logging.DEBUG)

    stack.client.post("/v1/memories", json={**MEMORY, "content": f"secret {SENTINEL}"})
    stack.client.post(
        "/v1/interactions", json={**INTERACTION, "request": SENTINEL, "output": f"out {SENTINEL}"}
    )
    stack.client.post("/v1/memories", json={**MEMORY, "category": SENTINEL})
    assert stack.writer.drain(5)

    assert SENTINEL not in caplog.text


# --- journal ---------------------------------------------------------------------


def test_req_009_journal_file_names_sort_by_arrival(stack: Stack) -> None:
    stack.writer.hold.set()
    ids = [stack.client.post("/v1/interactions", json=INTERACTION).json()["request_id"] for _ in range(8)]

    names = sorted(p.name for p in stack.settings.journal_dir.glob("*.json"))
    assert [n.split("-", 1)[1].removesuffix(".json") for n in names] == ids
    assert [e.request_id for e in stack.journal.entries()] == ids
    assert stack.journal.count() == 8


def test_req_009_journal_skips_unreadable_files(stack: Stack) -> None:
    stack.writer.hold.set()
    good = stack.client.post("/v1/interactions", json=INTERACTION).json()["request_id"]
    (stack.settings.journal_dir / f"{time.time_ns():020d}-{uuid.uuid4()}.json").write_text("{broken")

    assert [e.request_id for e in stack.journal.entries()] == [good]


def test_req_009_journal_append_leaves_no_temporary_file(stack: Stack) -> None:
    stack.writer.hold.set()
    stack.client.post("/v1/interactions", json=INTERACTION)

    assert [p for p in stack.settings.journal_dir.iterdir() if p.suffix == ".tmp"] == []


def test_req_009_replay_stores_journal_in_order_and_skips_stored_ids(build) -> None:
    stack = build(start=False)
    first = str(uuid.uuid4())
    second = str(uuid.uuid4())
    stack.journal.append(first, "memory", "2026-01-01T00:00:00Z", dict(MEMORY))
    entry = stack.journal.append(second, "interaction", "2026-01-01T00:00:01Z", dict(INTERACTION))
    # A crash between commit and delete leaves a journal file for a stored row.
    stack.storage.store_interaction(second, str(uuid.uuid4()), "s-1", "2026-01-01T00:00:01Z",
                                    "r", "o", [], [])

    stack.writer.start()

    assert stack.writer.drain(5)
    assert stack.storage.count_rows()["memories"] == 1
    assert stack.storage.count_rows()["interactions"] == 1
    assert not entry.path.exists()
    assert stack.journal.count() == 0
    assert stack.writer.status(first) == "stored"


def test_req_009_start_runs_repair_in_the_background(build) -> None:
    stack = build()

    assert wait_for(lambda: bool(stack.vault.repaired))


# --- health, search, recent ------------------------------------------------------


def test_req_009_health_reports_schema_and_pending_writes(stack: Stack) -> None:
    stack.writer.hold.set()
    stack.client.post("/v1/interactions", json=INTERACTION)

    body = stack.client.get("/v1/health").json()

    assert body == {
        "status": "ok",
        "schema_version": stack.storage.schema_version(),
        "pending_writes": 1,
        "extraction": {"pending": 0, "done": 0, "paused": 0, "failed": 0},
    }


def test_req_004_search_route_passes_query_and_limit(stack: Stack, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict = {}

    def fake_search(storage, embedder, query, limit=10):
        seen.update(query=query, limit=limit)
        return {"results": [], "vector": True}

    monkeypatch.setattr(search, "hybrid_search", fake_search)

    response = stack.client.get("/v1/search", params={"q": "tabs", "limit": 5})

    assert response.status_code == 200
    assert response.json() == {"results": [], "vector": True}
    assert seen == {"query": "tabs", "limit": 5}
    stack.client.get("/v1/search", params={"q": "tabs"})
    assert seen["limit"] == 10


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({}, "q"),
        ({"q": ""}, "q"),
        ({"q": "x" * 2001}, "q"),
        ({"q": "x", "limit": 0}, "limit"),
        ({"q": "x", "limit": 51}, "limit"),
        ({"q": "x", "limit": "many"}, "limit"),
    ],
)
def test_req_004_search_route_rejects_bad_parameters(stack: Stack, params: dict, field: str) -> None:
    response = stack.client.get("/v1/search", params=params)

    assert response.status_code == 422
    assert response.json()["field"] == field


def test_req_005_recent_context_route_returns_search_module_result(
    stack: Stack, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(search, "recent_context", lambda storage: {"recent": [], "projects": []})

    response = stack.client.get("/v1/recent-context")

    assert response.status_code == 200
    assert response.json() == {"recent": [], "projects": []}


# --- writer unit behaviour --------------------------------------------------------


def test_req_009_writer_status_unknown_raises_key_error(stack: Stack) -> None:
    with pytest.raises(KeyError):
        stack.writer.status(str(uuid.uuid4()))


def test_req_009_drain_times_out_when_writer_is_held(stack: Stack) -> None:
    stack.writer.hold.set()
    stack.client.post("/v1/interactions", json=INTERACTION)

    assert stack.writer.drain(0.2) is False


def test_req_009_stop_finishes_current_entry_and_joins(build) -> None:
    stack = build()
    for _ in range(3):
        stack.client.post("/v1/interactions", json=INTERACTION)
    assert stack.writer.drain(5)

    stack.writer.stop()

    assert not any(t.name == "da-brain-writer" and t.is_alive() for t in threading.enumerate())
    assert stack.storage.count_rows()["interactions"] == 3


def test_req_009_writer_delay_env_slows_each_entry(build, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DA_BRAIN_WRITER_DELAY_MS", "150")
    stack = build()
    for _ in range(2):
        stack.client.post("/v1/interactions", json=INTERACTION)

    started = time.monotonic()
    assert stack.writer.drain(5)

    assert time.monotonic() - started >= 0.1
