"""Synthetic contract tests for the typed memory.append command envelope."""
from __future__ import annotations

import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pydantic import ValidationError

from goal_memory_mcp.memory_append import MemoryAppendCommand, MemorySourceReference


def valid_command(**overrides) -> MemoryAppendCommand:
    values = {
        "idempotency_key": "client-key-0001",
        "scope": "project",
        "project_id": "project-1",
        "goal_id": "goal-1",
        "content": "Preserve the exact source-grounded observation.",
        "author_label": "observation",
        "source_refs": [
            {
                "type": "repo_file",
                "id": "owner/repository:docs/README.md",
                "revision": "a" * 40,
            }
        ],
    }
    values.update(overrides)
    return MemoryAppendCommand(**values)


class MemoryAppendCommandTest(unittest.TestCase):
    def test_digest_is_stable_and_excludes_idempotency_key(self) -> None:
        first = valid_command(idempotency_key="client-key-0001")
        retry = valid_command(idempotency_key="client-key-0002")

        self.assertEqual(first.request_digest, retry.request_digest)
        self.assertEqual(
            first.content_sha256,
            "39c0a17961a2288c38c50ba439e0a2937f1337c5335fe4a0013e9cf52139dd02",
        )

    def test_source_reference_order_is_part_of_semantic_digest(self) -> None:
        refs = [
            MemorySourceReference(type="git_commit", id="a" * 40),
            MemorySourceReference(type="provider_operation", id="operation-1"),
        ]
        first = valid_command(source_refs=refs)
        second = valid_command(source_refs=list(reversed(refs)))

        self.assertNotEqual(first.request_digest, second.request_digest)

    def test_role_keys_are_normalized_as_an_unordered_label_set(self) -> None:
        first = valid_command(scope="role", role_keys=["reviewer", "executor"])
        second = valid_command(scope="role", role_keys=["executor", "reviewer"])

        self.assertEqual(first.role_keys, ("executor", "reviewer"))
        self.assertEqual(first.request_digest, second.request_digest)

    def test_scope_invariants_are_enforced(self) -> None:
        invalid_requests = (
            {"scope": "global", "project_id": "project-1"},
            {"scope": "project", "project_id": None},
            {"scope": "project", "role_keys": []},
            {"scope": "role", "role_keys": None},
            {"scope": "global", "goal_id": "goal-1"},
        )
        for overrides in invalid_requests:
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValidationError):
                    valid_command(**overrides)

    def test_duplicate_role_keys_and_source_refs_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            valid_command(scope="role", role_keys=["executor", "executor"])

        source = {
            "type": "repo_file",
            "id": "owner/repository:docs/README.md",
            "revision": "a" * 40,
        }
        with self.assertRaises(ValidationError):
            valid_command(source_refs=[source, source])

    def test_external_uri_requires_an_absolute_uri(self) -> None:
        with self.assertRaises(ValidationError):
            MemorySourceReference(type="external_uri", id="/relative/path")
        reference = MemorySourceReference(
            type="external_uri", id="https://example.test/source"
        )
        self.assertEqual(reference.id, "https://example.test/source")

    def test_unknown_properties_are_rejected_at_both_levels(self) -> None:
        with self.assertRaises(ValidationError):
            valid_command(principal_ref="caller-controlled")

        with self.assertRaises(ValidationError):
            valid_command(
                source_refs=[
                    {
                        "type": "artifact",
                        "id": "artifact-1",
                        "handler": "caller-selected",
                    }
                ]
            )

    def test_non_whitespace_content_is_required_and_preserved(self) -> None:
        with self.assertRaises(ValidationError):
            valid_command(content="   ")

        content = "  preserve surrounding spaces  "
        self.assertEqual(valid_command(content=content).content, content)


if __name__ == "__main__":
    unittest.main()
