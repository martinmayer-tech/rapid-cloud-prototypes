"""U9 tests: the Claude Code hook client (REQ-008).

Each test runs ``python -m da_brain.hook`` as a subprocess with a payload on
stdin, as Claude Code does. Tests that need a core start one and stop it.
"""

from __future__ import annotations

import json
import os
import re
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from da_brain.client import CoreClient
from da_brain.config import Settings

SENTINEL = "ZQXJ-HOOK-SENTINEL-4417"
SESSION = "sess-1"


# --- helpers ----------------------------------------------------------------------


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
    """A client whose core is running. Teardown stops every core it finds."""
    popens: list[subprocess.Popen] = []
    with CoreClient(settings) as client:
        popen = client.ensure_core()
        if popen is not None:
            popens.append(popen)
        yield client
    stop_cores(settings, popens)


@pytest.fixture
def cleanup(settings: Settings):
    """For tests where the hook itself may start a core."""
    yield
    stop_cores(settings, [])


def run_hook(payload: Any, *, env_extra: dict[str, str] | None = None,
             raw: str | None = None) -> tuple[subprocess.CompletedProcess[str], float]:
    stdin = raw if raw is not None else json.dumps(payload)
    env = {**os.environ, **(env_extra or {})}
    start = time.monotonic()
    result = subprocess.run([sys.executable, "-m", "da_brain.hook"], input=stdin, text=True,
                            capture_output=True, env=env, timeout=30, check=False)
    return result, time.monotonic() - start


def assert_quiet_skip(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0
    assert result.stdout == ""
    lines = result.stderr.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("da-brain-hook: skipped (")


def prompt_payload(prompt: str, session_id: str = SESSION) -> dict[str, Any]:
    return {"session_id": session_id, "transcript_path": "/x", "cwd": "/",
            "hook_event_name": "UserPromptSubmit", "prompt": prompt}


def stop_payload(transcript: Any, session_id: str = SESSION, **extra: Any) -> dict[str, Any]:
    return {"session_id": session_id, "transcript_path": str(transcript), "cwd": "/",
            "hook_event_name": "Stop", "stop_hook_active": False, **extra}


def write_transcript(path: Path, lines: list[Any]) -> Path:
    path.write_text("\n".join(x if isinstance(x, str) else json.dumps(x) for x in lines) + "\n")
    return path


def assistant(*blocks: dict[str, Any]) -> dict[str, Any]:
    return {"type": "assistant", "message": {"role": "assistant", "content": list(blocks)}}


def text(value: str) -> dict[str, Any]:
    return {"type": "text", "text": value}


TOOL_USE = {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}


def sample_transcript(path: Path, final: str = "The final answer.") -> Path:
    return write_transcript(path, [
        {"type": "user", "message": {"role": "user", "content": "What is a quokka?"}},
        assistant(text("Let me check."), TOOL_USE),
        {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}},
        "this line is not json",
        assistant(text(final)),
        {"type": "system", "note": "unknown shape"},
        assistant(TOOL_USE),
    ])


def interaction_rows(settings: Settings) -> list[tuple[str, str]]:
    if not settings.db_path.exists():
        return []
    conn = sqlite3.connect(f"file:{settings.db_path}?mode=ro", uri=True)
    try:
        return conn.execute("SELECT user_request, assistant_output FROM interactions").fetchall()
    finally:
        conn.close()


def wait_rows(settings: Settings, count: int, timeout: float = 30.0) -> list[tuple[str, str]]:
    deadline = time.monotonic() + timeout
    rows: list[tuple[str, str]] = []
    while time.monotonic() < deadline:
        rows = interaction_rows(settings)
        if len(rows) >= count:
            return rows
        time.sleep(0.05)
    return rows


def pending_file(settings: Settings, session_id: str = SESSION) -> Path:
    return settings.pending_dir / f"{session_id}.json"


# --- AC-1 -------------------------------------------------------------------------


def test_req_008_ac1_one_turn_is_logged(live: CoreClient, settings: Settings, tmp_path: Path) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl")

    first, _ = run_hook(prompt_payload("What is a quokka?"))
    assert first.returncode == 0
    assert first.stdout == ""
    assert first.stderr == ""
    second, _ = run_hook(stop_payload(transcript))
    assert second.returncode == 0
    assert second.stdout == ""
    assert second.stderr == ""

    wait_rows(settings, 1)
    time.sleep(0.3)  # Leave time for a second row, which must not appear.
    rows = interaction_rows(settings)
    assert rows == [("What is a quokka?", "The final answer.")]
    assert not pending_file(settings).exists()


