"""Write journal (U5, ADR-0003).

Each accepted write is one JSON file in ``journal/``. The file name is
``{time_ns:020d}-{request_id}.json``, so file-name order is arrival order.
The core writes it through a temporary name, fsync, and rename before it
returns ``202``. The writer deletes it after its transaction commits.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

Kind = Literal["memory", "interaction"]


@dataclass(frozen=True)
class JournalEntry:
    request_id: str
    kind: Kind
    received_at: str
    payload: dict[str, Any]
    path: Path


class Journal:
    def __init__(self, directory: Path) -> None:
        raise NotImplementedError

    def append(self, request_id: str, kind: Kind, received_at: str, payload: dict[str, Any]) -> JournalEntry:
        raise NotImplementedError

    def entries(self) -> list[JournalEntry]:
        """All entries in file-name order. Skip and log a file that is not valid JSON."""
        raise NotImplementedError

    def remove(self, entry: JournalEntry) -> None:
        raise NotImplementedError

    def contains(self, request_id: str) -> bool:
        raise NotImplementedError

    def count(self) -> int:
        raise NotImplementedError
