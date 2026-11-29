"""Tests for the embedder and chunker (U4, ADR-0004, REQ-004, REQ-010).

No test here opens a network connection. The Azure tests replace the SDK
classes with fakes. One test marked ``azure`` uses the real service and skips
unless ``DA_BRAIN_AZURE_ENDPOINT`` is set.
"""

from __future__ import annotations

import itertools
import math
import os
import subprocess
import sys
from types import SimpleNamespace
from typing import ClassVar

import azure.identity
import openai
import pytest

from da_brain import embedder as emb
from da_brain.config import Settings
from da_brain.embedder import (
    AzureEmbedder,
    EmbeddingError,
    FakeEmbedder,
    chunk_text,
    make_embedder,
)

SECRET_TEXT = "the quick brown fox 4f9a-secret-marker"


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def norm(v: list[float]) -> float:
    return math.sqrt(sum(x * x for x in v))


# ---------------------------------------------------------------- FakeEmbedder


def test_req_010_fake_embedder_reports_model_and_dimensions() -> None:
    fake = FakeEmbedder(dimensions=64)
    assert fake.model == "fake-hash-v1"
    assert fake.dimensions == 64
    assert FakeEmbedder().dimensions == 1536


def test_req_010_fake_embedder_returns_unit_vectors_in_order() -> None:
    fake = FakeEmbedder(dimensions=128)
    vectors = fake.embed(["alpha beta", "gamma", "delta epsilon zeta"])
    assert len(vectors) == 3
    for vector in vectors:
        assert len(vector) == 128
        assert norm(vector) == pytest.approx(1.0)
    assert vectors[0] != vectors[1]


def test_req_010_fake_embedder_is_deterministic_across_processes() -> None:
    code = (
        "from da_brain.embedder import FakeEmbedder;"
        "print(repr(FakeEmbedder(32).embed(['Hello World, hello brain'])[0][:8]))"
    )
    outputs = set()
    for seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        result = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True
        )
        outputs.add(result.stdout)
    assert len(outputs) == 1
    assert repr(FakeEmbedder(32).embed(["Hello World, hello brain"])[0][:8]) + "\n" in outputs


def test_req_010_fake_embedder_ignores_case_and_punctuation() -> None:
    fake = FakeEmbedder(dimensions=256)
    a, b = fake.embed(["Hello, World!", "hello world"])
    assert a == b


def test_req_004_fake_embedder_shared_words_score_higher_than_unrelated() -> None:
    fake = FakeEmbedder(dimensions=1536)
    query, related, unrelated = fake.embed(
        [
            "deploy the container to azure",
            "how to deploy a container on azure today",
            "banana smoothie recipe with oats",
        ]
    )
    assert cosine(query, related) > cosine(query, unrelated)
    assert cosine(query, related) > 0.3


def test_req_010_fake_embedder_empty_text_is_zero_safe() -> None:
    fake = FakeEmbedder(dimensions=16)
    for text in ("", "   ", "!!! ???"):
        (vector,) = fake.embed([text])
        assert len(vector) == 16
        assert all(math.isfinite(x) for x in vector)
        assert norm(vector) == pytest.approx(1.0)


def test_req_010_fake_embedder_empty_list_returns_empty_list() -> None:
    assert FakeEmbedder(dimensions=16).embed([]) == []


# ------------------------------------------------------------------ chunk_text


def words(n: int, start: int = 0) -> str:
    return " ".join(f"w{i}" for i in range(start, start + n))


def test_req_004_chunk_text_blank_gives_no_chunks() -> None:
    assert chunk_text("") == []
    assert chunk_text("  \n\t ") == []


def test_req_004_chunk_text_short_text_is_one_stripped_chunk() -> None:
    assert chunk_text("  hello   brain\n") == ["hello   brain"]
    assert chunk_text(words(300)) == [words(300)]


def test_req_004_chunk_text_long_text_overlaps_and_covers_every_word() -> None:
    text = words(1000)
    chunks = chunk_text(text, max_words=100, overlap=20)
    assert len(chunks) > 1
    split = [c.split() for c in chunks]
    assert all(len(c) <= 100 for c in split)
    for before, after in itertools.pairwise(split):
        assert before[-20:] == after[:20]
    covered = {w for c in split for w in c}
    assert covered == set(text.split())
    assert split[-1][-1] == "w999"


