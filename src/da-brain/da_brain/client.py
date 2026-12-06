"""Client for the core API, used by the MCP adapter and the hook client (U8).

``CoreClient`` talks HTTP to the core over the Unix socket in
``settings.socket_path``. A 422 raises ``CoreValidationError`` with the field
name. Any other failure raises ``CoreUnavailable``. Neither message holds
request text.

``ensure_core`` starts ``python -m da_brain.core`` when no core answers. If two
adapters race, the losing core exits with code 3 and both clients reach the
winner.
"""

from __future__ import annotations

import logging
import subprocess
import sys
import time
from typing import Any, Self

import httpx2

from da_brain.config import Settings

EXIT_ALREADY_RUNNING = 3
POLL_SECONDS = 0.1

# httpx2 logs each request URL at INFO, and a search URL holds the query text.
# The MCP SDK sends INFO logs to stderr, which Claude Desktop keeps in its log
# files. Keep the HTTP client quiet below WARNING, so no request text reaches a log.
for _name in ("httpx2", "httpcore2"):
    logging.getLogger(_name).setLevel(logging.WARNING)


class CoreUnavailable(Exception):
    pass


class CoreValidationError(Exception):
    def __init__(self, field: str | None, message: str) -> None:
        super().__init__(message)
        self.field = field
        self.message = message


class CoreClient:
    def __init__(self, settings: Settings, timeout: float = 10.0) -> None:
        self.settings = settings
        self._http = httpx2.Client(
            transport=httpx2.HTTPTransport(uds=str(settings.socket_path)),
            base_url="http://localhost",
            timeout=timeout,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    # --- API calls ---------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/v1/health")

    def create_memory(self, content: str, category: str, tags: list[str] | None = None,
                      importance_score: float | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"content": content, "category": category, "tags": tags or []}
        if importance_score is not None:
            body["importance_score"] = importance_score
        return self._request("POST", "/v1/memories", json=body)

    def create_interaction(self, request: str, output: str, session_id: str,
                           tags: list[str] | None = None) -> dict[str, Any]:
        body = {"request": request, "output": output, "session_id": session_id, "tags": tags or []}
        return self._request("POST", "/v1/interactions", json=body)

    def queue_status(self, request_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/queue/{request_id}")

    def search(self, query: str, limit: int = 10, expand: bool = False, hops: int = 2) -> dict[str, Any]:
        params: dict[str, Any] = {"q": query, "limit": limit}
        if expand:
            params.update(expand="true", hops=hops)
        return self._request("GET", "/v1/search", params=params)

    def recent_context(self) -> dict[str, Any]:
        return self._request("GET", "/v1/recent-context")

    # --- core start --------------------------------------------------------------

    def ensure_core(self, timeout: float = 10.0) -> subprocess.Popen | None:
        """Make sure a core answers. Start one if none does.

        Return the process this call started, or None when a core already ran.
        Raise ``CoreUnavailable`` if no core answers within ``timeout`` seconds.
        """
        if self._healthy():
            return None
        # Start in the data folder, with -P, so no module in the caller's
        # working folder can shadow a da-brain import (security finding S-009).
        self.settings.ensure_home()
        process = subprocess.Popen(
            [sys.executable, "-P", "-m", "da_brain.core"],
            cwd=self.settings.home,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        deadline = time.monotonic() + timeout
        while True:
            if self._healthy():
                return process
            code = process.poll()
            if code is not None and code != EXIT_ALREADY_RUNNING:
                raise CoreUnavailable(f"The da-brain core stopped at start with exit code {code}.")
            if time.monotonic() >= deadline:
                raise CoreUnavailable("The da-brain core did not answer in time.")
            time.sleep(POLL_SECONDS)

    def _healthy(self) -> bool:
        try:
            self.health()
        except CoreUnavailable:
            return False
        return True

    # --- transport ---------------------------------------------------------------

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = self._http.request(method, path, **kwargs)
        except httpx2.TransportError as exc:
            # Name the error class only. The message could echo request details.
            raise CoreUnavailable(f"The da-brain core is not reachable ({type(exc).__name__}).") from None
        if response.status_code in (422, 404):
            raise self._rejection(response) from None
        if response.status_code >= 400:
            raise CoreUnavailable(f"The da-brain core failed with status {response.status_code}.")
        try:
            return response.json()
        except ValueError:
            raise CoreUnavailable("The da-brain core sent a reply that is not JSON.") from None

    @staticmethod
    def _rejection(response: httpx2.Response) -> CoreValidationError:
        try:
            body = response.json()
            field = body.get("field")
            message = str(body.get("error") or "The core rejected the request.")
        except (ValueError, AttributeError):
            field, message = None, "The core rejected the request."
        return CoreValidationError(field if isinstance(field, str) else None, message)
