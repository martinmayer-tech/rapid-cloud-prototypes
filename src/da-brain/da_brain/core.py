"""The core service (U5, REQ-009, ADR-0002, ADR-0003).

Serves the API in ``plan/current/openapi-spec.yaml`` over HTTP on the Unix
socket ``core.sock``, with Starlette and uvicorn. Opens no TCP port.

Contract for U5:

- ``create_app(settings, storage, embedder, journal, writer)`` returns a
  Starlette app with the six ``/v1/`` routes. Write routes validate with the
  models in ``da_brain.models``, journal, submit to the writer, and return
  ``202 {"request_id", "status": "queued"}``. Invalid input returns ``422
  {"error", "field"}`` and journals nothing.
- ``main()``: read Settings from the environment, create the data folder at
  0700, take ``core.lock`` with ``fcntl.flock`` (exit code 3 with a message on
  stderr if another core holds it), migrate, start the writer (which replays
  and repairs), start the extractor unless ``DA_BRAIN_EXTRACTOR`` is ``off``, then serve on the socket and
  set it to mode 0600. Stop cleanly on SIGTERM. Log to ``core.log`` (5 MB, 3 files), never request or
  output text.

Run it with ``python -m da_brain.core``.
"""

from __future__ import annotations

import contextlib
import fcntl
import logging
import logging.handlers
import os
import signal
import sys
import threading
import time
import uuid
from datetime import UTC, datetime
from typing import Any

import uvicorn
from pydantic import BaseModel, ValidationError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from da_brain import search
from da_brain.config import Settings
from da_brain.embedder import make_embedder
from da_brain.extractor import Extractor
from da_brain.journal import Journal
from da_brain.models import InteractionCreate, MemoryCreate
from da_brain.storage import Storage
from da_brain.vault import Vault
from da_brain.writer import Writer

EXIT_ALREADY_RUNNING = 3
EXIT_BAD_CONFIG = 2

LOG_BYTES = 5 * 1024 * 1024
LOG_BACKUPS = 3
MAX_QUERY_CHARS = 2000
DEFAULT_LIMIT = 10
MAX_LIMIT = 50
DEFAULT_HOPS = 2
MAX_HOPS = 3

log = logging.getLogger("da_brain.core")


# --- helpers ---------------------------------------------------------------------


def _now() -> str:
    """The current time in UTC, ISO-8601, with a trailing Z."""
    return datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _invalid(message: str, field: str | None) -> JSONResponse:
    return JSONResponse({"error": message, "field": field}, status_code=422)


def _int_param(raw: str | None, field: str, default: int, maximum: int) -> int | JSONResponse:
    """Parse a whole-number query parameter between 1 and ``maximum``, or return the 422 response."""
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return _invalid(f"{field} must be a whole number.", field)
    if not 1 <= value <= maximum:
        return _invalid(f"{field} must be between 1 and {maximum}.", field)
    return value


def _bool_param(raw: str | None, field: str) -> bool | JSONResponse:
    """Parse ``true`` or ``false`` in any letter case, or return the 422 response."""
    if raw is None:
        return False
    if raw.lower() not in ("true", "false"):
        return _invalid(f"{field} must be true or false.", field)
    return raw.lower() == "true"


def _first_error(model: type[BaseModel], exc: ValidationError) -> tuple[str, str | None]:
    """Return ``(message, field)`` for the first error. Never echo the submitted values.

    The field is a known model field. An unknown key in the body gives a null
    field, so submitted text never returns in the response.
    """
    error = exc.errors()[0]
    location = error["loc"][0] if error["loc"] else None
    field = str(location) if location is not None and str(location) in model.model_fields else None
    if field is None:
        return "The body holds a field the API does not accept.", None
    if error["type"] == "missing":
        return f"{field} is required.", field
    return f"{field} is not valid.", field


# --- app ---------------------------------------------------------------------------


def create_app(settings, storage, embedder, journal, writer):
    """Build the Starlette app. The caller owns the writer and its lifecycle."""

    async def accept(request: Request, model: type[BaseModel], kind: str, size_field: str) -> JSONResponse:
        try:
            data = await request.json()
        except (ValueError, UnicodeDecodeError):
            return _invalid("The body is not valid JSON.", None)
        if not isinstance(data, dict):
            return _invalid("The body must be a JSON object.", None)
        try:
            parsed = model.model_validate(data)
        except ValidationError as exc:
            message, field = _first_error(model, exc)
            log.info("event=rejected kind=%s field=%s", kind, field)
            return _invalid(message, field)
        request_id = str(uuid.uuid4())
        payload = parsed.model_dump()
        try:
            entry = await run_in_threadpool(journal.append, request_id, kind, _now(), payload)
        except OSError as exc:
            log.error("event=journal_failed kind=%s error=%s", kind, type(exc).__name__)
            return JSONResponse({"error": "The write could not be journaled.", "field": None}, status_code=500)
        writer.submit(entry)
        log.info("event=accepted request_id=%s kind=%s chars=%d", request_id, kind, len(payload[size_field]))
        return JSONResponse({"request_id": request_id, "status": "queued"}, status_code=202)

    async def create_memory(request: Request) -> JSONResponse:
        return await accept(request, MemoryCreate, "memory", "content")

    async def create_interaction(request: Request) -> JSONResponse:
        return await accept(request, InteractionCreate, "interaction", "request")

    def health(request: Request) -> JSONResponse:
        return JSONResponse({
            "status": "ok",
            "schema_version": storage.schema_version(),
            "pending_writes": journal.count(),
            "extraction": storage.extraction_counts(),
        })

    def queue_status(request: Request) -> JSONResponse:
        raw = request.path_params["request_id"]
        try:
            request_id = str(uuid.UUID(raw))
            status = writer.status(request_id)
        except (ValueError, KeyError):
            return JSONResponse({"error": "No write has this id.", "field": None}, status_code=404)
        body: dict[str, Any] = {"request_id": request_id, "status": status}
        if status == "stored":
            found = storage.find_by_request(request_id)
            body["row_id"] = found[1] if found else None
        return JSONResponse(body)

    def run_search(request: Request) -> JSONResponse:
        params = request.query_params
        query = params.get("q", "")
        if not query or len(query) > MAX_QUERY_CHARS:
            return _invalid("q must hold 1 to 2000 characters.", "q")
        limit = _int_param(params.get("limit"), "limit", DEFAULT_LIMIT, MAX_LIMIT)
        hops = _int_param(params.get("hops"), "hops", DEFAULT_HOPS, MAX_HOPS)
        expand = _bool_param(params.get("expand"), "expand")
        for value in (limit, hops, expand):
            if isinstance(value, JSONResponse):
                return value
        # hops only matters when expanding, so a plain search keeps the two-argument call.
        options = {"expand": True, "hops": hops} if expand else {}
        return JSONResponse(search.hybrid_search(storage, embedder, query, limit, **options))

    def recent_context(request: Request) -> JSONResponse:
        return JSONResponse(search.recent_context(storage))

    app = Starlette(routes=[
        Route("/v1/health", health, methods=["GET"]),
        Route("/v1/memories", create_memory, methods=["POST"]),
        Route("/v1/interactions", create_interaction, methods=["POST"]),
        Route("/v1/queue/{request_id}", queue_status, methods=["GET"]),
        Route("/v1/search", run_search, methods=["GET"]),
        Route("/v1/recent-context", recent_context, methods=["GET"]),
    ])
    app.state.settings = settings
    return app


