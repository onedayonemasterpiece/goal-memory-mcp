"""Typed configuration loading for the Goal Memory runtime.

Configuration is read only when Settings.from_env() is called. Importing the
package never reads the process environment or touches the target filesystem.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .errors import InvalidConfigurationError, MissingConfigurationError


@dataclass(frozen=True)
class SecretReference:
    """Opaque secret-manager handle; this object never contains resolved secret bytes."""

    reference: str = field(repr=False)

    def __str__(self) -> str:
        return "SecretReference(<redacted>)"


@dataclass(frozen=True)
class Settings:
    """Explicit startup settings; capacity and generation values have no guessed defaults."""

    target_owner: str
    target_id: str
    pg_socket_dir: Path
    pg_data_dir: Path
    pg_database: str
    pg_reader_user: str
    pg_writer_user: str
    pg_migrator_user: str
    database_generation: str
    writer_generation: str
    pg_major_version: int
    migrations_dir: Path
    reader_pool_size: int
    writer_pool_size: int
    auth_issuer: str
    auth_audience: str
    auth_credential_ref: Optional[SecretReference] = field(default=None, repr=False)
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env: Optional[Mapping[str, str]] = None) -> "Settings":
        """Load and validate settings without exposing invalid values in errors."""
        source = os.environ if env is None else env

        return cls(
            target_owner=_required(source, "GOAL_MEMORY_TARGET_OWNER"),
            target_id=_required(source, "GOAL_MEMORY_TARGET_ID"),
            pg_socket_dir=_absolute_path(source, "GOAL_MEMORY_PG_SOCKET_DIR"),
            pg_data_dir=_absolute_path(source, "GOAL_MEMORY_PG_DATA_DIR"),
            pg_database=_required(source, "GOAL_MEMORY_PG_DATABASE"),
            pg_reader_user=_postgres_login_role(source, "GOAL_MEMORY_PG_READER_USER"),
            pg_writer_user=_postgres_login_role(source, "GOAL_MEMORY_PG_WRITER_USER"),
            pg_migrator_user=_postgres_login_role(source, "GOAL_MEMORY_PG_MIGRATOR_USER"),
            database_generation=_required(source, "GOAL_MEMORY_DATABASE_GENERATION"),
            writer_generation=_required(source, "GOAL_MEMORY_WRITER_GENERATION"),
            pg_major_version=_positive_integer(source, "GOAL_MEMORY_PG_MAJOR_VERSION"),
            migrations_dir=_absolute_path(source, "GOAL_MEMORY_MIGRATIONS_DIR"),
            reader_pool_size=_positive_integer(source, "GOAL_MEMORY_READER_POOL_SIZE"),
            writer_pool_size=_positive_integer(source, "GOAL_MEMORY_WRITER_POOL_SIZE"),
            auth_issuer=_required(source, "GOAL_MEMORY_AUTH_ISSUER"),
            auth_audience=_required(source, "GOAL_MEMORY_AUTH_AUDIENCE"),
            auth_credential_ref=_optional_secret_reference(
                source, "GOAL_MEMORY_AUTH_CREDENTIAL_REF"
            ),
            log_level=_log_level(source),
        )


def _required(env: Mapping[str, str], name: str) -> str:
    value = env.get(name)
    if value is None or not value.strip():
        raise MissingConfigurationError(name)
    return value.strip()


def _postgres_login_role(env: Mapping[str, str], name: str) -> str:
    """Load a trusted PostgreSQL login-role name without accepting NUL bytes."""
    value = _required(env, name)
    if "\x00" in value:
        raise InvalidConfigurationError(name, "must be a PostgreSQL login-role name")
    return value


def _absolute_path(env: Mapping[str, str], name: str) -> Path:
    value = Path(_required(env, name))
    if not value.is_absolute():
        raise InvalidConfigurationError(name, "must be an absolute path")
    return value


def _positive_integer(env: Mapping[str, str], name: str) -> int:
    raw_value = _required(env, name)
    try:
        value = int(raw_value, 10)
    except ValueError:
        raise InvalidConfigurationError(name, "must be a positive integer") from None
    if value <= 0:
        raise InvalidConfigurationError(name, "must be a positive integer")
    return value


def _optional_secret_reference(
    env: Mapping[str, str], name: str
) -> Optional[SecretReference]:
    raw_value = env.get(name)
    if raw_value is None:
        return None
    if not raw_value.strip():
        raise InvalidConfigurationError(name, "must be a non-empty reference")
    return SecretReference(raw_value.strip())


def _log_level(env: Mapping[str, str]) -> str:
    raw_value = env.get("GOAL_MEMORY_LOG_LEVEL")
    if raw_value is None:
        return "INFO"
    value = raw_value.strip().upper()
    if value not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise InvalidConfigurationError(
            "GOAL_MEMORY_LOG_LEVEL", "must be DEBUG, INFO, WARNING, ERROR or CRITICAL"
        )
    return value
