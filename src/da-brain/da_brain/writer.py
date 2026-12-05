"""Single writer thread (U5, ADR-0003).

The writer takes journal entries in order, chunks and embeds the text, stores
the row in one transaction, writes the vault file for a memory, then removes
the journal entry. It is the only code that writes to the data folder.

Log lines hold event names, ids, and counts. They never hold request or
output text, and they never hold exception messages.
"""

from __future__ import annotations

import logging
import os
import queue
import threading
import time
import uuid

from da_brain.embedder import (
    AZ_LOGIN_HINT,
    Embedder,
    EmbeddingAuthError,
    EmbeddingError,
    chunk_text,
)
from da_brain.journal import Journal, JournalEntry
from da_brain.models import ChunkInput, ExtractedEntity, ExtractedMemory, ExtractedRelation
from da_brain.storage import Storage
from da_brain.vault import Vault

log = logging.getLogger("da_brain.writer")

REPAIR_BATCH = 100
REPAIR_INTERVAL_SECONDS = 600.0
_POLL_SECONDS = 0.1
_HOLD_POLL_SECONDS = 0.01

# Test-only. Sleeps this many milliseconds before the writer stores each entry,
# so a test can fill the journal faster than the writer drains it.
DELAY_ENV = "DA_BRAIN_WRITER_DELAY_MS"