# --- process -----------------------------------------------------------------------


class _SafeFormatter(logging.Formatter):
    """Log the type of an exception, never its message or traceback text."""

    converter = time.gmtime

    def formatException(self, ei) -> str:
        return f"exception={ei[0].__name__}" if ei and ei[0] else ""


def configure_logging(settings: Settings) -> None:
    handler = logging.handlers.RotatingFileHandler(
        settings.log_path, maxBytes=LOG_BYTES, backupCount=LOG_BACKUPS, encoding="utf-8")
    handler.setFormatter(_SafeFormatter(
        "%(asctime)sZ %(levelname)s %(name)s %(message)s", "%Y-%m-%dT%H:%M:%S"))
    for name in ("da_brain", "uvicorn"):
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        logger.propagate = False


def _take_lock(settings: Settings):
    """Hold ``core.lock`` for the life of the process. Exit 3 if another core holds it."""
    handle = open(settings.lock_path, "a+")  # noqa: SIM115 - kept open for the process lifetime
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print(f"The da-brain core is already running for {settings.home}.", file=sys.stderr)
        sys.exit(EXIT_ALREADY_RUNNING)
    return handle


class _Server(uvicorn.Server):
    """A uvicorn server that sets the socket to 0600 and stops cleanly on SIGTERM."""

    def __init__(self, config: uvicorn.Config, socket_path: os.PathLike[str]) -> None:
        super().__init__(config)
        self._socket_path = socket_path

    async def startup(self, sockets=None) -> None:
        await super().startup(sockets)
        # uvicorn sets a new Unix socket to 0666. The data folder is 0700, and
        # this closes the socket to everyone but the owner as well.
        with contextlib.suppress(FileNotFoundError):
            os.chmod(self._socket_path, 0o600)

    @contextlib.contextmanager
    def capture_signals(self):
        """Stop on SIGTERM or SIGINT, then return. uvicorn would raise the signal again."""
        if threading.current_thread() is not threading.main_thread():
            yield
            return
        previous = {sig: signal.signal(sig, self.handle_exit) for sig in (signal.SIGINT, signal.SIGTERM)}
        try:
            yield
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)


def start_extractor(settings: Settings, storage, embedder, journal, writer) -> Extractor | None:
    """Start the background extractor, unless ``DA_BRAIN_EXTRACTOR`` is ``off``."""
    if settings.extractor == "off":
        log.info("event=extractor_off")
        return None
    extractor = Extractor(storage, embedder, journal, writer)
    extractor.start()  # logs event=extractor_start
    return extractor


def main() -> None:
    try:
        settings = Settings.from_env()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(EXIT_BAD_CONFIG)
    os.umask(0o077)
    settings.ensure_home()
    for directory in (settings.journal_dir, settings.vault_dir, settings.pending_dir):
        directory.mkdir(mode=0o700, exist_ok=True)
    lock = _take_lock(settings)
    configure_logging(settings)
    try:
        embedder = make_embedder(settings)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(EXIT_BAD_CONFIG)

    settings.socket_path.unlink(missing_ok=True)
    storage = Storage(settings.db_path, settings.dimensions)
    schema_version = storage.migrate()
    journal = Journal(settings.journal_dir)
    writer = Writer(storage, embedder, journal, Vault(settings.vault_dir))
    app = create_app(settings, storage, embedder, journal, writer)
    config = uvicorn.Config(app, uds=str(settings.socket_path), log_config=None,
                            access_log=False, lifespan="off")
    server = _Server(config, settings.socket_path)
    log.info("event=core_start pid=%d schema_version=%d embedder=%s",
             os.getpid(), schema_version, settings.embedder)
    writer.start()
    extractor = start_extractor(settings, storage, embedder, journal, writer)
    try:
        server.run()
    finally:
        if extractor is not None:
            extractor.stop()
        writer.stop()
        storage.close()
        settings.socket_path.unlink(missing_ok=True)
        log.info("event=core_stop pid=%d", os.getpid())
        lock.close()


if __name__ == "__main__":
    main()
