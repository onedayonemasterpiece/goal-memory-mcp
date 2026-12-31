"""Strict command envelope for the authenticated memory.append MCP operation."""
from __future__ import annotations

import hashlib
import json
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


MemoryScope = Literal["global", "project", "role"]
MemoryAuthorLabel = Literal["assertion", "observation", "inference", "unknown"]
MemorySourceType = Literal[
    "repo_file",
    "git_commit",
    "provider_operation",
    "message",
    "artifact",
    "external_uri",
    "other",
]


def _trimmed_nonempty(value: str, *, field_name: str, maximum: int) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be non-empty")
    if len(normalized) > maximum:
        raise ValueError(f"{field_name} exceeds its maximum length")
    return normalized


class MemorySourceReference(BaseModel):
    """Typed provenance locator; it is data and is never fetched by this tool."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: MemorySourceType
    id: str = Field(min_length=1, max_length=1024)
    revision: str | None = Field(default=None, min_length=1, max_length=256)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        return _trimmed_nonempty(value, field_name="source reference id", maximum=1024)

    @field_validator("revision")
    @classmethod
    def validate_revision(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _trimmed_nonempty(value, field_name="source revision", maximum=256)

    @model_validator(mode="after")
    def validate_absolute_external_uri(self) -> "MemorySourceReference":
        if self.type == "external_uri":
            try:
                parsed = urlsplit(self.id)
            except ValueError:
                raise ValueError("external_uri source id must be an absolute URI") from None
            if not parsed.scheme:
                raise ValueError("external_uri source id must be an absolute URI")
        return self


class MemoryAppendCommand(BaseModel):
    """Normalized immutable envelope passed to the Goal Memory database port."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    idempotency_key: str = Field(min_length=8, max_length=128)
    scope: MemoryScope
    project_id: str | None = Field(default=None, min_length=1, max_length=128)
    goal_id: str | None = Field(default=None, min_length=1, max_length=128)
    role_keys: tuple[str, ...] | None = Field(default=None, max_length=8)
    content: str = Field(min_length=1, max_length=16000)
    author_label: MemoryAuthorLabel
    source_refs: tuple[MemorySourceReference, ...] = Field(default_factory=tuple, max_length=16)

    @field_validator("idempotency_key")
    @classmethod
    def validate_idempotency_key(cls, value: str) -> str:
        normalized = _trimmed_nonempty(
            value, field_name="idempotency_key", maximum=128
        )
        if len(normalized) < 8:
            raise ValueError("idempotency_key must contain at least 8 characters")
        return normalized

    @field_validator("project_id", "goal_id")
    @classmethod
    def normalize_optional_ids(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _trimmed_nonempty(value, field_name="identifier", maximum=128)

    @field_validator("role_keys")
    @classmethod
    def normalize_role_keys(
        cls, values: tuple[str, ...] | None
    ) -> tuple[str, ...] | None:
        if values is None:
            return None
        normalized = tuple(
            _trimmed_nonempty(value, field_name="role key", maximum=128)
            for value in values
        )
        if len(normalized) > 8:
            raise ValueError("role scope accepts at most 8 role keys")
        if len(normalized) != len(set(normalized)):
            raise ValueError("role_keys must be unique")
        return tuple(sorted(normalized))

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content must contain non-whitespace text")
        return value

    @model_validator(mode="after")
    def validate_scope_and_sources(self) -> "MemoryAppendCommand":
        if self.scope == "global":
            if (
                self.project_id is not None
                or self.goal_id is not None
                or self.role_keys is not None
            ):
                raise ValueError(
                    "global scope does not accept project_id, goal_id or role_keys"
                )
        elif self.project_id is None:
            raise ValueError("project_id is required for project and role scopes")

        if self.scope == "project" and self.role_keys is not None:
            raise ValueError("project scope does not accept role_keys")
        if self.scope == "role" and not self.role_keys:
            raise ValueError("role scope requires between 1 and 8 role_keys")

        source_keys = [
            (source.type, source.id, source.revision)
            for source in self.source_refs
        ]
        if len(source_keys) != len(set(source_keys)):
            raise ValueError("source_refs must not contain duplicate references")
        return self

    @property
    def semantic_request(self) -> dict[str, object]:
        """Return the contract's stable semantic fields, excluding transport data."""

        return {
            "scope": self.scope,
            "project_id": self.project_id,
            "goal_id": self.goal_id,
            "role_keys": list(self.role_keys or ()),
            "content": self.content,
            "author_label": self.author_label,
            "source_refs": [
                {
                    "type": source.type,
                    "id": source.id,
                    "revision": source.revision,
                }
                for source in self.source_refs
            ],
        }

    @property
    def request_digest(self) -> str:
        """Hash normalized semantic content; idempotency key is its lookup key."""

        canonical = json.dumps(
            self.semantic_request,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    @property
    def content_sha256(self) -> str:
        """Return the canonical UTF-8 content digest."""

        return hashlib.sha256(self.content.encode("utf-8")).hexdigest()