def test_req_008_ac1_assistant_text_blocks_are_joined(live: CoreClient, settings: Settings,
                                                      tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", [
        assistant(text("Part one."), TOOL_USE, text("Part two.")),
    ])

    run_hook(prompt_payload("Q?"))
    result, _ = run_hook(stop_payload(transcript))

    assert result.returncode == 0
    assert wait_rows(settings, 1) == [("Q?", "Part one.\n\nPart two.")]


def test_req_008_ac1_prompt_is_saved_with_tight_modes(brain_home: Path, settings: Settings) -> None:
    result, _ = run_hook(prompt_payload("Remember this."))

    assert result.returncode == 0
    assert (settings.pending_dir.stat().st_mode & 0o777) == 0o700
    saved = pending_file(settings)
    assert (saved.stat().st_mode & 0o777) == 0o600
    data = json.loads(saved.read_text())
    assert data["prompt"] == "Remember this."
    assert data["session_id"] == SESSION
    assert data["saved_at"]
    assert not settings.socket_path.exists()  # the prompt step never starts a core


def test_req_008_ac1_stop_starts_the_core_when_none_runs(settings: Settings, tmp_path: Path,
                                                        cleanup: None) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl")

    run_hook(prompt_payload("What is a quokka?"))
    result, elapsed = run_hook(stop_payload(transcript))

    assert result.returncode == 0
    assert result.stderr == ""
    assert elapsed < 5
    assert wait_rows(settings, 1) == [("What is a quokka?", "The final answer.")]


# --- AC-2 -------------------------------------------------------------------------


def test_req_008_ac2_payload_not_json_exits_zero_with_one_stderr_line(brain_home: Path) -> None:
    result, elapsed = run_hook(None, raw=f"not json {SENTINEL}")

    assert_quiet_skip(result)
    assert elapsed < 5
    assert SENTINEL not in result.stderr


def test_req_008_ac2_empty_stdin_exits_zero(brain_home: Path) -> None:
    result, _ = run_hook(None, raw="")

    assert_quiet_skip(result)


def test_req_008_ac2_payload_not_an_object_exits_zero(brain_home: Path) -> None:
    result, _ = run_hook(["a list"])

    assert_quiet_skip(result)


def test_req_008_ac2_no_core_can_start_exits_zero_within_five_seconds(
        settings: Settings, tmp_path: Path, cleanup: None) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl")
    bad = {"DA_BRAIN_EMBEDDER": "no-such-embedder"}

    first, _ = run_hook(prompt_payload(f"Q {SENTINEL}"), env_extra=bad)
    result, elapsed = run_hook(stop_payload(transcript), env_extra=bad)

    assert first.returncode == 0
    assert_quiet_skip(result)
    assert "CoreUnavailable" in result.stderr
    assert elapsed < 5
    assert SENTINEL not in result.stderr
    assert interaction_rows(settings) == []


