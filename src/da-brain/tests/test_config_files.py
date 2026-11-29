"""req-007-claude-integration AC-2: the Claude config files parse and name da-brain-mcp."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DESKTOP_CONFIG = REPO / "docs/da-brain/claude_desktop_config.json"
CODE_CONFIG = REPO / "src/da-brain/.mcp.json"


def _server(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["mcpServers"]["da-brain"]


def _words(server: dict) -> list[str]:
    return [server["command"], *server.get("args", [])]


def test_req_007_ac2_desktop_config_parses_and_names_the_adapter() -> None:
    server = _server(DESKTOP_CONFIG)
    assert "da-brain-mcp" in _words(server)
    assert "--directory" in server["args"]


def test_req_007_ac2_desktop_config_sets_the_azure_settings_without_a_key() -> None:
    env = _server(DESKTOP_CONFIG)["env"]
    assert set(env) == {"DA_BRAIN_AZURE_ENDPOINT", "DA_BRAIN_AZURE_DEPLOYMENT"}


def test_req_007_ac2_code_config_parses_and_names_the_adapter() -> None:
    assert "da-brain-mcp" in _words(_server(CODE_CONFIG))
