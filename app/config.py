from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Mapping, Optional


class ConfigurationError(ValueError):
    """Raised when application configuration is invalid."""


DEMO_WRITE_APPROVAL_TOKEN = "I_APPROVE_DEMO_WRITES"

EXPECTED_USER_BY_PROFILE = {
    "TEST": "PLACEMENT_TEST",
    "DEMO": "PLACEMENT_REBUILD",
}

VALID_LOG_LEVELS = {
    "DEBUG",
    "INFO",
    "WARNING",
    "ERROR",
    "CRITICAL",
}

PLACEHOLDER_VALUES = {
    "",
    "changeme",
    "change-me",
    "replace-me",
    "password",
    "your-password",
    "your-secret-key",
    "secret",
    "placeholder",
    "example",
}


def _is_placeholder(value: str) -> bool:
    """Return True when a value is clearly a placeholder."""
    normalized = value.strip().lower()

    if normalized in PLACEHOLDER_VALUES:
        return True

    return normalized.startswith(
        (
            "replace-",
            "replace_",
            "your-",
            "your_",
            "insert-",
            "insert_",
            "<",
        )
    )


def _required(
    env: Mapping[str, str],
    name: str,
) -> str:
    """Read a required, non-empty configuration value."""
    value = env.get(name, "").strip()

    if not value:
        raise ConfigurationError(f"{name} is required.")

    return value


def _required_secret(
    env: Mapping[str, str],
    name: str,
) -> str:
    """Read a secret without accepting obvious placeholders."""
    value = _required(env, name)

    if _is_placeholder(value):
        raise ConfigurationError(
            f"{name} must be replaced with a real value."
        )

    return value


@dataclass(frozen=True)
class Settings:
    """Validated application settings.

    Passwords and the Flask secret key are excluded from repr()
    so printing this object does not expose those values.
    """

    profile: str
    oracle_user: str
    oracle_password: str = field(repr=False)
    oracle_host: str
    oracle_port: int
    oracle_service: str
    secret_key: str = field(repr=False)
    log_level: str
    writes_enabled: bool
    banner: str

    @classmethod
    def from_env(
        cls,
        env: Optional[Mapping[str, str]] = None,
        *,
        process_env: Optional[Mapping[str, str]] = None,
    ) -> "Settings":
        """Build settings from validated environment mappings.

        env:
            Configuration values, which may later be assembled from
            ordinary process variables and .env configuration.

        process_env:
            Actual process environment. The DEMO write-approval token
            is read exclusively from this mapping, so placing that token
            in a .env configuration mapping cannot enable DEMO writes.

        This module deliberately does not load .env or connect to Oracle.
        """
        config_env = os.environ if env is None else env
        shell_env = os.environ if process_env is None else process_env

        profile = _required(config_env, "DB_PROFILE").upper()

        if profile not in EXPECTED_USER_BY_PROFILE:
            raise ConfigurationError(
                "DB_PROFILE must be either TEST or DEMO."
            )

        oracle_user = _required(
            config_env,
            "ORACLE_USER",
        ).upper()

        expected_user = EXPECTED_USER_BY_PROFILE[profile]

        if oracle_user != expected_user:
            raise ConfigurationError(
                f"ORACLE_USER does not match the selected "
                f"{profile} profile. Expected {expected_user}."
            )

        oracle_password = _required_secret(
            config_env,
            "ORACLE_PASSWORD",
        )

        oracle_host = _required(
            config_env,
            "ORACLE_HOST",
        )

        oracle_service = _required(
            config_env,
            "ORACLE_SERVICE",
        )

        port_text = _required(
            config_env,
            "ORACLE_PORT",
        )

        if not port_text.isdecimal():
            raise ConfigurationError(
                "ORACLE_PORT must be a numeric port."
            )

        oracle_port = int(port_text)

        if not 1 <= oracle_port <= 65535:
            raise ConfigurationError(
                "ORACLE_PORT must be between 1 and 65535."
            )

        secret_key = _required_secret(
            config_env,
            "FLASK_SECRET_KEY",
        )

        if len(secret_key) < 32:
            raise ConfigurationError(
                "FLASK_SECRET_KEY must contain at least 32 characters."
            )

        log_level = config_env.get("LOG_LEVEL", "INFO").strip().upper()

        if log_level not in VALID_LOG_LEVELS:
            raise ConfigurationError(
                "LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, "
                "or CRITICAL."
            )

        approval = shell_env.get(
            "DEMO_WRITE_APPROVAL",
            "",
        ).strip()

        if profile == "TEST":
            writes_enabled = True
            banner = "TEST DATABASE - WRITES ENABLED"
        else:
            writes_enabled = (
                approval == DEMO_WRITE_APPROVAL_TOKEN
            )

            if writes_enabled:
                banner = "DEMO DATABASE - WRITE APPROVAL ACTIVE"
            else:
                banner = "DEMO DATABASE - READ ONLY"

        return cls(
            profile=profile,
            oracle_user=oracle_user,
            oracle_password=oracle_password,
            oracle_host=oracle_host,
            oracle_port=oracle_port,
            oracle_service=oracle_service,
            secret_key=secret_key,
            log_level=log_level,
            writes_enabled=writes_enabled,
            banner=banner,
        )
