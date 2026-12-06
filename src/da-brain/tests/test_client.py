"""U8 tests: the core API client and on-demand core start (REQ-009 AC-3, REQ-002 to REQ-005).

Cores here start through ``ensure_core``, as the adapter starts them. Every test
stops what it started, and reads the pids from ``core.log``.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from da_brain.client import CoreClient, CoreUnavailable, CoreValidationError
from da_brain.config import Settings

PROJECT_DIR = Path(__file__).resolve().parent.parent
SENTINEL = "ZQXJ-CLIENT-SENTINEL-5518"


def _alive(pid: int) -> bool:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return False
    return stat.rsplit(")", 1)[1].split()[0] != "Z"


def _is_core(pid: int) -> bool:
    try:
        return b"da_brain.core" in Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return False


def core_pids(settings: Settings) -> list[int]:
    """Pids of the live cores that logged a start in this data folder."""
    try:
        text = settings.log_path.read_text()
    except OSError:
        return []
    pids = [int(p) for p in re.findall(r"event=core_start pid=(\d+)", text)]
    return [p for p in pids if _alive(p) and _is_core(p)]


def wait_until(check, timeout: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def started(settings: Settings):
    """A list for the Popen objects that ``ensure_core`` returns. Stops every core at teardown."""
    popens: list[subprocess.Popen] = []
    yield popens
    for pid in core_pids(settings):
        os.kill(pid, signal.SIGTERM)
    wait_until(lambda: not core_pids(settings))
    for pid in core_pids(settings):
        os.kill(pid, signal.SIGKILL)
    for popen in popens:
        if popen.poll() is None:
            popen.kill()
        popen.wait(timeout=10)


@pytest.fixture
def client(settings: Settings):
    with CoreClient(settings) as c:
        yield c


@pytest.fixture
def live(client: CoreClient, started: list):
    """A client whose core is running."""
    popen = client.ensure_core()
    if popen is not None:
        started.append(popen)
    return client


def drain(client: CoreClient, request_id: str, timeout: float = 30.0) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = client.queue_status(request_id)["status"]
        if status != "queued":
            return status
        time.sleep(0.05)
    raise AssertionError("the write stayed queued")


# --- REQ-009 AC-3 -----------------------------------------------------------------


def test_req_009_ensure_core_starts_a_core_when_none_runs(
    client: CoreClient, started: list, settings: Settings
) -> None:
    with pytest.raises(CoreUnavailable):
        client.health()

    popen = client.ensure_core()
    assert popen is not None
    started.append(popen)

    assert client.health()["status"] == "ok"
    assert popen.poll() is None
    assert len(core_pids(settings)) == 1


def test_req_009_ensure_core_leaves_a_running_core_alone(live: CoreClient, settings: Settings) -> None:
    pids = core_pids(settings)

    assert live.ensure_core() is None

    assert core_pids(settings) == pids


def test_req_009_core_started_by_hand_exits_3_while_adapter_core_runs(live: CoreClient, brain_home: Path) -> None:
    env = {**os.environ, "DA_BRAIN_HOME": str(brain_home), "DA_BRAIN_EMBEDDER": "fake"}

    result = subprocess.run([sys.executable, "-m", "da_brain.core"], cwd=PROJECT_DIR, env=env,
                            capture_output=True, timeout=30, check=False)

    assert result.returncode == 3
    assert live.health()["status"] == "ok"


def test_req_009_two_adapters_racing_end_with_one_core(settings: Settings, started: list) -> None:
    barrier = threading.Barrier(2)
    clients = [CoreClient(settings), CoreClient(settings)]
    results: dict[int, object] = {}

    def run(n: int) -> None:
        barrier.wait()
        try:
            results[n] = clients[n].ensure_core(timeout=20)
        except Exception as exc:  # noqa: BLE001 - the test reports it below
            results[n] = exc

    threads = [threading.Thread(target=run, args=(n,)) for n in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=40)
    started.extend(r for r in results.values() if isinstance(r, subprocess.Popen))
    try:
        assert set(results) == {0, 1}
        assert not any(isinstance(r, Exception) for r in results.values()), results
        assert all(c.health()["status"] == "ok" for c in clients)
        # A losing core exits with code 3, so one core remains.
        assert wait_until(lambda: len(core_pids(settings)) == 1)
        losers = [p for p in started if p.poll() is not None]
        assert all(p.returncode == 3 for p in losers)
    finally:
        for c in clients:
            c.close()


def test_req_009_ensure_core_raises_when_the_core_cannot_start(
    client: CoreClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DA_BRAIN_EMBEDDER", "bogus")

    with pytest.raises(CoreUnavailable):
        client.ensure_core(timeout=15)


# --- API round trip ---------------------------------------------------------------


def test_req_002_req_004_memory_round_trip_over_the_socket(live: CoreClient) -> None:
    accepted = live.create_memory("Use SQLite for da-brain", "decision", tags=["da-brain"])

    assert accepted["status"] == "queued"
    assert drain(live, accepted["request_id"]) == "stored"
    found = live.search("SQLite")
    assert any(r["type"] == "memory" for r in found["results"])
    assert live.recent_context()["recent"][0]["content"] == "Use SQLite for da-brain"


def test_req_003_interaction_round_trip_over_the_socket(live: CoreClient) -> None:
    accepted = live.create_interaction("What is quokka?", "A small marsupial.", "s-1", tags=["animals"])

    assert drain(live, accepted["request_id"]) == "stored"
    assert any(r["type"] == "interaction" for r in live.search("quokka", limit=5)["results"])


def test_req_002_importance_score_travels_with_the_memory(live: CoreClient, settings: Settings) -> None:
    import sqlite3

    accepted = live.create_memory("Pick a score", "fact", importance_score=0.9)

    assert drain(live, accepted["request_id"]) == "stored"
    conn = sqlite3.connect(settings.db_path)
    try:
        score = conn.execute("select importance_score from memories").fetchone()[0]
    finally:
        conn.close()
    assert score == pytest.approx(0.9)


def test_req_002_bad_category_raises_validation_error_naming_the_field(live: CoreClient) -> None:
    with pytest.raises(CoreValidationError) as caught:
        live.create_memory("x", "other")

    assert caught.value.field == "category"
    assert "category" in str(caught.value)


def test_req_003_empty_request_raises_validation_error_naming_the_field(live: CoreClient) -> None:
    with pytest.raises(CoreValidationError) as caught:
        live.create_interaction("", "answer", "s-1")

    assert caught.value.field == "request"


def test_req_004_empty_query_raises_validation_error_naming_the_field(live: CoreClient) -> None:
    with pytest.raises(CoreValidationError) as caught:
        live.search("")

    assert caught.value.field == "q"


def test_req_003_unknown_queue_id_raises_validation_error(live: CoreClient) -> None:
    with pytest.raises(CoreValidationError):
        live.queue_status("00000000-0000-4000-8000-000000000000")


# --- failures ---------------------------------------------------------------------


def test_req_009_missing_socket_raises_core_unavailable_without_request_text(client: CoreClient) -> None:
    with pytest.raises(CoreUnavailable) as caught:
        client.create_memory(f"secret {SENTINEL}", "fact")

    assert SENTINEL not in str(caught.value)


def test_req_009_stale_socket_file_raises_core_unavailable(client: CoreClient, settings: Settings) -> None:
    import socket

    settings.ensure_home()
    leftover = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    leftover.bind(str(settings.socket_path))
    leftover.close()

    with pytest.raises(CoreUnavailable):
        client.search("anything")


def test_req_009_server_error_raises_core_unavailable(settings: Settings, tmp_path: Path) -> None:
    import socketserver
    import threading

    reply = b"HTTP/1.1 500 Internal Server Error\r\ncontent-length: 0\r\nconnection: close\r\n\r\n"

    class Handler(socketserver.BaseRequestHandler):
        def handle(self) -> None:
            self.request.recv(65536)
            self.request.sendall(reply)

    settings.ensure_home()
    server = socketserver.UnixStreamServer(str(settings.socket_path), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with CoreClient(settings) as c, pytest.raises(CoreUnavailable):
            c.health()
    finally:
        server.shutdown()
        server.server_close()


def test_req_004_client_requests_never_log_the_query_text(live: CoreClient, caplog: pytest.LogCaptureFixture) -> None:
    """The MCP SDK logs at INFO to stderr, and Claude Desktop keeps that stderr in its logs."""
    import logging

    with caplog.at_level(logging.DEBUG):
        live.search("secret-query-text-41x", limit=1)
    assert "secret-query-text-41x" not in caplog.text


def test_req_009_core_starts_in_the_data_folder_not_the_callers_folder(
        client: CoreClient, settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    """Security finding S-009: a module in the caller's folder must not shadow da-brain imports."""
    import subprocess as sp

    seen: dict = {}

    class _Stop(Exception):
        pass

    def fake_popen(args, **kwargs):
        seen.update(kwargs)
        raise _Stop

    monkeypatch.setattr(sp, "Popen", fake_popen)
    with pytest.raises(_Stop):
        client.ensure_core(timeout=0.1)
    assert Path(seen["cwd"]) == settings.home
