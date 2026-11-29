"""U5 subprocess tests: core lifecycle, durability, and privacy (REQ-009, NFR-001, NFR-003, NFR-004).

Each test starts ``python -m da_brain.core`` as a real process, with the fake
embedder and a short data folder, and talks to it over the Unix socket.
"""

from __future__ import annotations

import os
import signal
import socket
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path

import httpx2
import pytest

from da_brain.config import Settings

PROJECT_DIR = Path(__file__).resolve().parent.parent
SENTINEL = "ZQXJ-SENTINEL-9042"
TOTAL_WRITES = 1000


class CoreProcess:
    def __init__(self, home: Path, extra_env: dict[str, str] | None = None) -> None:
        self.home = home
        self.settings = Settings.from_env()
        env = {**os.environ, "DA_BRAIN_HOME": str(home), "DA_BRAIN_EMBEDDER": "fake"}
        env.pop("DA_BRAIN_WRITER_DELAY_MS", None)
        env.update(extra_env or {})
        self.stderr_path = home.parent / f"{home.name}-stderr.txt"
        self._stderr = open(self.stderr_path, "wb")  # noqa: SIM115 - closed in close()
        self.process = subprocess.Popen(
            [sys.executable, "-m", "da_brain.core"],
            cwd=PROJECT_DIR,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=self._stderr,
        )

    def client(self) -> httpx2.Client:
        transport = httpx2.HTTPTransport(uds=str(self.settings.socket_path))
        return httpx2.Client(transport=transport, base_url="http://localhost", timeout=15)

    def wait_ready(self, timeout: float = 20.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise AssertionError(f"core exited early with code {self.process.returncode}: {self.stderr()}")
            if self.settings.socket_path.exists():
                try:
                    with self.client() as client:
                        if client.get("/v1/health").status_code == 200:
                            return
                except httpx2.TransportError:
                    pass
            time.sleep(0.05)
        raise AssertionError("core did not become ready")

    def wait_drained(self, timeout: float = 60.0) -> None:
        deadline = time.monotonic() + timeout
        with self.client() as client:
            while time.monotonic() < deadline:
                if client.get("/v1/health").json()["pending_writes"] == 0:
                    return
                time.sleep(0.1)
        raise AssertionError("the journal did not drain")

    def stderr(self) -> str:
        return self.stderr_path.read_text(errors="replace")

    def stop(self, sig: int = signal.SIGTERM, timeout: float = 20.0) -> int:
        if self.process.poll() is None:
            self.process.send_signal(sig)
        return self.process.wait(timeout=timeout)

    def close(self) -> None:
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=10)
        self._stderr.close()


@pytest.fixture
def start_core(brain_home: Path):
    """Return a factory that starts a core. Kill every core at teardown."""
    started: list[CoreProcess] = []

    def factory(extra_env: dict[str, str] | None = None, ready: bool = True) -> CoreProcess:
        core = CoreProcess(brain_home, extra_env)
        started.append(core)
        if ready:
            core.wait_ready()
        return core

    yield factory
    for core in started:
        core.close()


def schema_version(db_path: Path) -> int:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("select max(version) from schema_version").fetchone()[0]
    finally:
        conn.close()


def file_list(home: Path) -> list[str]:
    ignore = {"core.sock", "brain.db-wal", "brain.db-shm"}
    return sorted(
        str(p.relative_to(home)) for p in home.rglob("*") if p.name not in ignore
    )


def interaction_body(n: int) -> dict:
    return {"request": f"request number {n}", "output": f"output number {n}", "session_id": "durable-1"}


# --- REQ-009 AC-1 -----------------------------------------------------------------


def test_req_009_first_start_creates_folder_database_and_private_socket(start_core, brain_home: Path) -> None:
    core = start_core()

    assert stat.S_IMODE(brain_home.stat().st_mode) == 0o700
    assert stat.S_ISSOCK(core.settings.socket_path.stat().st_mode)
    assert stat.S_IMODE(core.settings.socket_path.stat().st_mode) == 0o600
    assert core.settings.db_path.is_file()
    assert core.settings.vault_dir.is_dir()
    assert core.settings.journal_dir.is_dir()
    assert schema_version(core.settings.db_path) >= 1
    with core.client() as client:
        health = client.get("/v1/health").json()
    assert health["status"] == "ok"
    assert health["pending_writes"] == 0
    assert core.stop() == 0


def test_req_009_second_start_leaves_schema_and_files_unchanged(start_core, brain_home: Path) -> None:
    first = start_core()
    version = schema_version(first.settings.db_path)
    assert first.stop() == 0
    files = file_list(brain_home)

    second = start_core()
    assert stat.S_IMODE(second.settings.socket_path.stat().st_mode) == 0o600
    assert second.stop() == 0

    assert schema_version(second.settings.db_path) == version
    assert file_list(brain_home) == files
    assert stat.S_IMODE(brain_home.stat().st_mode) == 0o700


