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
  and repairs), then serve on the socket and set it to mode 0600. Stop cleanly
  on SIGTERM. Log to ``core.log`` (5 MB, 3 files), never request or output text.
"""

from __future__ import annotations

EXIT_ALREADY_RUNNING = 3


def create_app(settings, storage, embedder, journal, writer):  # noqa: ANN001, ANN201
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
