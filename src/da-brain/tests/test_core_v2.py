"""U7 tests: expanded search and extraction counts on the core API, extractor settings (REQ-001, REQ-003, REQ-004).

The tests build the real app, storage, journal, and writer in a temporary folder with the fake embedder.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from types import SimpleNamespace

import pytest
from starlette.testclient import TestClient

from da_brain import core
from da_brain.config import Settings
from da_brain.embedder import FakeEmbedder
from da_brain.extractor import Extractor
from da_brain.journal import Journal
from da_brain.models import EXTRACTION_STATUSES
from da_brain.storage import Storage
from da_brain.vault import Vault
from da_brain.writer import Writer

DIMENSIONS = 16
MEMORY = {"content": "Prefers tabs over spaces", "category": "preference", "tags": ["style"]}
INTERACTION = {"request": "What is the plan?", "output": "Ship the core first.", "session_id": "s-1"}
ACCEPT_SECONDS = 1.0


@dataclass
class Stack:
    settings: Settings
    storage: Storage
    embedder: FakeEmbedder
    journal: Journal
    writer: Writer
    client: TestClient


@pytest.fixture
def stack(settings: Settings) -> Iterator[Stack]:
    settings.ensure_home()
    storage = Storage(settings.db_path, DIMENSIONS)
    storage.migrate()
    embedder = FakeEmbedder(DIMENSIONS)
    journal = Journal(settings.journal_dir)
    writer = Writer(storage, embedder, journal, Vault(settings.vault_dir))
    client = TestClient(core.create_app(settings, storage, embedder, journal, writer))
    writer.start()
    yield Stack(settings, storage, embedder, journal, writer, client)
    writer.stop()
    storage.close()


def post_interaction(stack: Stack) -> str:
    """Post one interaction, wait for the writer to store it, and return its row id."""
    request_id = stack.client.post("/v1/interactions", json=INTERACTION).json()["request_id"]
    assert stack.writer.drain(5)
    found = stack.storage.find_by_request(request_id)
    assert found is not None
    return found[1]


# --- REQ-003 AC-3: search parameters --------------------------------------------


@pytest.mark.parametrize("hops", ["0", "4", "-1", "many"])
def test_req_003_search_rejects_a_hops_bound_with_422_naming_hops(stack: Stack, hops: str) -> None:
    response = stack.client.get("/v1/search", params={"q": "tabs", "hops": hops})

    assert response.status_code == 422
    assert response.json()["field"] == "hops"


@pytest.mark.parametrize("expand", ["maybe", "1", ""])
def test_req_003_search_rejects_a_bad_expand_with_422_naming_expand(stack: Stack, expand: str) -> None:
    response = stack.client.get("/v1/search", params={"q": "tabs", "expand": expand})

    assert response.status_code == 422
    assert response.json()["field"] == "expand"


def test_req_003_search_with_expand_true_returns_results_with_hops_and_via(stack: Stack) -> None:
    stack.client.post("/v1/memories", json=MEMORY)
    assert stack.writer.drain(5)

    response = stack.client.get("/v1/search", params={"q": "tabs", "expand": "TRUE", "hops": 2})

    assert response.status_code == 200
    results = response.json()["results"]
    assert results
    assert all({"hops", "via"} <= set(result) for result in results)


def test_req_003_search_without_expand_returns_the_direct_hits(stack: Stack) -> None:
    stack.client.post("/v1/memories", json=MEMORY)
    assert stack.writer.drain(5)

    response = stack.client.get("/v1/search", params={"q": "tabs", "expand": "false"})

    assert response.status_code == 200
    assert [result["hops"] for result in response.json()["results"]] == [0]


# --- REQ-004: health reports extraction counts ------------------------------------


def test_req_004_health_reports_extraction_counts_for_all_four_statuses(stack: Stack) -> None:
    ids = []
    for _ in range(3):
        stack.storage.store_interaction(
            str(len(ids)), f"id-{len(ids)}", "s-1", "2026-02-01T00:00:00Z", "q", "a", [], [])
        ids.append(f"id-{len(ids)}")
    stack.storage.set_extraction_status(ids[0], "done")
    stack.storage.set_extraction_status(ids[1], "paused")

    extraction = stack.client.get("/v1/health").json()["extraction"]

    assert set(extraction) == set(EXTRACTION_STATUSES)
    assert extraction == stack.storage.extraction_counts()
    assert extraction == {"pending": 1, "done": 1, "paused": 1, "failed": 0}


# --- REQ-001 AC-3: logging never waits --------------------------------------------


class BlockingClient:
    """A Claude client whose ``messages.create`` waits until the test releases it."""

    def __init__(self) -> None:
        self.entered = threading.Event()
        self.release = threading.Event()
        self.messages = self

    def create(self, **kwargs):
        self.entered.set()
        self.release.wait(30)
        block = SimpleNamespace(type="text", text='{"memories": []}')
        return SimpleNamespace(stop_reason="end_turn", content=[block])


def test_req_001_logging_returns_202_while_the_extractor_waits_on_claude(stack: Stack) -> None:
    client = BlockingClient()
    extractor = Extractor(stack.storage, stack.embedder, stack.journal, stack.writer,
                          key_provider=lambda: "sk-test-key", client_factory=lambda key: client,
                          poll_seconds=0.01)
    try:
        post_interaction(stack)
        extractor.start()
        assert client.entered.wait(5)

        started = time.monotonic()
        response = stack.client.post("/v1/interactions", json=INTERACTION)
        elapsed = time.monotonic() - started

        assert response.status_code == 202
        assert elapsed < ACCEPT_SECONDS
        assert stack.writer.drain(5)
        assert stack.storage.find_by_request(response.json()["request_id"]) is not None
    finally:
        client.release.set()
        extractor.stop()


# --- DA_BRAIN_EXTRACTOR -----------------------------------------------------------


def test_req_001_extractor_setting_defaults_to_claude(brain_home, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DA_BRAIN_EXTRACTOR", raising=False)

    assert Settings.from_env().extractor == "claude"


@pytest.mark.parametrize("value", ["claude", "off"])
def test_req_001_extractor_setting_reads_the_environment(brain_home, monkeypatch: pytest.MonkeyPatch,
                                                         value: str) -> None:
    monkeypatch.setenv("DA_BRAIN_EXTRACTOR", value)

    assert Settings.from_env().extractor == value


@pytest.mark.parametrize("value", ["bogus", "", "OFF"])
def test_req_001_extractor_setting_rejects_other_values_naming_the_variable(
        brain_home, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("DA_BRAIN_EXTRACTOR", value)

    with pytest.raises(ValueError, match="DA_BRAIN_EXTRACTOR"):
        Settings.from_env()


def test_req_001_test_environment_turns_the_extractor_off(settings: Settings) -> None:
    assert settings.extractor == "off"


def test_req_001_main_exits_2_for_a_bad_extractor_setting(brain_home, monkeypatch: pytest.MonkeyPatch,
                                                          capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("DA_BRAIN_EXTRACTOR", "bogus")
    monkeypatch.setattr(core._Server, "run", lambda self: pytest.fail("main served despite a bad setting"))

    with pytest.raises(SystemExit) as exit_info:
        core.main()

    assert exit_info.value.code == core.EXIT_BAD_CONFIG
    assert "DA_BRAIN_EXTRACTOR" in capsys.readouterr().err


class RecordingExtractor:
    """Stands in for ``Extractor`` and records whether it was built and started."""

    built: list[RecordingExtractor] = []

    def __init__(self, *args, **kwargs) -> None:
        self.args = args
        self.started = False
        RecordingExtractor.built.append(self)

    def start(self) -> None:
        self.started = True


@pytest.fixture
def recording(monkeypatch: pytest.MonkeyPatch) -> type[RecordingExtractor]:
    RecordingExtractor.built = []
    monkeypatch.setattr(core, "Extractor", RecordingExtractor)
    return RecordingExtractor


def test_req_001_start_extractor_builds_and_starts_it_when_the_setting_is_claude(
        stack: Stack, recording: type[RecordingExtractor], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DA_BRAIN_EXTRACTOR", "claude")
    settings = Settings.from_env()

    extractor = core.start_extractor(settings, stack.storage, stack.embedder, stack.journal, stack.writer)

    assert extractor is recording.built[0]
    assert extractor.started
    assert extractor.args == (stack.storage, stack.embedder, stack.journal, stack.writer)


def test_req_001_start_extractor_builds_nothing_when_the_setting_is_off(
        stack: Stack, recording: type[RecordingExtractor]) -> None:
    extractor = core.start_extractor(stack.settings, stack.storage, stack.embedder, stack.journal, stack.writer)

    assert extractor is None
    assert recording.built == []
