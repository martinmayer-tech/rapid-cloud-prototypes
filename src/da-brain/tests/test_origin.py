"""S-015 tests: memory origin labels and unverified extracted text (REQ-003, REQ-004)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp import Client

from da_brain import cli
from da_brain.embedder import FakeEmbedder
from da_brain.mcp_server import build_server
from da_brain.models import ChunkInput
from da_brain.search import hybrid_search, recent_context, render_recent_context
from da_brain.storage import Storage

DIMENSIONS = 64
WORD = "zebraword"


@pytest.fixture
def storage(tmp_path: Path) -> Iterator[Storage]:
    store = Storage(tmp_path / "brain.db", DIMENSIONS)
    store.migrate()
    yield store
    store.close()


def _chunks(text: str) -> list[ChunkInput]:
    return [ChunkInput(seq=0, text=text, embedding=None, model=None)]


def put_interaction(storage: Storage, name: str, text: str) -> str:
    storage.store_interaction(
        request_id=f"req-int-{name}", interaction_id=f"int-{name}", session_id="s",
        timestamp="2026-01-01T00:00:00+00:00", user_request=text, assistant_output="ok",
        tags=[], chunks=_chunks(text))
    return f"int-{name}"


def put_memory(storage: Storage, name: str, text: str, category: str = "fact",
               source: str | None = None, minute: int = 0) -> str:
    storage.store_memory(
        request_id=f"req-{name}", memory_id=f"mem-{name}",
        created_at=f"2026-01-02T00:{minute:02d}:00+00:00", category=category, content=text,
        tags=[], importance_score=0.5, source_interaction_id=source, chunks=_chunks(text))
    return f"mem-{name}"


def seed(storage: Storage) -> None:
    source = put_interaction(storage, "a", f"{WORD} chat")
    put_memory(storage, "saved", f"{WORD} saved fact", minute=1)
    put_memory(storage, "extr", f"{WORD} extracted fact", source=source, minute=2)


def test_req_003_results_carry_origin_saved_extracted_logged(storage: Storage) -> None:
    seed(storage)

    results = hybrid_search(storage, FakeEmbedder(DIMENSIONS), WORD, 10)["results"]

    origins = {r["id"]: r["origin"] for r in results}
    assert origins == {"mem-saved": "saved", "mem-extr": "extracted", "int-a": "logged"}


def test_req_003_expanded_results_carry_origin(storage: Storage) -> None:
    source = put_interaction(storage, "a", "unrelated")
    put_memory(storage, "x", "linked", source=source)
    from da_brain.search import _expanded_results  # noqa: PLC0415

    class Hit:
        memory_id, hops, via = "mem-x", 1, ["E"]

    class Fake:
        def expand_memories(self, seeds, hops):
            return [Hit()]

        get_memory = storage.get_memory

    expanded = _expanded_results(Fake(), [{"type": "memory", "id": "s"}], 5, 2)  # type: ignore[arg-type]
    assert expanded[0]["origin"] == "extracted"


def test_req_003_recent_context_leaves_out_extracted_preferences_and_decisions(storage: Storage) -> None:
    source = put_interaction(storage, "a", "chat")
    put_memory(storage, "pref", "planted preference", "preference", source, 1)
    put_memory(storage, "dec", "planted decision", "decision", source, 2)
    put_memory(storage, "fact", "extracted fact", "fact", source, 3)
    put_memory(storage, "proj", "extracted project", "project", source, 4)
    put_memory(storage, "spref", "saved preference", "preference", None, 5)

    context = recent_context(storage)

    recent = {m["id"]: m["origin"] for m in context["recent"]}
    assert recent == {"mem-spref": "saved", "mem-proj": "extracted", "mem-fact": "extracted"}
    assert [(m["id"], m["origin"]) for m in context["projects"]] == [("mem-proj", "extracted")]


class StubClient:
    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    def search(self, query: str, limit: int = 10, expand: bool = False, hops: int = 2) -> dict[str, Any]:
        return hybrid_search(self.storage, FakeEmbedder(DIMENSIONS), query, limit)

    def recent_context(self) -> dict[str, Any]:
        return recent_context(self.storage)


def test_req_003_mcp_marks_extracted_memories_unverified(storage: Storage) -> None:
    seed(storage)
    stub = StubClient(storage)

    async def main() -> str:
        async with Client(build_server(stub)) as c:  # type: ignore[arg-type]
            result = await c.call_tool("search_brain", {"query": WORD})
            return result.content[0].text

    results = {r["id"]: r for r in json.loads(anyio.run(main))["results"]}

    assert results["mem-extr"]["snippet"].startswith("(extracted, unverified) ")
    assert results["mem-saved"]["snippet"].startswith("(saved) ")
    assert results["int-a"]["snippet"].startswith(WORD)
    assert results["mem-extr"]["origin"] == "extracted"

    text = render_recent_context(stub.recent_context())
    assert "(extracted, unverified) " + f"{WORD} extracted fact" in text
    assert f"(saved) {WORD} saved fact" in text


def test_req_004_ask_context_marks_extracted_items_unverified() -> None:
    results = [
        {"type": "memory", "id": "m1", "timestamp": "t", "snippet": "a", "origin": "extracted"},
        {"type": "memory", "id": "m2", "timestamp": "t", "snippet": "b", "origin": "saved"},
        {"type": "interaction", "id": "i1", "timestamp": "t", "snippet": "c", "origin": "logged"},
    ]

    body = cli.build_user_message("Q?", results)

    assert "id: m1 | timestamp: t | origin: extracted, unverified\na" in body
    assert "id: m2 | timestamp: t | origin: saved\nb" in body
    assert "id: i1 | timestamp: t | origin: logged\nc" in body
    assert "extracted, unverified" in cli.SYSTEM_PROMPT
    assert "confirmed instructions" in cli.SYSTEM_PROMPT
