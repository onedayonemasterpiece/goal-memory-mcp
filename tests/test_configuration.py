"""Configuration and safe-error contract tests using synthetic environment values."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from goal_memory_mcp.config import SecretReference, Settings
from goal_memory_mcp.errors import (
    InvalidConfigurationError,
    MissingConfigurationError,
)


def valid_environment() -> dict[str, str]:
    return {
        "GOAL_MEMORY_TARGET_OWNER": "synthetic-owner",
        "GOAL_MEMORY_TARGET_ID": "synthetic-target",
        "GOAL_MEMORY_PG_SOCKET_DIR": "/run/goal-memory",
        "GOAL_MEMORY_PG_DATA_DIR": "/var/lib/goal-memory/pg",
        "GOAL_MEMORY_PG_DATABASE": "goal_memory",
        "GOAL_MEMORY_PG_READER_USER": "goal_memory_reader",
        "GOAL_MEMORY_PG_WRITER_USER": "goal_memory_writer",
        "GOAL_MEMORY_PG_MIGRATOR_USER": "goal_memory_migrator",
        "GOAL_MEMORY_DATABASE_GENERATION": "synthetic-db-generation",
        "GOAL_MEMORY_WRITER_GENERATION": "synthetic-writer-generation",
        "GOAL_MEMORY_PG_MAJOR_VERSION": "16",
        "GOAL_MEMORY_MIGRATIONS_DIR": "/opt/goal-memory/migrations",
        "GOAL_MEMORY_READER_POOL_SIZE": "2",
        "GOAL_MEMORY_WRITER_POOL_SIZE": "1",
        "GOAL_MEMORY_AUTH_ISSUER": "https://identity.invalid",
        "GOAL_MEMORY_AUTH_AUDIENCE": "goal-memory-test",
    }


class SettingsTests(unittest.TestCase):
    def test_required_values_are_typed_and_optional_values_have_explicit_defaults(self) -> None:
        settings = Settings.from_env(valid_environment())

        self.assertEqual(settings.pg_major_version, 16)
        self.assertEqual(settings.reader_pool_size, 2)
        self.assertEqual(settings.writer_pool_size, 1)
        self.assertEqual(settings.pg_reader_user, "goal_memory_reader")
        self.assertEqual(settings.pg_writer_user, "goal_memory_writer")
        self.assertEqual(settings.pg_migrator_user, "goal_memory_migrator")
        self.assertEqual(settings.log_level, "INFO")
        self.assertIsNone(settings.auth_credential_ref)

    def test_postgres_login_roles_are_required_and_reject_nul(self) -> None:
        for name in (
            "GOAL_MEMORY_PG_READER_USER",
            "GOAL_MEMORY_PG_WRITER_USER",
            "GOAL_MEMORY_PG_MIGRATOR_USER",
        ):
            with self.subTest(setting=name):
                env = valid_environment()
                del env[name]
                with self.assertRaises(MissingConfigurationError) as raised:
                    Settings.from_env(env)
                self.assertEqual(raised.exception.setting, name)

                env = valid_environment()
                env[name] = "bad\x00role"
                with self.assertRaises(InvalidConfigurationError) as raised:
                    Settings.from_env(env)
                self.assertEqual(raised.exception.setting, name)
                self.assertNotIn("bad", str(raised.exception))

    def test_opaque_credential_reference_is_typed_and_redacted(self) -> None:
        env = valid_environment()
        env["GOAL_MEMORY_AUTH_CREDENTIAL_REF"] = "secret-provider:synthetic-handle"

        settings = Settings.from_env(env)

        self.assertIsInstance(settings.auth_credential_ref, SecretReference)
        self.assertNotIn("synthetic-handle", repr(settings))
        self.assertNotIn("synthetic-handle", str(settings.auth_credential_ref))

    def test_missing_required_setting_returns_structured_safe_error(self) -> None:
        env = valid_environment()
        del env["GOAL_MEMORY_AUTH_AUDIENCE"]

        with self.assertRaises(MissingConfigurationError) as raised:
            Settings.from_env(env)

        self.assertEqual(
            raised.exception.to_dict(),
            {
                "code": "configuration_missing",
                "message": "Required configuration is missing or empty.",
                "setting": "GOAL_MEMORY_AUTH_AUDIENCE",
            },
        )

    def test_relative_paths_are_rejected_without_echoing_the_value(self) -> None:
        env = valid_environment()
        env["GOAL_MEMORY_PG_SOCKET_DIR"] = "relative/private/socket"

        with self.assertRaises(InvalidConfigurationError) as raised:
            Settings.from_env(env)

        self.assertEqual(raised.exception.setting, "GOAL_MEMORY_PG_SOCKET_DIR")
        self.assertNotIn("relative/private/socket", str(raised.exception))

    def test_pool_sizes_must_be_positive_integers(self) -> None:
        for invalid in ("not-a-number", "0", "-1"):
            with self.subTest(invalid=invalid):
                env = valid_environment()
                env["GOAL_MEMORY_READER_POOL_SIZE"] = invalid

                with self.assertRaises(InvalidConfigurationError) as raised:
                    Settings.from_env(env)

                self.assertEqual(
                    raised.exception.setting, "GOAL_MEMORY_READER_POOL_SIZE"
                )
                self.assertNotIn(invalid, str(raised.exception))

    def test_invalid_log_level_is_rejected(self) -> None:
        env = valid_environment()
        env["GOAL_MEMORY_LOG_LEVEL"] = "TRACE"

        with self.assertRaises(InvalidConfigurationError) as raised:
            Settings.from_env(env)

        self.assertEqual(raised.exception.setting, "GOAL_MEMORY_LOG_LEVEL")


if __name__ == "__main__":
    unittest.main()
