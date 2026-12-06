"""U8 tests: the MCP adapter (REQ-002 to REQ-005, REQ-007).

Most tests connect to ``build_server(client)`` in process, against a real core
on a temporary data folder. One test starts ``python -m da_brain.mcp_server``
as a stdio subprocess, as Claude does.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp import Client, StdioServerParameters

from da_brain.client import CoreClient
from da_brain.config import Settings
from da_brain.mcp_server import build_server

PROJECT_DIR = Path(__file__).resolve().parent.parent
SENTINEL = "ZQXJ-MCP-SENTINEL-7731"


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
    try:
        text = settings.log_path.read_text()
    except OSError:
        return []
    pids = [int(p) for p in re.findall(r"event=core_start pid=(\d+)", text)]
    return [p for p in pids if _alive(p) and _is_core(p)]


def stop_cores(settings: Settings, popens: list[subprocess.Popen]) -> None:
    for pid in core_pids(settings):
        os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + 15
    while core_pids(settings) and time.monotonic() < deadline:
        time.sleep(0.05)
    for pid in core_pids(settings):
        os.kill(pid, signal.SIGKILL)
    for popen in popens:
        if popen.poll() is None:
            popen.kill()
        popen.wait(timeout=10)


@pytest.fixture
def live(settings: Settings):
    """A client whose core is running, and nothing else."""
    popens: list[subprocess.Popen] = []
    with CoreClient(settings) as client:
        popen = client.ensure_core()
        if popen is not None:
            popens.append(popen)
        yield client
    stop_cores(settings, popens)


def run_with_client(client: CoreClient, body: Callable[[Client], Awaitable[Any]]) -> Any:
    async def main() -> Any:
        async with Client(build_server(client)) as mcp_client:
            return await body(mcp_client)

    return anyio.run(main)


def text_of(result: Any) -> str:
    return result.content[0].text


def wait_stored(client: CoreClient, request_id: str, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if client.queue_status(request_id)["status"] == "stored":
            return
        time.sleep(0.05)
    raise AssertionError("the write was not stored")


# --- tool list --------------------------------------------------------------------


def test_req_007_server_lists_three_tools_with_guidance(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.list_tools()

    tools = {t.name: t for t in run_with_client(live, body).tools}

    assert set(tools) == {"save_memory", "log_interaction", "search_brain"}
    assert "before" in tools["search_brain"].description.lower()
    assert "after" in tools["log_interaction"].description.lower()
    assert "durable" in tools["save_memory"].description.lower()
    assert set(tools["save_memory"].input_schema["required"]) == {"content", "category"}
    assert set(tools["search_brain"].input_schema["properties"]) == {"query", "limit", "expand", "hops"}


# --- REQ-002 ----------------------------------------------------------------------


def test_req_002_ac1_saved_memory_is_found_by_search_brain(live: CoreClient) -> None:
    async def body(c: Client) -> tuple[Any, ...]:
        saved = await c.call_tool("save_memory", {"content": "Use SQLite", "category": "decision",
                                                  "tags": ["da-brain"]})
        request_id = json.loads(text_of(saved))["request_id"]
        await anyio.to_thread.run_sync(wait_stored, live, request_id)
        found = await c.call_tool("search_brain", {"query": "SQLite"})
        return saved, found

    saved, found = run_with_client(live, body)

    assert not saved.is_error
    assert json.loads(text_of(saved))["status"] == "queued"
    payload = json.loads(text_of(found))
    assert not found.is_error
    assert payload["results"][0]["type"] == "memory"
    assert "SQLite" in payload["results"][0]["snippet"]


def test_req_002_ac2_bad_category_returns_an_error_naming_the_field(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.call_tool("save_memory", {"content": f"x {SENTINEL}", "category": "other"})

    result = run_with_client(live, body)

    assert result.is_error
    assert "category" in text_of(result)
    assert live.recent_context()["recent"] == []


def test_req_002_ac2_empty_content_returns_an_error_naming_the_field(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.call_tool("save_memory", {"content": "", "category": "fact"})

    result = run_with_client(live, body)

    assert result.is_error
    assert "content" in text_of(result)


# --- REQ-003 ----------------------------------------------------------------------


def test_req_003_log_interaction_returns_a_request_id(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.call_tool("log_interaction", {"request": "What is a quokka?",
                                                     "output": "A small marsupial.",
                                                     "tags": ["animals"], "session_id": "chat-1"})

    result = run_with_client(live, body)

    payload = json.loads(text_of(result))
    assert not result.is_error
    assert payload["status"] == "queued"
    wait_stored(live, payload["request_id"])
    assert live.search("quokka")["results"][0]["type"] == "interaction"


def test_req_003_missing_session_id_gets_a_per_process_id(live: CoreClient, settings: Settings) -> None:
    async def body(c: Client) -> list[Any]:
        return [await c.call_tool("log_interaction", {"request": f"ask {n}", "output": "answer"})
                for n in range(2)]

    results = run_with_client(live, body)

    ids = [json.loads(text_of(r))["request_id"] for r in results]
    for request_id in ids:
        wait_stored(live, request_id)
    sessions = {_session_of(settings.home, request_id) for request_id in ids}
    assert len(sessions) == 1
    assert re.fullmatch(r"mcp-[0-9a-f]{12}", sessions.pop())


def _session_of(home: Path, request_id: str) -> str:
    import sqlite3

    conn = sqlite3.connect(home / "brain.db")
    try:
        return conn.execute("select session_id from interactions where request_id = ?",
                            (request_id,)).fetchone()[0]
    finally:
        conn.close()


def test_req_003_bad_session_id_returns_an_error_naming_the_field(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.call_tool("log_interaction", {"request": "a", "output": "b", "session_id": "bad id!"})

    result = run_with_client(live, body)

    assert result.is_error
    assert "session_id" in text_of(result)


# --- REQ-004 ----------------------------------------------------------------------


def test_req_004_search_brain_honours_the_limit(live: CoreClient) -> None:
    for n in range(3):
        wait_stored(live, live.create_memory(f"zebra number {n}", "fact")["request_id"])

    async def body(c: Client) -> Any:
        return await c.call_tool("search_brain", {"query": "zebra", "limit": 2})

    result = run_with_client(live, body)

    assert len(json.loads(text_of(result))["results"]) == 2


def test_req_004_bad_limit_returns_an_error_naming_the_field(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.call_tool("search_brain", {"query": "zebra", "limit": 500})

    result = run_with_client(live, body)

    assert result.is_error
    assert "limit" in text_of(result)


# --- REQ-005 ----------------------------------------------------------------------


def test_req_005_ac1_recent_context_resource_lists_the_memory(live: CoreClient) -> None:
    wait_stored(live, live.create_memory("Prefers tea over coffee", "preference")["request_id"])
    wait_stored(live, live.create_memory("Building da-brain", "project")["request_id"])

    async def body(c: Client) -> Any:
        return await c.read_resource("brain://recent-context")

    result = run_with_client(live, body)

    text = result.contents[0].text
    assert "Prefers tea over coffee" in text
    assert "Building da-brain" in text
    assert "Active projects" in text


def test_req_005_ac2_empty_brain_says_it_holds_no_memories_yet(live: CoreClient) -> None:
    async def body(c: Client) -> Any:
        return await c.read_resource("brain://recent-context")

    result = run_with_client(live, body)

    assert "no memories yet" in result.contents[0].text


# --- failures ---------------------------------------------------------------------


def test_req_009_tool_reports_an_unavailable_brain_without_request_text(settings: Settings) -> None:
    with CoreClient(settings) as dead:
        async def body(c: Client) -> Any:
            return await c.call_tool("save_memory", {"content": f"secret {SENTINEL}", "category": "fact"})

        result = run_with_client(dead, body)

    assert result.is_error
    assert "unavailable" in text_of(result).lower()
    assert SENTINEL not in text_of(result)


# --- REQ-007 AC-1 -----------------------------------------------------------------


def test_req_007_ac1_stdio_subprocess_logs_and_finds_an_interaction(brain_home: Path, settings: Settings) -> None:
    env = {**os.environ, "DA_BRAIN_HOME": str(brain_home), "DA_BRAIN_EMBEDDER": "fake"}
    params = StdioServerParameters(command=sys.executable, args=["-m", "da_brain.mcp_server"],
                                   env=env, cwd=str(PROJECT_DIR))

    async def body() -> tuple[Any, dict]:
        async with Client(params) as c:
            logged = await c.call_tool("log_interaction", {"request": "Tell me about the axolotl",
                                                           "output": "It is a salamander.",
                                                           "session_id": "smoke-1"})
            assert not logged.is_error
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                found = await c.call_tool("search_brain", {"query": "axolotl"})
                payload = json.loads(text_of(found))
                if payload["results"]:
                    return logged, payload
                await anyio.sleep(0.2)
            raise AssertionError("search_brain did not find the interaction within 30 s")

    try:
        logged, payload = anyio.run(body)
    finally:
        stop_cores(settings, [])

    assert json.loads(text_of(logged))["request_id"]
    assert payload["results"][0]["type"] == "interaction"
