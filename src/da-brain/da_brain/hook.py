"""Claude Code hook client (U9, REQ-008).

``da-brain-hook`` reads a hook payload on stdin. On ``UserPromptSubmit`` it
saves the prompt to ``pending/{session_id}.json``. On ``Stop`` it reads the last
assistant message from ``transcript_path`` and calls ``create_interaction``.
On any error it writes one line to stderr naming the error class, and exits 0.
"""

from __future__ import annotations


def main() -> None:
    raise NotImplementedError