def _delay_seconds() -> float:
    try:
        return max(0, int(os.environ.get(DELAY_ENV, "0") or 0)) / 1000.0
    except ValueError:
        return 0.0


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
      An unknown id raises ``KeyError``.
    - ``drain(timeout)`` blocks until the queue is empty. Returns True on success.
    - ``repair()`` fills missing embeddings and writes missing vault files.
      ``start()`` also runs it in a background thread, at once and then every
      ten minutes, so a slow embedder never delays the socket.
    - An embedding failure stores chunks with no vector and logs a warning.
    - A vault failure keeps the row and logs a warning.
    - An entry that fails with an unexpected error moves to ``journal/failed/``.
    - Logs never hold request or output text.
    """

    def __init__(self, storage: Storage, embedder: Embedder, journal: Journal, vault: Vault) -> None:
        self.storage = storage
        self.embedder = embedder
        self.journal = journal
        self.vault = vault
        self.hold = threading.Event()
        self._delay = _delay_seconds()
        self._queue: queue.Queue[JournalEntry] = queue.Queue()
        self._stop = threading.Event()
        self._cond = threading.Condition()
        self._known: set[str] = set()
        self._failed: set[str] = set()
        self._outstanding = 0
        self._thread: threading.Thread | None = None
        self._repair_thread: threading.Thread | None = None

    # --- lifecycle ----------------------------------------------------------

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        replayed = self.replay()
        log.info("event=writer_start replayed=%d", replayed)
        self._thread = threading.Thread(target=self._run, name="da-brain-writer", daemon=True)
        self._thread.start()
        self._repair_thread = threading.Thread(target=self._repair_loop, name="da-brain-repair", daemon=True)
        self._repair_thread.start()

    def stop(self) -> None:
        """Finish the current entry, then join. Entries still queued stay in the journal."""
        self._stop.set()
        for thread in (self._thread, self._repair_thread):
            if thread is not None and thread.is_alive():
                thread.join(timeout=30)
        self._thread = None
        self._repair_thread = None
        log.info("event=writer_stop")

    # --- queue --------------------------------------------------------------

    def submit(self, entry: JournalEntry) -> None:
        with self._cond:
            if entry.request_id in self._known:
                return
            self._known.add(entry.request_id)
            self._outstanding += 1
        self._queue.put(entry)

    def replay(self) -> int:
        count = 0
        for entry in self.journal.entries():
            self.submit(entry)
            count += 1
        return count

    def status(self, request_id: str) -> str:
        if self.storage.find_by_request(request_id) is not None:
            return "stored"
        if request_id in self._failed or self.journal.failed_contains(request_id):
            return "failed"
        if self.journal.contains(request_id):
            return "queued"
        # The writer may have committed and removed the file between the checks.
        if self.storage.find_by_request(request_id) is not None:
            return "stored"
        raise KeyError(request_id)

    def drain(self, timeout: float = 30.0) -> bool:
        with self._cond:
            return self._cond.wait_for(lambda: self._outstanding == 0, timeout)

    # --- thread -------------------------------------------------------------

    def _run(self) -> None:
        while not self._stop.is_set():
            if self.hold.is_set():
                self._stop.wait(_HOLD_POLL_SECONDS)
                continue
            try:
                entry = self._queue.get(timeout=_POLL_SECONDS)
            except queue.Empty:
                continue
            while self.hold.is_set() and not self._stop.is_set():
                self._stop.wait(_HOLD_POLL_SECONDS)
            self._process(entry)

    def _process(self, entry: JournalEntry) -> None:
        try:
            if self._delay:
                time.sleep(self._delay)
            self._store(entry)
        except Exception as exc:  # noqa: BLE001 - any failure must not stop the writer
            log.error("event=store_failed request_id=%s kind=%s error=%s",
                      entry.request_id, entry.kind, type(exc).__name__)
            self._fail(entry)
        finally:
            with self._cond:
                self._known.discard(entry.request_id)
                self._outstanding -= 1
                self._cond.notify_all()

    def _fail(self, entry: JournalEntry) -> None:
        with self._cond:
            self._failed.add(entry.request_id)
        try:
            self.journal.quarantine(entry)
        except OSError as exc:
            log.error("event=quarantine_failed request_id=%s error=%s",
                      entry.request_id, type(exc).__name__)
        if entry.kind == "extraction":
            # Without this the interaction stays pending and nothing ever retries it.
            try:
                self.storage.set_extraction_status(entry.payload["interaction_id"], "failed")
            except Exception as exc:  # noqa: BLE001 - a status failure must not stop the writer
                log.error("event=status_failed_update_failed request_id=%s error=%s",
                          entry.request_id, type(exc).__name__)

    # --- storing ------------------------------------------------------------

    def _store(self, entry: JournalEntry) -> None:
        if self.storage.find_by_request(entry.request_id) is not None:
            # A crash between commit and delete left this file. The row exists.
            self.journal.remove(entry)
            log.info("event=replay_skipped request_id=%s", entry.request_id)
            return
        payload = entry.payload
        if entry.kind == "memory":
            texts = chunk_text(payload["content"])
            chunks = self._chunks(entry, texts)
            row_id = self.storage.store_memory(
                entry.request_id, str(uuid.uuid4()), entry.received_at, payload["category"],
                payload["content"], list(payload.get("tags", [])),
                float(payload.get("importance_score", 0.5)), None, chunks)
            self._write_vault(entry, row_id)
        elif entry.kind == "interaction":
            request_texts = chunk_text(payload["request"])
            output_texts = chunk_text(payload["output"])
            chunks = self._chunks(entry, request_texts + output_texts)
            row_id = self.storage.store_interaction(
                entry.request_id, str(uuid.uuid4()), payload["session_id"], entry.received_at,
                payload["request"], payload["output"], list(payload.get("tags", [])), chunks)
        elif entry.kind == "extraction":
            if self.storage.extraction_status(payload["interaction_id"]) == "done":
                self.journal.remove(entry)
                log.info("event=replay_skipped request_id=%s", entry.request_id)
                return
            row_id, chunks = self._store_extraction(entry)
        else:
            raise ValueError("kind: unknown journal entry kind")
        self.journal.remove(entry)
        log.info("event=stored request_id=%s kind=%s row_id=%s chunks=%d",
                 entry.request_id, entry.kind, row_id, len(chunks))

    def _store_extraction(self, entry: JournalEntry) -> tuple[str, list[ChunkInput]]:
        """Store the memories of one extraction with the status ``done``, then write their vault files."""
        interaction_id = entry.payload["interaction_id"]
        memories = []
        for item in entry.payload["memories"]:
            chunks = self._chunks(entry, chunk_text(item["content"]))
            memories.append(ExtractedMemory(
                memory_id=item["memory_id"], request_id=item["request_id"], category=item["category"],
                content=item["content"], importance_score=float(item["importance_score"]), chunks=chunks,
                entities=[ExtractedEntity(**e) for e in item["entities"]],
                relations=[ExtractedRelation(**r) for r in item["relations"]]))
        stored = self.storage.store_extraction(interaction_id, entry.received_at, memories)
        for memory_id in stored:
            self._write_vault(entry, memory_id)
        return interaction_id, [chunk for memory in memories for chunk in memory.chunks]

    def _chunks(self, entry: JournalEntry, texts: list[str]) -> list[ChunkInput]:
        vectors: list[list[float]] | None = None
        if texts:
            try:
                vectors = self.embedder.embed(texts)
                if len(vectors) != len(texts):
                    raise EmbeddingError("The embedder returned the wrong number of vectors.")
            except EmbeddingError as exc:
                vectors = None
                log.warning("event=embedding_failed request_id=%s chunks=%d", entry.request_id, len(texts))
                if isinstance(exc, EmbeddingAuthError):
                    log.warning("event=azure_sign_in_failed hint=%r", AZ_LOGIN_HINT)
        if vectors is None:
            return [ChunkInput(seq=i, text=text) for i, text in enumerate(texts)]
        return [ChunkInput(seq=i, text=text, embedding=vector, model=self.embedder.model)
                for i, (text, vector) in enumerate(zip(texts, vectors, strict=True))]

    def _write_vault(self, entry: JournalEntry, memory_id: str) -> None:
        try:
            memory = self.storage.get_memory(memory_id)
            if memory is None:
                raise LookupError("memory row missing after commit")
            self.vault.write(memory)
        except Exception as exc:  # noqa: BLE001 - the row stays, repair writes the file later
            log.warning("event=vault_failed request_id=%s memory_id=%s error=%s",
                        entry.request_id, memory_id, type(exc).__name__)

    # --- repair -------------------------------------------------------------

    def repair(self) -> dict[str, int]:
        """Fill missing embeddings in batches, and write missing vault files.

        An embedder that is down stops the embedding part and is not an error.
        """
        embedded = 0
        while not self._stop.is_set():
            batch = self.storage.unembedded_chunks(REPAIR_BATCH)
            if not batch:
                break
            try:
                vectors = self.embedder.embed([text for _, text in batch])
                if len(vectors) != len(batch):
                    raise EmbeddingError("The embedder returned the wrong number of vectors.")
            except EmbeddingError as exc:
                log.warning("event=repair_embedding_failed chunks=%d", len(batch))
                if isinstance(exc, EmbeddingAuthError):
                    log.warning("event=azure_sign_in_failed hint=%r", AZ_LOGIN_HINT)
                break
            for (chunk_id, _), vector in zip(batch, vectors, strict=True):
                self.storage.set_chunk_embedding(chunk_id, vector, self.embedder.model)
                embedded += 1
        written = 0
        try:
            written = int(self.vault.repair(self.storage.all_memories()) or 0)
        except Exception as exc:  # noqa: BLE001 - repair never stops the core
            log.warning("event=repair_vault_failed error=%s", type(exc).__name__)
        log.info("event=repair embedded=%d vault_written=%d", embedded, written)
        return {"embedded": embedded, "vault": written}

    def _repair_loop(self) -> None:
        delay = 0.0
        while not self._stop.wait(delay):
            try:
                self.repair()
            except Exception as exc:  # noqa: BLE001 - repair errors are never fatal
                log.warning("event=repair_failed error=%s", type(exc).__name__)
            delay = REPAIR_INTERVAL_SECONDS
