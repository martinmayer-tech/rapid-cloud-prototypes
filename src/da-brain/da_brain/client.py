"""Client for the core API, used by the MCP adapter and the hook client (U8).

Contract for U8:

- ``CoreClient(settings)`` talks HTTP over ``settings.socket_path`` with
  ``httpx2.Client(transport=httpx2.HTTPTransport(uds=...))``.
- ``ensure_core(timeout=10)`` checks ``GET /v1/health``. If it fails, it starts
  ``python -m da_brain.core`` detached (new session, stdio to devnull) with the
  same environment, then polls the socket until healthy or the timeout ends.
- Methods map to the API: ``health``, ``create_memory``, ``create_interaction``,
  ``queue_status``, ``search``, ``recent_context``. A 422 raises
  ``CoreValidationError(field, message)``. Other failures raise ``CoreUnavailable``.
"""

from __future__ import annotations


class CoreUnavailable(Exception):
    pass


class CoreValidationError(Exception):
    def __init__(self, field: str | None, message: str) -> None:
        super().__init__(message)
        self.field = field


class CoreClient:
    def __init__(self, settings) -> None:  # noqa: ANN001
        raise NotImplementedError
