"""MCP adapter (U8, REQ-002 to REQ-005, REQ-007).

Uses ``mcp`` 2.x: ``from mcp.server.mcpserver import MCPServer``. Raise
``mcp.server.mcpserver.exceptions.ToolError`` for input errors, so the client
sees the message.

Contract for U8:

- ``build_server(client)`` returns an MCPServer named ``da-brain`` with tools
  ``save_memory(content, category, tags)``, ``log_interaction(request, output,
  tags, session_id)``, ``search_brain(query, limit)``, and resource
  ``brain://recent-context``. Write tools return ``{"request_id", "status"}``.
- ``main()`` runs over stdio, or streamable HTTP on 127.0.0.1 with ``--http``.
  It calls ``client.ensure_core()`` before serving.
"""

from __future__ import annotations


def build_server(client):  # noqa: ANN001, ANN201
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
