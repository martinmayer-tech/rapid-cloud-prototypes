"""Single writer thread (U5, ADR-0003).

The writer takes journal entries in order, chunks and embeds the text, stores
the row in one transaction, writes the vault file for a memory, then removes
the journal entry. It is the only code that writes to the data folder.
"""

from __future__ import annotations

import threading

from da_brain.embedder import Embedder
from da_brain.journal import Journal, JournalEntry
from da_brain.storage import Storage
from da_brain.vault import Vault


class Writer:
    """Contract for U5:

    - ``start()`` runs ``replay()`` then starts the thread. ``stop()`` finishes
      the current entry and joins.
    - ``submit(entry)`` enqueues an entry the API has journaled already.
    - ``replay()`` enqueues every journal entry in file-name order.
    - ``hold`` is a ``threading.Event``. While a test sets it, the thread takes
      no new entry. Clearing it lets the thread continue.
    - ``status(request_id)`` returns ``stored``, ``queued``, or ``failed``.
      A row in storage means ``stored``. A journal file means ``queued``.
    - ``drain(timeout)`` blocks until the queue is empty. Returns True on success.
    - ``repair()`` fills missing embeddings and writes missing vault files.
    - An embedding failure stores chunks with no vector and logs a warning.
    - A vault failure keeps the row and logs a warning.
    - Logs never hold request or output text.
    """

    def __init__(self, storage: Storage, embedder: Embedder, journal: Journal, vault: Vault) -> None:
        self.hold = threading.Event()
        raise NotImplementedError

    def start(self) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def submit(self, entry: JournalEntry) -> None:
        raise NotImplementedError

    def replay(self) -> int:
        raise NotImplementedError

    def status(self, request_id: str) -> str:
        raise NotImplementedError

    def drain(self, timeout: float = 30.0) -> bool:
        raise NotImplementedError

    def repair(self) -> dict[str, int]:
        raise NotImplementedError
