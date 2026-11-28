"""Claude Code hook client (U9, REQ-008).

``da-brain-hook`` reads a hook payload on stdin. On ``UserPromptSubmit`` it
saves the prompt to ``pending/{session_id}.json``. On ``Stop`` it reads the last
assistant message from ``transcript_path`` and calls ``create_interaction``.
On any error it writes one line to stderr naming the error class, and exits 0.

The hook prints nothing to stdout. Claude Code would add stdout from a
``UserPromptSubmit`` hook to the model context. No prompt or answer text goes to
stderr or to any log.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from da_brain.client import CoreClient
from da_brain.config import Settings

MAX_STDIN_BYTES = 1_000_000
MAX_TRANSCRIPT_BYTES = 2_000_000
CORE_START_SECONDS = 3.0
REQUEST_SECONDS = 1.5
SESSION_ID_PATTERN = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
TAGS = ["claude-code"]


class InvalidPayload(Exception):
    """The payload broke a rule. The message never holds payload text."""


def main() -> None:
    try:
        _run()
    except Exception as exc:  # noqa: BLE001 - the hook must never block Claude Code.
        _skip(exc)
    sys.exit(0)


def _skip(exc: Exception) -> None:
    # Name the error class only. The message could echo the prompt.
    with contextlib.suppress(Exception):
        sys.stderr.write(f"da-brain-hook: skipped ({type(exc).__name__})\n")
        sys.stderr.flush()


def _run() -> None:
    payload = _read_payload()
    event = payload.get("hook_event_name")
    if event not in ("UserPromptSubmit", "Stop"):
        return
    session_id = payload.get("session_id")
    if not isinstance(session_id, str) or not SESSION_ID_PATTERN.fullmatch(session_id):
        raise InvalidPayload("session_id is not valid")
    settings = Settings.from_env()
    if event == "UserPromptSubmit":
        _save_prompt(settings, session_id, payload.get("prompt"))
    else:
        _log_turn(settings, session_id, payload)


def _read_payload() -> dict[str, Any]:
    raw = sys.stdin.buffer.read(MAX_STDIN_BYTES + 1)
    if len(raw) > MAX_STDIN_BYTES:
        raise InvalidPayload("payload is too large")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise InvalidPayload("payload is not an object")
    return payload


# --- UserPromptSubmit --------------------------------------------------------------


def _pending_path(settings: Settings, session_id: str) -> Path:
    return settings.pending_dir / f"{session_id}.json"


def _save_prompt(settings: Settings, session_id: str, prompt: Any) -> None:
    if not isinstance(prompt, str):
        raise InvalidPayload("prompt is not a string")
    settings.ensure_home()
    pending_dir = settings.pending_dir
    pending_dir.mkdir(mode=0o700, exist_ok=True)
    os.chmod(pending_dir, 0o700)
    record = {"prompt": prompt, "session_id": session_id,
              "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    # mkstemp creates the file at mode 0600. The replace is atomic.
    fd, temp_name = tempfile.mkstemp(dir=pending_dir, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(record, handle)
        os.replace(temp_name, _pending_path(settings, session_id))
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp_name)
        raise


# --- Stop --------------------------------------------------------------------------


def _log_turn(settings: Settings, session_id: str, payload: dict[str, Any]) -> None:
    if payload.get("stop_hook_active") is True:
        return
    pending = _pending_path(settings, session_id)
    prompt = _read_pending(pending)
    if prompt is None:
        return
    answer = _last_assistant_text(_transcript_path(payload.get("transcript_path")))
    if answer is None:
        pending.unlink(missing_ok=True)
        return
    with CoreClient(settings, timeout=REQUEST_SECONDS) as client:
        client.ensure_core(timeout=CORE_START_SECONDS)
        client.create_interaction(prompt, answer, session_id, tags=TAGS)
    pending.unlink(missing_ok=True)


def _read_pending(path: Path) -> str | None:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    prompt = record.get("prompt") if isinstance(record, dict) else None
    if not isinstance(prompt, str) or not prompt:
        raise InvalidPayload("the pending prompt is not valid")
    return prompt


def _transcript_path(value: Any) -> Path:
    if not isinstance(value, str) or not value:
        raise InvalidPayload("transcript_path is missing")
    path = Path(value)
    if not path.is_absolute():
        raise InvalidPayload("transcript_path is not absolute")
    if not path.is_file():
        raise InvalidPayload("transcript_path is not a regular file")
    return path


def _last_assistant_text(path: Path) -> str | None:
    """Return the text of the last assistant message that has text, or None."""
    for line in reversed(_tail_lines(path)):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        text = _assistant_text(entry)
        if text:
            return text
    return None


def _tail_lines(path: Path) -> list[bytes]:
    with path.open("rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        start = max(0, size - MAX_TRANSCRIPT_BYTES)
        handle.seek(start)
        data = handle.read(MAX_TRANSCRIPT_BYTES)
    lines = data.splitlines()
    if start > 0 and lines:
        lines = lines[1:]  # The first line is likely cut in the middle.
    return lines


def _assistant_text(entry: Any) -> str | None:
    if not isinstance(entry, dict) or entry.get("type") != "assistant":
        return None
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content.strip() or None
    if not isinstance(content, list):
        return None
    parts = [block["text"].strip() for block in content
             if isinstance(block, dict) and block.get("type") == "text"
             and isinstance(block.get("text"), str) and block["text"].strip()]
    return "\n\n".join(parts) or None


if __name__ == "__main__":
    main()
