"""U6 tests: expanded search through the entity graph (REQ-003, ADR-0010, ADR-0005)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import anyio
import httpx2
import pytest
from mcp import Client

from da_brain.client import CoreClient, CoreValidationError
from da_brain.config import Settings
from da_brain.embedder import EmbeddingError, FakeEmbedder
from da_brain.mcp_server import build_server
from da_brain.models import ChunkInput, ExtractedEntity, ExtractedMemory
from da_brain.search import hybrid_search
from da_brain.storage import Storage

DIMENSIONS = 64
STAMP = "2026-02-01T00:00:00+00:00"
RELEASE_1_KEYS = {"type", "id", "timestamp", "snippet", "score", "category"}


class DownEmbedder:
    """An embedder that always fails, so only keyword hits count as direct results.

    The fake embedder ranks every stored chunk as a vector hit, which would make
    every memory a direct result.
    """

    model = "down"
    dimensions = DIMENSIONS

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingError("The embedder is down.")


@pytest.fixture
def embedder() -> DownEmbedder:
    return DownEmbedder()


@pytest.fixture
def storage(tmp_path: Path) -> Iterator[Storage]:
    store = Storage(tmp_path / "brain.db", DIMENSIONS)
    store.migrate()
    yield store
    store.close()


def extracted(name: str, text: str, entities: list[str],
              importance: float = 0.5) -> ExtractedMemory:
    return ExtractedMemory(
        memory_id=f"mem-{name}", request_id=f"req-{name}", category="fact", content=text,
        importance_score=importance,
        chunks=[ChunkInput(seq=0, text=text, embedding=None, model=None)],
        entities=[ExtractedEntity(name=e, type="other") for e in entities], tags=[])


def store_extraction(storage: Storage, memories: list[ExtractedMemory]) -> None:
    storage.store_interaction(
        request_id="req-int-1", interaction_id="int-1", session_id="sess-1", timestamp=STAMP,
        user_request="source request", assistant_output="source output", tags=[], chunks=[])
    storage.store_extraction("int-1", STAMP, memories)


def seed_chain(storage: Storage, embedder: DownEmbedder) -> None:
    """A links X; B links X and Y; C links Y only. Only A holds the word zebracorn."""
    store_extraction(storage, [
        extracted("A", "zebracorn grazes by the river", ["X"]),
        extracted("B", "lantern harbor meadow", ["X", "Y"]),
        extracted("C", "willow orchard summit", ["Y"]),
    ])


def ids(response: dict[str, Any]) -> list[str]:
    return [r["id"] for r in response["results"]]


def by_id(response: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["id"]: r for r in response["results"]}


# --- hybrid_search -----------------------------------------------------------------


def test_req_003_ac2_two_hop_expansion_reaches_c_with_hops_and_via(
        storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    found = by_id(hybrid_search(storage, embedder, "zebracorn", 10, expand=True, hops=2))

    assert found["mem-C"]["hops"] == 2
    assert found["mem-C"]["via"] == ["X", "Y"]
    assert found["mem-B"]["hops"] == 1
    assert found["mem-B"]["via"] == ["X"]


def test_req_003_ac2_expand_false_leaves_c_out(storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    response = hybrid_search(storage, embedder, "zebracorn", 10)

    assert "mem-C" not in ids(response)
    assert "mem-A" in ids(response)


def test_req_003_one_hop_reaches_b_but_not_c(storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    found = by_id(hybrid_search(storage, embedder, "zebracorn", 10, expand=True, hops=1))

    assert "mem-C" not in found
    assert found["mem-B"]["hops"] == 1


def test_req_003_direct_results_carry_hops_zero_and_empty_via(
        storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    for expand in (False, True):
        direct = by_id(hybrid_search(storage, embedder, "zebracorn", 10, expand=expand))["mem-A"]
        assert direct["hops"] == 0
        assert direct["via"] == []
        assert RELEASE_1_KEYS <= set(direct)


def test_req_003_expanded_result_has_the_memory_result_shape(
        storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    expanded = by_id(hybrid_search(storage, embedder, "zebracorn", 10, expand=True))["mem-C"]

    assert RELEASE_1_KEYS <= set(expanded)
    assert expanded["type"] == "memory"
    assert expanded["timestamp"] == STAMP
    assert expanded["snippet"] == "willow orchard summit"
    assert expanded["category"] == "fact"
    assert expanded["score"] == 0.0


def test_req_003_direct_hits_rank_before_expanded_hits(storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    response = hybrid_search(storage, embedder, "zebracorn", 10, expand=True)

    assert ids(response)[0] == "mem-A"
    assert ids(response)[-2:] == ["mem-B", "mem-C"]
    assert len(ids(response)) == len(set(ids(response)))


def test_req_003_expansion_stays_within_limit(storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    response = hybrid_search(storage, embedder, "zebracorn", 2, expand=True)

    assert ids(response) == ["mem-A", "mem-B"]


def test_req_003_direct_hit_is_not_repeated_as_an_expanded_hit(
        storage: Storage, embedder: DownEmbedder) -> None:
    store_extraction(storage, [
        extracted("A", "zebracorn one", ["X"]),
        extracted("B", "zebracorn two", ["X"]),
    ])

    response = hybrid_search(storage, embedder, "zebracorn", 10, expand=True)

    assert sorted(ids(response)) == ["mem-A", "mem-B"]
    assert all(r["hops"] == 0 for r in response["results"])


def test_req_003_expansion_keeps_the_vector_flag(storage: Storage, embedder: DownEmbedder) -> None:
    seed_chain(storage, embedder)

    assert hybrid_search(storage, embedder, "zebracorn", 10, expand=True)["vector"] is False
    assert hybrid_search(storage, FakeEmbedder(DIMENSIONS), "zebracorn", 10, expand=True)["vector"] is True


@pytest.mark.parametrize("hops", [0, 4])
def test_req_003_ac3_hops_outside_range_raises_value_error_naming_hops(
        storage: Storage, embedder: DownEmbedder, hops: int) -> None:
    seed_chain(storage, embedder)

    with pytest.raises(ValueError, match="hops"):
        hybrid_search(storage, embedder, "zebracorn", 10, expand=True, hops=hops)


# --- client ------------------------------------------------------------------------


def recording_client(settings: Settings, seen: list[httpx2.Request]) -> CoreClient:
    def handle(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"results": [], "vector": False})

    client = CoreClient(settings)
    client._http = httpx2.Client(transport=httpx2.MockTransport(handle), base_url="http://localhost")
    return client


def test_req_003_client_sends_expand_and_hops_only_when_expand_is_true(settings: Settings) -> None:
    seen: list[httpx2.Request] = []
    with recording_client(settings, seen) as client:
        client.search("zebra", limit=5)
        client.search("zebra", limit=5, expand=True, hops=3)

    plain, expanded = (dict(r.url.params) for r in seen)
    assert plain == {"q": "zebra", "limit": "5"}
    assert expanded == {"q": "zebra", "limit": "5", "expand": "true", "hops": "3"}


# --- MCP tool ----------------------------------------------------------------------


class StubClient:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.error = error

    def search(self, query: str, limit: int = 10, expand: bool = False, hops: int = 2) -> dict[str, Any]:
        self.calls.append({"query": query, "limit": limit, "expand": expand, "hops": hops})
        if self.error:
            raise self.error
        return {"results": [], "vector": False}


def call_search_brain(stub: StubClient, arguments: dict[str, Any]) -> Any:
    async def main() -> Any:
        async with Client(build_server(stub)) as mcp_client:  # type: ignore[arg-type]
            return await mcp_client.call_tool("search_brain", arguments)

    return anyio.run(main)


def test_req_003_search_brain_passes_expand_and_hops_to_the_client() -> None:
    stub = StubClient()

    call_search_brain(stub, {"query": "zebra", "expand": True, "hops": 3})

    assert stub.calls == [{"query": "zebra", "limit": 10, "expand": True, "hops": 3}]


def test_req_003_search_brain_defaults_to_no_expansion() -> None:
    stub = StubClient()

    call_search_brain(stub, {"query": "zebra"})

    assert stub.calls == [{"query": "zebra", "limit": 10, "expand": False, "hops": 2}]


def test_req_003_search_brain_surfaces_a_hops_rejection_as_a_tool_error() -> None:
    stub = StubClient(error=CoreValidationError("hops", "must be between 1 and 3"))

    result = call_search_brain(stub, {"query": "zebra", "expand": True, "hops": 4})

    assert result.is_error
    assert "hops" in result.content[0].text


def test_req_003_search_brain_description_explains_expansion() -> None:
    async def main() -> Any:
        async with Client(build_server(StubClient())) as mcp_client:  # type: ignore[arg-type]
            return await mcp_client.list_tools()

    tool = next(t for t in anyio.run(main).tools if t.name == "search_brain")

    assert {"query", "limit", "expand", "hops"} == set(tool.input_schema["properties"])
    assert "expand" in tool.description.lower()
    assert "entit" in tool.description.lower()
