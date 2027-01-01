"""Synthetic contract tests for deterministic memory chunk planning."""
from __future__ import annotations

import re
import unittest

from goal_memory_mcp.chunking import (
    ChunkingError,
    ChunkingPolicy,
    MemoryChunk,
    TokenOffset,
    plan_memory_chunks,
)


class WordOffsetTokenizer:
    """Test-only tokenizer; it does not represent a production model tokenizer."""

    _word = re.compile(r"\S+")

    def __init__(self) -> None:
        self.calls = 0

    def token_offsets(self, text: str) -> tuple[TokenOffset, ...]:
        self.calls += 1
        return tuple(
            TokenOffset(match.start(), match.end()) for match in self._word.finditer(text)
        )


class FixedOffsetTokenizer:
    def __init__(self, offsets: tuple[TokenOffset, ...]) -> None:
        self.offsets = offsets

    def token_offsets(self, text: str) -> tuple[TokenOffset, ...]:
        return self.offsets


class MemoryChunkingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tokenizer = WordOffsetTokenizer()
        self.policy = ChunkingPolicy(
            target_tokens=3,
            max_tokens=4,
            max_input_characters=16000,
        )

    def plan(self, content: str, **overrides: object) -> tuple[MemoryChunk, ...]:
        arguments: dict[str, object] = {
            "memory_id": "memory-123",
            "source_revision": "a" * 64,
            "model_space_id": "goal-memory-space-v1",
            "model_revision": "encoder-revision-1",
            "content": content,
            "tokenizer": self.tokenizer,
            "policy": self.policy,
        }
        arguments.update(overrides)
        return plan_memory_chunks(**arguments)  # type: ignore[arg-type]

    def test_short_entry_is_one_exact_parent_bound_chunk(self) -> None:
        content = "A short note stays."
        chunks = self.plan(content)

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].text, content)
        self.assertEqual(chunks[0].token_count, 4)
        self.assertEqual(chunks[0].memory_id, "memory-123")
        self.assertEqual(chunks[0].source_revision, "a" * 64)
        self.assertEqual((chunks[0].ordinal, chunks[0].character_start), (0, 0))

    def test_long_content_prefers_sentence_boundaries_and_stays_bounded(self) -> None:
        content = "One. Two. Three. Four. Five. Six."
        chunks = self.plan(content)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(
            all(0 < chunk.token_count <= self.policy.max_tokens for chunk in chunks)
        )
        self.assertEqual("".join(chunk.text for chunk in chunks), content)
        self.assertEqual([chunk.ordinal for chunk in chunks], list(range(len(chunks))))
        self.assertTrue(chunks[0].text.rstrip().endswith("."))

    def test_paragraph_boundary_is_preferred_near_target(self) -> None:
        content = "alpha beta\n\ngamma delta epsilon zeta"
        chunks = self.plan(content)

        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0].text, "alpha beta")
        self.assertEqual("".join(chunk.text for chunk in chunks), content)

    def test_token_target_fallback_never_exceeds_maximum(self) -> None:
        content = "alpha beta gamma delta epsilon zeta eta"
        chunks = self.plan(content)

        self.assertEqual([chunk.token_count for chunk in chunks], [3, 4])
        self.assertEqual("".join(chunk.text for chunk in chunks), content)

    def test_character_limit_is_checked_before_tokenizer_execution(self) -> None:
        with self.assertRaisesRegex(ChunkingError, "max_input_characters"):
            self.plan("x" * 16001)
        self.assertEqual(self.tokenizer.calls, 0)

    def test_bad_offsets_are_rejected(self) -> None:
        bad_tokenizer = FixedOffsetTokenizer(
            (TokenOffset(0, 4), TokenOffset(3, 6))
        )
        with self.assertRaisesRegex(ChunkingError, "ordered"):
            self.plan("abcdef", tokenizer=bad_tokenizer)

    def test_out_of_range_offsets_are_rejected(self) -> None:
        bad_tokenizer = FixedOffsetTokenizer((TokenOffset(0, 9),))
        with self.assertRaisesRegex(ChunkingError, "in range"):
            self.plan("short", tokenizer=bad_tokenizer)

    def test_empty_tokenization_is_not_misreported_as_a_chunk(self) -> None:
        with self.assertRaisesRegex(ChunkingError, "no content tokens"):
            self.plan("text", tokenizer=FixedOffsetTokenizer(()))

    def test_projection_key_is_stable_and_model_revision_scoped(self) -> None:
        chunk = self.plan("a short note")[0]
        replay = self.plan("a short note")[0]
        other_model = self.plan(
            "a short note", model_revision="encoder-revision-2"
        )[0]
        other_parent = self.plan("a short note", memory_id="memory-456")[0]

        self.assertEqual(chunk.projection_key, replay.projection_key)
        self.assertNotEqual(chunk.projection_key, other_model.projection_key)
        self.assertNotEqual(chunk.projection_key, other_parent.projection_key)

    def test_invalid_source_revision_is_rejected(self) -> None:
        with self.assertRaisesRegex(ChunkingError, "SHA-256"):
            self.plan("a short note", source_revision="not-a-digest")

    def test_non_string_source_revision_is_rejected(self) -> None:
        with self.assertRaisesRegex(ChunkingError, "SHA-256"):
            self.plan("a short note", source_revision=42)

    def test_boolean_chunk_limits_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive integers"):
            ChunkingPolicy(target_tokens=True, max_tokens=4, max_input_characters=100)

    def test_boolean_token_offsets_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "integer range"):
            TokenOffset(True, 2)


if __name__ == "__main__":
    unittest.main()