def test_req_009_start_removes_a_stale_socket_file(start_core, brain_home: Path) -> None:
    brain_home.chmod(0o700)
    stale = brain_home / "core.sock"
    leftover = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    leftover.bind(str(stale))
    leftover.close()
    assert stale.exists()

    core = start_core()

    with core.client() as client:
        assert client.get("/v1/health").status_code == 200


# --- REQ-009 AC-3 -----------------------------------------------------------------


def test_req_009_second_core_exits_with_code_3_while_first_runs(start_core) -> None:
    first = start_core()

    second = start_core(ready=False)
    code = second.process.wait(timeout=20)

    assert code == 3
    message = second.stderr().strip()
    assert message and "\n" not in message
    assert SENTINEL not in message
    with first.client() as client:
        assert client.get("/v1/health").status_code == 200
    assert first.process.poll() is None


# --- REQ-009 AC-2, NFR-001 ----------------------------------------------------------


@pytest.mark.slow
def test_req_009_every_queued_write_survives_sigkill_once(start_core, brain_home: Path) -> None:
    core = start_core({"DA_BRAIN_WRITER_DELAY_MS": "25"})
    request_ids: list[str] = []
    with core.client() as client:
        for n in range(TOTAL_WRITES):
            response = client.post("/v1/interactions", json=interaction_body(n))
            assert response.status_code == 202
            request_ids.append(response.json()["request_id"])
    assert len(set(request_ids)) == TOTAL_WRITES

    # The slowed writer has stored only a part of them.
    core.stop(signal.SIGKILL)
    assert core.process.returncode == -signal.SIGKILL
    leftover = len(list(core.settings.journal_dir.glob("*.json")))
    assert 0 < leftover <= TOTAL_WRITES

    restarted = start_core()
    restarted.wait_drained()

    conn = sqlite3.connect(core.settings.db_path)
    try:
        rows = conn.execute("select count(*), count(distinct request_id) from interactions").fetchone()
        stored_ids = {r[0] for r in conn.execute("select request_id from interactions")}
    finally:
        conn.close()
    assert rows == (TOTAL_WRITES, TOTAL_WRITES)
    assert stored_ids == set(request_ids)
    assert list(core.settings.journal_dir.glob("*.json")) == []
    with restarted.client() as client:
        assert client.get(f"/v1/queue/{request_ids[0]}").json()["status"] == "stored"
    assert restarted.stop() == 0


# --- NFR-003 ------------------------------------------------------------------------


def tcp_listen_inodes() -> set[str]:
    """Socket inodes in the LISTEN state, from /proc/net/tcp and tcp6."""
    inodes: set[str] = set()
    for name in ("tcp", "tcp6"):
        path = Path("/proc/net") / name
        if not path.exists():
            continue
        for line in path.read_text().splitlines()[1:]:
            fields = line.split()
            if len(fields) > 9 and fields[3] == "0A":
                inodes.add(fields[9])
    return inodes


def socket_inodes(pid: int) -> set[str]:
    inodes: set[str] = set()
    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:
            target = os.readlink(fd)
        except OSError:
            continue
        if target.startswith("socket:["):
            inodes.add(target[len("socket:["):-1])
    return inodes


needs_proc = pytest.mark.skipif(not Path("/proc/net/tcp").exists(), reason="needs Linux /proc")


@needs_proc
def test_nfr_003_listener_check_sees_a_tcp_listener() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)

        assert socket_inodes(os.getpid()) & tcp_listen_inodes()


@needs_proc
def test_nfr_003_core_holds_no_tcp_listening_socket(start_core) -> None:
    core = start_core()
    with core.client() as client:
        client.get("/v1/health")

    owned = socket_inodes(core.process.pid)

    assert owned, "the core should hold at least its Unix socket"
    assert not owned & tcp_listen_inodes()


# --- NFR-004 ------------------------------------------------------------------------


def test_nfr_004_sentinel_text_never_reaches_core_log(start_core) -> None:
    core = start_core()
    with core.client() as client:
        assert client.post("/v1/memories", json={
            "content": f"memory text {SENTINEL}", "category": "fact", "tags": []}).status_code == 202
        assert client.post("/v1/interactions", json={
            "request": f"request {SENTINEL}", "output": f"output {SENTINEL}",
            "session_id": "log-check"}).status_code == 202
        assert client.post("/v1/memories", json={
            "content": "x", "category": f"bad-{SENTINEL}"}).status_code == 422
        assert client.post("/v1/memories", json={f"key{SENTINEL}": 1}).status_code == 422
        client.get("/v1/search", params={"q": SENTINEL})
        client.get(f"/v1/queue/{SENTINEL}")
    core.wait_drained()
    assert core.stop() == 0

    log_text = core.settings.log_path.read_text(errors="replace")
    assert log_text.strip(), "the core should log its events"
    assert SENTINEL not in log_text
    assert SENTINEL not in core.stderr()
