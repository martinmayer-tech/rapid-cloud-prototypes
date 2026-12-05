"""Extraction durability tests (REQ-001 AC-3): logging never waits, loses nothing, and doubles nothing.

The core wiring is unit U7's job. These tests drive the extractor, the journal, and the writer
directly, as the core will run them.
"""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

import pytest
from test_extractor import FakeClient, Rig, interaction_id, memory, ok

from da_brain.extractor import Extractor
from da_brain.writer import Writer


class BlockingClient(FakeClient):
    """A client whose call waits on ``release``. ``entered`` is set once a call starts."""

    def __init__(self, *replies) -> None:
        super().__init__(*replies)
        self.entered = threading.Event()
        self.release = threading.Event()

    def create(self, **kwargs):
        self.entered.set()
        self.release.wait(30)
        return super().create(**kwargs)


@pytest.fixture
def rig_factory(tmp_path: Path, request: pytest.FixtureRequest):
    def build(client, *, start_writer: bool = True) -> Rig:
        rig = Rig(tmp_path, client)
        if start_writer:
            rig.writer.start()
            request.addfinalizer(rig.writer.stop)
        return rig
    return build


def _wait_for(condition, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_req_001_logging_a_new_interaction_does_not_wait_for_a_blocked_extraction(rig_factory) -> None:
    client = BlockingClient(ok([memory("slow fact")]))
    rig = rig_factory(client)
    rig.add(1)
    rig.extractor.start()
    try:
        assert client.entered.wait(10), "the extractor never called the client"
        started = time.monotonic()
        entry = rig.journal.append("req-new", "interaction", "2026-01-01T00:01:00Z", {
            "request": "A new request while extraction blocks", "output": "A reply",
            "session_id": "sess-2", "tags": []})
        rig.writer.submit(entry)
        assert _wait_for(lambda: rig.storage.find_by_request("req-new") is not None)
        assert time.monotonic() - started < 5
        assert not client.release.is_set()
        assert rig.storage.extraction_status(interaction_id(1)) == "pending"
    finally:
        client.release.set()
        rig.extractor.stop()
    assert rig.writer.drain(10)


def test_req_001_a_failing_client_leaves_logging_and_the_interaction_intact(rig_factory) -> None:
    client = FakeClient(RuntimeError("the client broke"))
    rig = rig_factory(client)
    ident = rig.add(1)
    rig.extractor.start()
    try:
        assert _wait_for(lambda: len(client.calls) >= 1)
        entry = rig.journal.append("req-new", "interaction", "2026-01-01T00:01:00Z", {
            "request": "Still accepted", "output": "Yes", "session_id": "sess-2", "tags": []})
        rig.writer.submit(entry)
        assert _wait_for(lambda: rig.storage.find_by_request("req-new") is not None)
    finally:
        rig.extractor.stop()
    assert rig.storage.get_interaction(ident) is not None


def test_req_001_a_crash_after_the_journal_write_stores_each_memory_once_after_restart(
        rig_factory, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    rig = rig_factory(FakeClient(ok([memory("durable fact alpha"), memory("durable fact beta")])), start_writer=False)
    ident = rig.add(1)
    assert rig.extractor.run_once() == "done"
    # The core stops here. The entry sits in the journal, and the writer never ran.
    assert rig.journal.count() == 1
    assert rig.storage.extraction_status(ident) == "pending"
    assert rig.memories() == []
    saved = rig.journal.entries()[0]

    # A new extractor sees the journal entry and does not call the API again.
    second_client = FakeClient(ok([memory("must not store")]))
    restarted = Rig(rig.storage.db_path.parent, second_client)
    assert restarted.extractor.run_once() == "idle"
    assert second_client.calls == []

    # A fresh writer replays the journal and stores the memories once.
    writer = Writer(rig.storage, rig.embedder, rig.journal, rig.vault)
    writer.start()
    try:
        assert writer.drain(10)
        first_pass = rig.memories()
        assert [m.content for m in first_pass] == ["durable fact alpha", "durable fact beta"]
        assert all(m.source_interaction_id == ident for m in first_pass)
        assert all(rig.vault.path_for(m).exists() for m in first_pass)
        assert rig.storage.extraction_status(ident) == "done"
        assert rig.journal.count() == 0

        # The journal file comes back, as after a crash between the commit and the delete.
        rig.journal.append(saved.request_id, "extraction", saved.received_at, saved.payload)
        writer.submit(rig.journal.entries()[0])
        assert writer.drain(10)
    finally:
        writer.stop()
    assert [m.id for m in rig.memories()] == [m.id for m in first_pass]
    assert rig.storage.count_rows()["memories"] == 2
    assert rig.journal.count() == 0
    assert any("event=replay_skipped" in r.getMessage() for r in caplog.records)

    # A third extractor finds the interaction done and calls nothing.
    third_client = FakeClient(ok([memory("must not store either")]))
    assert Rig(rig.storage.db_path.parent, third_client).extractor.run_once() == "idle"
    assert third_client.calls == []


def test_req_001_a_vault_failure_keeps_the_memories_and_the_status(rig_factory) -> None:
    rig = rig_factory(FakeClient(ok([memory("fact with a broken vault")])))
    ident = rig.add(1)
    rig.vault.write = lambda memory_row: (_ for _ in ()).throw(OSError("disk full"))  # type: ignore[method-assign]
    assert rig.run() == "done"
    assert [m.content for m in rig.memories()] == ["fact with a broken vault"]
    assert rig.storage.extraction_status(ident) == "done"
    assert rig.journal.count() == 0


def test_req_001_an_extractor_is_a_plain_object_until_started(rig_factory) -> None:
    rig = rig_factory(FakeClient(ok([])))
    assert isinstance(rig.extractor, Extractor)
    assert not any(t.name == "da-brain-extractor" for t in threading.enumerate())


def test_req_001_an_extraction_the_writer_cannot_store_marks_the_interaction_failed(
        rig_factory, monkeypatch: pytest.MonkeyPatch) -> None:
    rig = rig_factory(FakeClient(ok([memory("never stored")])))
    ident = rig.add(1)

    def boom(*args, **kwargs):
        raise RuntimeError("store broke")

    monkeypatch.setattr(rig.writer, "_store_extraction", boom)
    assert rig.extractor.run_once() == "done"
    assert rig.writer.drain(10)
    assert rig.storage.extraction_status(ident) == "failed"
    assert rig.journal.failed_contains(rig.extractor._request_id(ident))
    assert rig.extractor.run_once() == "idle"
    assert len(rig.client.calls) == 1


def test_req_001_a_status_write_failure_in_the_writer_fail_path_is_logged_and_survived(
        rig_factory, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    rig = rig_factory(FakeClient(ok([memory("never stored")])))
    rig.add(1)

    def boom(*args, **kwargs):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(rig.writer, "_store_extraction", boom)
    monkeypatch.setattr(rig.storage, "set_extraction_status", boom)
    rig.extractor.run_once()
    assert rig.writer.drain(10)
    text = "\n".join(r.getMessage() for r in caplog.records)
    assert "event=status_failed_update_failed" in text and "error=RuntimeError" in text
    assert "secret detail" not in text