def test_req_004_chunk_text_default_sizes_split_a_long_text() -> None:
    chunks = chunk_text(words(700))
    assert all(len(c.split()) <= 300 for c in chunks)
    assert len(chunks) == 3
    assert chunks[0].split()[-40:] == chunks[1].split()[:40]


def test_req_004_chunk_text_does_not_emit_a_tail_made_only_of_overlap() -> None:
    chunks = chunk_text(words(120), max_words=100, overlap=20)
    assert len(chunks) == 2
    assert chunks[1].split() == words(120).split()[80:]
    chunks = chunk_text(words(100), max_words=100, overlap=20)
    assert len(chunks) == 1


def test_req_004_chunk_text_rejects_overlap_not_below_max_words() -> None:
    with pytest.raises(ValueError):
        chunk_text("a b c", max_words=10, overlap=10)
    with pytest.raises(ValueError):
        chunk_text("a b c", max_words=10, overlap=11)


def test_req_004_chunk_text_rejects_non_positive_max_words() -> None:
    with pytest.raises(ValueError):
        chunk_text("a b c", max_words=0, overlap=0)


# --------------------------------------------------------------- AzureEmbedder


class FakeAzureClient:
    """Stands in for ``openai.AzureOpenAI``. It records calls and opens no socket."""

    instances: ClassVar[list[FakeAzureClient]] = []

    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs
        self.calls: list[dict[str, object]] = []
        self.reverse = False
        self.error: Exception | None = None
        self.embeddings = SimpleNamespace(create=self._create)
        FakeAzureClient.instances.append(self)

    def _create(self, **kwargs: object) -> SimpleNamespace:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        texts = kwargs["input"]
        data = [
            SimpleNamespace(index=i, embedding=[float(i), 0.5]) for i, _ in enumerate(texts)
        ]
        if self.reverse:
            data.reverse()
        return SimpleNamespace(data=data)


