"""Write journal (U5, ADR-0003).

Each accepted write is one JSON file in ``journal/``. The file name is
``{time_ns:020d}-{request_id}.json``, so file-name order is arrival order.
The core writes it through a temporary name, fsync, and rename before it
returns ``202``. The writer deletes it after its transaction commits.

The journal never logs the payload. Log lines carry file names and counts.
"""

from __future__ import annotations

import glob
import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

log = logging.getLogger("da_brain.journal")

Kind = Literal["memory", "interaction", "extraction"]

FAILED_DIR_NAME = "failed"
_SUFFIX = ".json"
_TEMP_SUFFIX = ".tmp"


@dataclass(frozen=True)
class JournalEntry:
    request_id: str
    kind: Kind
    received_at: str
    payload: dict[str, Any]
    path: Path


class Journal:
    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self.failed_dir = self.directory / FAILED_DIR_NAME
        self.directory.mkdir(parents=True, exist_ok=True)
        self._clear_temp_files()

    def append(self, request_id: str, kind: Kind, received_at: str, payload: dict[str, Any]) -> JournalEntry:
        """Write one entry durably. The file exists under its final name only
        after the data is on disk."""
        final = self.directory / f"{time.time_ns():020d}-{request_id}{_SUFFIX}"
        temp = final.with_name(final.name + _TEMP_SUFFIX)
        body = json.dumps(
            {"request_id": request_id, "kind": kind, "received_at": received_at, "payload": payload},
            ensure_ascii=False,
        )
        with open(temp, "w", encoding="utf-8") as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, final)
        self._sync_directory()
        return JournalEntry(request_id, kind, received_at, payload, final)

    def entries(self) -> list[JournalEntry]:
        """All entries in file-name order. Skip and log a file that is not valid JSON."""
        found: list[JournalEntry] = []
        for path in sorted(self.directory.glob(f"*{_SUFFIX}")):
            entry = self._read(path)
            if entry is not None:
                found.append(entry)
        return found

    def remove(self, entry: JournalEntry) -> None:
        entry.path.unlink(missing_ok=True)

    def quarantine(self, entry: JournalEntry) -> None:
        """Move an entry the writer could not store into ``journal/failed/``."""
        self.failed_dir.mkdir(parents=True, exist_ok=True)
        os.replace(entry.path, self.failed_dir / entry.path.name)

    def contains(self, request_id: str) -> bool:
        return self._has(self.directory, request_id)

    def failed_contains(self, request_id: str) -> bool:
        return self._has(self.failed_dir, request_id)

    def count(self) -> int:
        return sum(1 for _ in self.directory.glob(f"*{_SUFFIX}"))

    # --- internals ----------------------------------------------------------

    @staticmethod
    def _has(directory: Path, request_id: str) -> bool:
        if not directory.is_dir():
            return False
        pattern = f"*-{glob.escape(request_id)}{_SUFFIX}"
        return any(True for _ in directory.glob(pattern))

    def _read(self, path: Path) -> JournalEntry | None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return JournalEntry(
                request_id=str(data["request_id"]),
                kind=data["kind"],
                received_at=str(data["received_at"]),
                payload=dict(data["payload"]),
                path=path,
            )
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError) as exc:
            log.warning("event=journal_unreadable file=%s error=%s", path.name, type(exc).__name__)
            return None

    def _clear_temp_files(self) -> None:
        for path in self.directory.glob(f"*{_TEMP_SUFFIX}"):
            path.unlink(missing_ok=True)

    def _sync_directory(self) -> None:
        """Flush the directory entry, so the rename survives a power loss."""
        try:
            fd = os.open(self.directory, os.O_RDONLY)
        except OSError:
            return
        try:
            os.fsync(fd)
        except OSError:
            pass
        finally:
            os.close(fd)