def test_req_008_ac2_unusable_home_exits_zero(tmp_path: Path, brain_home: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x")
    env = {"DA_BRAIN_HOME": str(blocker / "home")}

    result, elapsed = run_hook(prompt_payload(f"Q {SENTINEL}"), env_extra=env)

    assert_quiet_skip(result)
    assert elapsed < 5
    assert SENTINEL not in result.stderr


# --- input validation -------------------------------------------------------------


@pytest.mark.parametrize("session_id", ["../evil", "a/b", "", "x" * 129, "sp ace", 7])
def test_req_008_bad_session_id_is_skipped(brain_home: Path, settings: Settings,
                                           session_id: Any) -> None:
    result, _ = run_hook(prompt_payload(f"Q {SENTINEL}", session_id=session_id))

    assert_quiet_skip(result)
    assert not settings.pending_dir.exists() or list(settings.pending_dir.iterdir()) == []
    assert not (brain_home.parent / "evil.json").exists()


def test_req_008_bad_session_id_on_stop_is_skipped(brain_home: Path, settings: Settings,
                                                   tmp_path: Path) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl")

    result, _ = run_hook(stop_payload(transcript, session_id="../evil"))

    assert_quiet_skip(result)
    assert not settings.socket_path.exists()


def test_req_008_relative_transcript_path_is_skipped_without_a_core_call(
        brain_home: Path, settings: Settings, tmp_path: Path) -> None:
    sample_transcript(tmp_path / "t.jsonl")
    run_hook(prompt_payload("Q"))

    result, _ = run_hook(stop_payload("t.jsonl"))

    assert_quiet_skip(result)
    assert not settings.socket_path.exists()
    assert interaction_rows(settings) == []


def test_req_008_transcript_that_is_not_a_regular_file_is_skipped(
        brain_home: Path, settings: Settings, tmp_path: Path) -> None:
    run_hook(prompt_payload("Q"))

    missing, _ = run_hook(stop_payload(tmp_path / "missing.jsonl"))
    directory, _ = run_hook(stop_payload(tmp_path))

    assert_quiet_skip(missing)
    assert_quiet_skip(directory)
    assert not settings.socket_path.exists()


def test_req_008_stop_without_a_pending_prompt_does_nothing(
        brain_home: Path, settings: Settings, tmp_path: Path) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl")

    result, _ = run_hook(stop_payload(transcript))

    assert result.returncode == 0
    assert result.stdout == ""
    assert not settings.socket_path.exists()
    assert interaction_rows(settings) == []


def test_req_008_stop_hook_active_does_nothing(brain_home: Path, settings: Settings,
                                               tmp_path: Path) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl")
    run_hook(prompt_payload("Q"))

    result, _ = run_hook(stop_payload(transcript, stop_hook_active=True))

    assert result.returncode == 0
    assert result.stdout == ""
    assert not settings.socket_path.exists()
    assert interaction_rows(settings) == []
    assert pending_file(settings).exists()


def test_req_008_transcript_without_assistant_text_drops_the_pending_prompt(
        brain_home: Path, settings: Settings, tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", [
        {"type": "user", "message": {"role": "user", "content": "hi"}},
        assistant(TOOL_USE),
    ])
    run_hook(prompt_payload("Q"))

    result, _ = run_hook(stop_payload(transcript))

    assert result.returncode == 0
    assert result.stdout == ""
    assert not settings.socket_path.exists()
    assert not pending_file(settings).exists()


def test_req_008_other_events_do_nothing(brain_home: Path, settings: Settings) -> None:
    payload = {"session_id": SESSION, "hook_event_name": "PreToolUse", "prompt": "Q"}

    result, _ = run_hook(payload)

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    assert not settings.pending_dir.exists() or list(settings.pending_dir.iterdir()) == []


def test_req_008_only_the_last_two_megabytes_of_the_transcript_are_read(
        live: CoreClient, settings: Settings, tmp_path: Path) -> None:
    big = "x" * 3_000_000
    transcript = write_transcript(tmp_path / "t.jsonl", [
        assistant(text(big)),  # lies before the 2 MB tail
        assistant(text("Tail answer.")),
    ])
    run_hook(prompt_payload("Q"))

    result, _ = run_hook(stop_payload(transcript))

    assert result.returncode == 0
    assert wait_rows(settings, 1) == [("Q", "Tail answer.")]


def test_req_008_stderr_never_holds_the_prompt(brain_home: Path, settings: Settings,
                                               tmp_path: Path, cleanup: None) -> None:
    transcript = sample_transcript(tmp_path / "t.jsonl", final=f"answer {SENTINEL}")
    bad = {"DA_BRAIN_EMBEDDER": "no-such-embedder"}

    run_hook(prompt_payload(f"prompt {SENTINEL}"), env_extra=bad)
    result, _ = run_hook(stop_payload(transcript), env_extra=bad)

    assert SENTINEL not in result.stderr
    assert SENTINEL not in result.stdout
    log = settings.log_path
    assert not log.exists() or SENTINEL not in log.read_text()


def test_req_008_hooks_snippet_registers_both_events() -> None:
    path = Path(__file__).resolve().parents[3] / "docs" / "da-brain" / "claude-code-hooks.json"

    snippet = json.loads(path.read_text())

    for event in ("UserPromptSubmit", "Stop"):
        entry = snippet["hooks"][event][0]["hooks"][0]
        assert entry["type"] == "command"
        assert "da-brain-hook" in entry["command"]
