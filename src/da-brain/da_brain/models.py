"""Request and record models shared by the core, the writer, and the clients.

The request models mirror ``plan/current/openapi-spec.yaml``. Validation
errors name the field, and never echo the submitted text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CATEGORIES = ("fact", "preference", "project", "decision")
Category = Literal["fact", "preference", "project", "decision"]
OwnerType = Literal["memory", "interaction"]

TAG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}$")
SESSION_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
MAX_TAGS = 20
MAX_MEMORY_CHARS = 32_000
MAX_INTERACTION_CHARS = 200_000


def _normalise_tags(tags: list[str]) -> list[str]:
    cleaned = [t.strip().lower() for t in tags]
    for tag in cleaned:
        if not TAG_PATTERN.match(tag):
            raise ValueError("tags: each tag must match [a-z0-9][a-z0-9-]{0,49}")
    return cleaned


class MemoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=MAX_MEMORY_CHARS)
    category: Category
    tags: list[str] = Field(default_factory=list, max_length=MAX_TAGS)
    importance_score: float = Field(default=0.5, ge=0.0, le=1.0)

    @field_validator("content")
    @classmethod
    def _content_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content: must not be blank")
        return value

    @field_validator("tags")
    @classmethod
    def _tags_valid(cls, value: list[str]) -> list[str]:
        return _normalise_tags(value)


class InteractionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request: str = Field(min_length=1, max_length=MAX_INTERACTION_CHARS)
    output: str = Field(min_length=1, max_length=MAX_INTERACTION_CHARS)
    session_id: str = Field(pattern=SESSION_PATTERN.pattern)
    tags: list[str] = Field(default_factory=list, max_length=MAX_TAGS)

    @field_validator("tags")
    @classmethod
    def _tags_valid(cls, value: list[str]) -> list[str]:
        return _normalise_tags(value)


@dataclass(frozen=True)
class ChunkInput:
    """One chunk to store. ``embedding`` is None when the embedder failed."""

    seq: int
    text: str
    embedding: list[float] | None = None
    model: str | None = None


@dataclass(frozen=True)
class ChunkHit:
    """One chunk matched by a keyword or vector query, with its 1-based rank."""

    owner_type: OwnerType
    owner_id: str
    chunk_id: int
    rank: int


@dataclass(frozen=True)
class MemoryRow:
    id: str
    request_id: str
    created_at: str
    updated_at: str
    category: str
    content: str
    source_interaction_id: str | None
    importance_score: float
    tags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class InteractionRow:
    id: str
    request_id: str
    session_id: str
    timestamp: str
    user_request: str
    assistant_output: str
    tags: list[str] = field(default_factory=list)
