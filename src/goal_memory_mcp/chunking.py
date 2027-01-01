"""Deterministic chunk planning for Goal Memory's derived semantic projection.

The tokenizer is injected by the target runtime. This module does not load a
model, select a model space, persist data, or depend on an indexing worker.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Protocol, Sequence


_SOURCE_REVISION_RE = re.compile(r"^[0-9a-f]{64}$")
_SENTENCE_ENDINGS = frozenset(".!?。！？")


class ChunkingError(ValueError):
    """Raised when a source record or tokenizer result cannot be chunked safely."""


@dataclass(frozen=True, slots=True)
class TokenOffset:
    """Character offsets for one content token; special tokens are excluded."""

    start: int
    end: int

    def __post_init__(self) -> None:
        if (
            isinstance(self.start, bool)
            or isinstance(self.end, bool)
            or not isinstance(self.start, int)
            or not isinstance(self.end, int)
            or self.start < 0
            or self.end <= self.start
        ):
            raise ValueError("token offsets must be a non-empty, non-negative integer range")


class OffsetTokenizer(Protocol):
    """Small adapter boundary over a tokenizer that returns source character offsets."""

    def token_offsets(self, text: str) -> Sequence[TokenOffset]:
        """Return ordered, non-overlapping offsets for content tokens in text."""


@dataclass(frozen=True, slots=True)
class ChunkingPolicy:
    """Explicit model-space limits; no model-specific defaults are guessed here."""

    target_tokens: int
    max_tokens: int
    max_input_characters: int

    def __post_init__(self) -> None:
        limits = (self.target_tokens, self.max_tokens, self.max_input_characters)
        if any(isinstance(value, bool) or not isinstance(value, int) or value <= 0 for value in limits):
            raise ValueError("chunk limits must be positive integers")
        if self.target_tokens > self.max_tokens:
            raise ValueError("target_tokens cannot exceed max_tokens")


@dataclass(frozen=True, slots=True)
class MemoryChunk:
    """One immutable search projection chunk tied to its canonical parent revision."""

    memory_id: str
    source_revision: str
    model_space_id: str
    model_revision: str
    ordinal: int
    text: str
    token_count: int
    character_start: int
    character_end: int

    @property
    def projection_key(self) -> str:
        """Stable key for one parent revision/chunk/model-space combination."""

        identity = json.dumps(
            [
                self.memory_id,
                self.source_revision,
                self.model_space_id,
                self.model_revision,
                self.ordinal,
                self.character_start,
                self.character_end,
            ],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def plan_memory_chunks(
    *,
    memory_id: str,
    source_revision: str,
    model_space_id: str,
    model_revision: str,
    content: str,
    tokenizer: OffsetTokenizer,
    policy: ChunkingPolicy,
) -> tuple[MemoryChunk, ...]:
    """Plan bounded coherent chunks without embedding metadata in their text.

    Short entries (at most max_tokens) remain one chunk. Longer entries prefer
    paragraph and sentence boundaries near target_tokens, while never exceeding
    max_tokens. Character slices partition the original content exactly.
    """

    _require_identifier(memory_id, "memory_id")
    if not isinstance(source_revision, str) or not _SOURCE_REVISION_RE.fullmatch(source_revision):
        raise ChunkingError("source_revision must be a lowercase SHA-256 digest")
    _require_identifier(model_space_id, "model_space_id")
    _require_identifier(model_revision, "model_revision")

    if not isinstance(content, str) or not content.strip():
        raise ChunkingError("content must contain non-whitespace text")
    if len(content) > policy.max_input_characters:
        raise ChunkingError("content exceeds max_input_characters")

    try:
        offsets = tuple(tokenizer.token_offsets(content))
    except Exception as exc:
        raise ChunkingError("tokenizer could not produce content offsets") from exc

    _validate_offsets(offsets, len(content))
    if not offsets:
        raise ChunkingError("tokenizer returned no content tokens")

    chunks: list[MemoryChunk] = []
    token_start = 0
    character_start = 0
    while token_start < len(offsets):
        token_end = _select_chunk_end(
            content=content,
            offsets=offsets,
            token_start=token_start,
            policy=policy,
        )
        character_end = (
            len(content) if token_end == len(offsets) else offsets[token_end - 1].end
        )
        chunk_text = content[character_start:character_end]
        chunks.append(
            MemoryChunk(
                memory_id=memory_id,
                source_revision=source_revision,
                model_space_id=model_space_id,
                model_revision=model_revision,
                ordinal=len(chunks),
                text=chunk_text,
                token_count=token_end - token_start,
                character_start=character_start,
                character_end=character_end,
            )
        )
        token_start = token_end
        character_start = character_end

    return tuple(chunks)


def _require_identifier(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise ChunkingError(
            f"{field} must be a non-empty identifier of at most 256 characters"
        )


def _validate_offsets(offsets: Sequence[TokenOffset], text_length: int) -> None:
    previous_end = 0
    for offset in offsets:
        if not isinstance(offset, TokenOffset):
            raise ChunkingError("tokenizer offsets must be TokenOffset values")
        if offset.start < previous_end or offset.end > text_length:
            raise ChunkingError(
                "tokenizer offsets must be ordered, non-overlapping and in range"
            )
        previous_end = offset.end


def _select_chunk_end(
    *,
    content: str,
    offsets: Sequence[TokenOffset],
    token_start: int,
    policy: ChunkingPolicy,
) -> int:
    remaining = len(offsets) - token_start
    if remaining <= policy.max_tokens:
        return len(offsets)

    hard_end = token_start + policy.max_tokens
    target_end = token_start + policy.target_tokens
    boundaries: list[tuple[int, int]] = []
    for end in range(token_start + 1, hard_end + 1):
        if end >= len(offsets):
            break
        rank = _boundary_rank(content, offsets[end - 1], offsets[end])
        if rank is not None:
            boundaries.append((abs(end - target_end), rank, end))

    if not boundaries:
        return target_end
    return min(boundaries)[2]


def _boundary_rank(
    content: str, previous: TokenOffset, following: TokenOffset
) -> int | None:
    gap = content[previous.end:following.start]
    if "\n\n" in gap:
        return 0
    if content[previous.end - 1] in _SENTENCE_ENDINGS:
        return 1
    return None
