"""da-brain: a local second brain for Claude.

The core service owns the data folder (ADR-0002). MCP adapters and the hook
client call its API on a Unix socket (ADR-0003).
"""

__version__ = "0.1.0"
