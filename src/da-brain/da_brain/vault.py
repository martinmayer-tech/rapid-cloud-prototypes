"""Markdown vault (U7, REQ-006).

One file per memory at ``vault/memories/{category}/{YYYY-MM-DD}-{id}.md``,
with YAML frontmatter that ``python-frontmatter`` reads. Writes go through a
temporary name and rename. The database is the source of truth.
"""

from __future__ import annotations

from pathlib import Path

from da_brain.models import MemoryRow


class Vault:
    def __init__(self, directory: Path) -> None:
        raise NotImplementedError

    def path_for(self, memory: MemoryRow) -> Path:
        raise NotImplementedError

    def write(self, memory: MemoryRow) -> Path:
        """Frontmatter keys: id, category, tags, created_at, updated_at,
        importance_score, source_interaction_id. Body: the content."""
        raise NotImplementedError

    def repair(self, memories: list[MemoryRow]) -> int:
        """Write the file for each memory whose file is missing. Return the count written."""
        raise NotImplementedError
