"""Sanitized typed errors shared by Goal Memory application layers."""
from __future__ import annotations

from typing import Dict


class GoalMemoryError(Exception):
    """Base for expected, safe-to-report application errors."""

    code = "goal_memory_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

    def to_dict(self) -> Dict[str, str]:
        """Return a stable public error envelope without internal exception data."""
        return {"code": self.code, "message": self.message}


class ConfigurationError(GoalMemoryError):
    """Base for invalid or missing runtime configuration."""

    def __init__(self, code: str, setting: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.setting = setting

    def to_dict(self) -> Dict[str, str]:
        return {**super().to_dict(), "setting": self.setting}


class MissingConfigurationError(ConfigurationError):
    """A required configuration key was not supplied."""

    def __init__(self, setting: str) -> None:
        super().__init__(
            "configuration_missing",
            setting,
            "Required configuration is missing or empty.",
        )


class InvalidConfigurationError(ConfigurationError):
    """A configuration key has an invalid shape or value."""

    def __init__(self, setting: str, reason: str) -> None:
        super().__init__(
            "configuration_invalid",
            setting,
            "Configuration is invalid: " + reason + ".",
        )