@pytest.fixture
def azure_sdk(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    FakeAzureClient.instances = []
    credentials: list[object] = []
    providers: list[tuple[object, str]] = []

    def credential() -> object:
        marker = object()
        credentials.append(marker)
        return marker

    def provider(cred: object, scope: str) -> object:
        providers.append((cred, scope))
        return lambda: "token"

    monkeypatch.setattr(openai, "AzureOpenAI", FakeAzureClient)
    monkeypatch.setattr(azure.identity, "DefaultAzureCredential", credential)
    monkeypatch.setattr(azure.identity, "get_bearer_token_provider", provider)
    return SimpleNamespace(credentials=credentials, providers=providers)


def test_req_004_azure_embedder_builds_the_client_lazily(azure_sdk: SimpleNamespace) -> None:
    embedder = AzureEmbedder("https://x.openai.azure.com", "dep", dimensions=1536)
    assert embedder.model == "text-embedding-3-small"
    assert embedder.dimensions == 1536
    assert FakeAzureClient.instances == []
    embedder.embed(["one"])
    embedder.embed(["two"])
    assert len(FakeAzureClient.instances) == 1


def test_req_004_azure_embedder_uses_entra_token_provider_and_no_key(
    azure_sdk: SimpleNamespace,
) -> None:
    AzureEmbedder("https://x.openai.azure.com", "dep").embed(["one"])
    (client,) = FakeAzureClient.instances
    assert client.kwargs["azure_endpoint"] == "https://x.openai.azure.com"
    assert callable(client.kwargs["azure_ad_token_provider"])
    assert client.kwargs["api_version"] == emb.AZURE_API_VERSION
    assert "api_key" not in client.kwargs
    assert azure_sdk.providers == [
        (azure_sdk.credentials[0], "https://cognitiveservices.azure.com/.default")
    ]


def test_req_004_azure_embedder_sends_deployment_as_model(azure_sdk: SimpleNamespace) -> None:
    AzureEmbedder("https://x.openai.azure.com", "my-deployment").embed(["a", "b"])
    (call,) = FakeAzureClient.instances[0].calls
    assert call["model"] == "my-deployment"
    assert call["input"] == ["a", "b"]


def test_req_004_azure_embedder_passes_dimensions_only_when_not_default(
    azure_sdk: SimpleNamespace,
) -> None:
    AzureEmbedder("https://x.openai.azure.com", "dep", dimensions=1536).embed(["a"])
    AzureEmbedder("https://x.openai.azure.com", "dep", dimensions=256).embed(["a"])
    default_call = FakeAzureClient.instances[0].calls[0]
    custom_call = FakeAzureClient.instances[1].calls[0]
    assert "dimensions" not in default_call
    assert custom_call["dimensions"] == 256


def test_req_004_azure_embedder_returns_vectors_in_input_order(
    azure_sdk: SimpleNamespace,
) -> None:
    embedder = AzureEmbedder("https://x.openai.azure.com", "dep")
    embedder.embed(["warm up"])
    FakeAzureClient.instances[0].reverse = True
    vectors = embedder.embed(["a", "b", "c"])
    assert vectors == [[0.0, 0.5], [1.0, 0.5], [2.0, 0.5]]


def test_req_004_azure_embedder_empty_list_skips_the_service(
    azure_sdk: SimpleNamespace,
) -> None:
    embedder = AzureEmbedder("https://x.openai.azure.com", "dep")
    assert embedder.embed([]) == []
    assert FakeAzureClient.instances == []


def test_req_004_azure_embedder_wraps_sdk_errors_without_input_text(
    azure_sdk: SimpleNamespace,
) -> None:
    embedder = AzureEmbedder("https://x.openai.azure.com", "dep")
    embedder.embed(["warm up"])
    # An SDK error that echoes the input must not leak it.
    FakeAzureClient.instances[0].error = RuntimeError(f"bad request for {SECRET_TEXT}")
    with pytest.raises(EmbeddingError) as info:
        embedder.embed([SECRET_TEXT])
    assert "secret-marker" not in str(info.value)
    assert "RuntimeError" in str(info.value)


def test_req_004_azure_embedder_wraps_auth_failure_when_building_client(
    azure_sdk: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom() -> object:
        raise RuntimeError("no az login")

    monkeypatch.setattr(azure.identity, "DefaultAzureCredential", boom)
    with pytest.raises(EmbeddingError):
        AzureEmbedder("https://x.openai.azure.com", "dep").embed(["x"])


def test_req_004_azure_embedder_wraps_malformed_response(azure_sdk: SimpleNamespace) -> None:
    embedder = AzureEmbedder("https://x.openai.azure.com", "dep")
    embedder.embed(["warm up"])
    FakeAzureClient.instances[0].embeddings = SimpleNamespace(
        create=lambda **_: SimpleNamespace(data=None)
    )
    with pytest.raises(EmbeddingError):
        embedder.embed([SECRET_TEXT])


# -------------------------------------------------------------- make_embedder


def test_req_010_make_embedder_fake_uses_settings_dimensions(settings: Settings) -> None:
    built = make_embedder(Settings(home=settings.home, embedder="fake", dimensions=48))
    assert isinstance(built, FakeEmbedder)
    assert built.dimensions == 48


def test_req_004_make_embedder_azure_builds_azure_embedder(settings: Settings) -> None:
    built = make_embedder(
        Settings(
            home=settings.home,
            embedder="azure",
            azure_endpoint="https://x.openai.azure.com",
            azure_deployment="dep",
        )
    )
    assert isinstance(built, AzureEmbedder)
    assert built.model == "text-embedding-3-small"


@pytest.mark.parametrize(
    ("endpoint", "deployment", "missing"),
    [
        (None, "dep", "DA_BRAIN_AZURE_ENDPOINT"),
        ("https://x.openai.azure.com", None, "DA_BRAIN_AZURE_DEPLOYMENT"),
        (None, None, "DA_BRAIN_AZURE_ENDPOINT"),
    ],
)
def test_req_004_make_embedder_azure_missing_setting_fails_on_embed(
    settings: Settings, endpoint: str | None, deployment: str | None, missing: str
) -> None:
    built = make_embedder(
        Settings(
            home=settings.home,
            embedder="azure",
            azure_endpoint=endpoint,
            azure_deployment=deployment,
        )
    )
    assert built.model == "text-embedding-3-small"
    with pytest.raises(EmbeddingError, match=missing):
        built.embed(["anything"])


def test_req_004_make_embedder_unknown_value_raises(settings: Settings) -> None:
    with pytest.raises(ValueError, match="nonsense"):
        make_embedder(Settings(home=settings.home, embedder="nonsense"))


# -------------------------------------------------------------- real service


@pytest.mark.azure
def test_req_010_azure_service_embeds_two_short_texts() -> None:
    embedder = AzureEmbedder(
        os.environ["DA_BRAIN_AZURE_ENDPOINT"],
        os.environ["DA_BRAIN_AZURE_DEPLOYMENT"],
    )
    vectors = embedder.embed(["a short note", "another short note"])
    assert len(vectors) == 2
    assert all(len(v) == embedder.dimensions for v in vectors)
