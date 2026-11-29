"""Markdown vault (U7, REQ-006).

One file per memory at ``vault/memories/{category}/{YYYY-MM-DD}-{id}.md``,
with YAML frontmatter that ``python-frontmatter`` reads. Writes go through a
temporary name and rename. The database is the source of truth.
"""

from __future__ import annotations

import contextlib
import os
import re
import tempfile
from pathlib import Path

import frontmatter

from da_brain.models import CATEGORIES, MemoryRow

_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,63}$")
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}")
_DIR_MODE = 0o700
_FILE_MODE = 0o600


class Vault:
    def __init__(self, directory: Path) -> None:
        self._directory = Path(directory)

    def path_for(self, memory: MemoryRow) -> Path:
        if memory.category not in CATEGORIES:
            raise ValueError("category: must be fact, preference, project or decision")
        if not _ID_PATTERN.match(memory.id):
            raise ValueError("id: must be a plain token of letters, digits and hyphens")
        date = _DATE_PATTERN.match(memory.created_at)
        if date is None:
            raise ValueError("created_at: must start with YYYY-MM-DD")
        name = f"{date.group(0)}-{memory.id}.md"
        return self._directory / "memories" / memory.category / name

    def write(self, memory: MemoryRow) -> Path:
        """Frontmatter keys: id, category, tags, created_at, updated_at,
        importance_score, source_interaction_id. Body: the content."""
        path = self.path_for(memory)
        self._make_folders(path.parent)
        post = frontmatter.Post(
            memory.content,
            id=memory.id,
            category=memory.category,
            tags=list(memory.tags),
            created_at=memory.created_at,
            updated_at=memory.updated_at,
            importance_score=memory.importance_score,
            source_interaction_id=memory.source_interaction_id,
        )
        text = frontmatter.dumps(post)
        self._atomic_write(path, text)
        return path

    def repair(self, memories: list[MemoryRow]) -> int:
        """Write the file for each memory whose file is missing. Return the count written."""
        written = 0
        for memory in memories:
            if not self.path_for(memory).exists():
                self.write(memory)
                written += 1
        return written

    def _make_folders(self, leaf: Path) -> None:
        """Create the folders from the vault root down, each with mode 0700."""
        for folder in (self._directory, self._directory / "memories", leaf):
            folder.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
            os.chmod(folder, _DIR_MODE)

    @staticmethod
    def _atomic_write(path: Path, text: str) -> None:
        fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".md")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(temp_name, _FILE_MODE)
            os.replace(temp_name, path)
        except BaseException:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temp_name)
            raise
