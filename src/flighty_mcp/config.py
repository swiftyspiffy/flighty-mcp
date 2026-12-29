"""Configuration without embedded app or account credentials."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from .errors import FlightyError
from .tool_groups import TOOL_GROUPS

API_BASE = "https://api.flightyapp.com"
WEBSOCKET_URL = "wss://websockets.flightyapp.com/ws"
MIN_SYNC_INTERVAL = 60.0

WRITES = "FLIGHTY_ALLOW_WRITES"
DESTRUCTIVE = "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES"
SOCIAL = "FLIGHTY_ALLOW_SOCIAL_WRITES"
ACCOUNT = "FLIGHTY_ALLOW_ACCOUNT_WRITES"
ACCOUNT_DELETION = "FLIGHTY_ALLOW_ACCOUNT_DELETION"
TELEMETRY = "FLIGHTY_ALLOW_TELEMETRY"

SCHEMA_VERSION = "4.12.7"
APP_CONTRACT = f"{SCHEMA_VERSION} (4929)"
USER_AGENT = f"Flighty {APP_CONTRACT} com.flightyapp.flighty"


def secret_env(name: str) -> str:
    """Read a secret from an environment variable or Docker-style *_FILE."""
    direct = os.environ.get(name, "").strip()
    filename = os.environ.get(name + "_FILE", "").strip()
    if direct and filename:
        raise FlightyError(f"Set only {name} or {name}_FILE, not both.")
    if filename:
        try:
            direct = Path(filename).read_text().strip()
        except (OSError, UnicodeError):
            raise FlightyError(f"Cannot read {name}_FILE.") from None
    if any(c in direct for c in "\r\n\0"):
        raise FlightyError(f"{name} must contain one credential, without line breaks.")
    return direct


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name, str(default)).strip().lower()
    if value not in {"true", "false", "1", "0"}:
        raise FlightyError(f"{name} must be true or false.")
    return value in {"true", "1"}


@dataclass(frozen=True)
class Settings:
    build_token: str = field(default="", repr=False)
    device_id: str = ""
    locale: str = "en_US"
    user_agent: str = USER_AGENT
    allow_writes: bool = True
    allow_account_deletion: bool = False
    allow_telemetry: bool = False
    timeout: float = 60.0
    cache_ttl: float = 120.0
    max_pages: int = 100
    max_response_bytes: int = 32 * 1024 * 1024
    max_cache_accounts: int = 8
    allow_destructive_writes: bool = False
    allow_social_writes: bool = False
    allow_account_writes: bool = False
    tool_groups: tuple[str, ...] = ("all",)

    def __post_init__(self) -> None:
        if self.tool_groups == ("all",):
            return
        if not self.tool_groups or any(group not in TOOL_GROUPS for group in self.tool_groups):
            raise FlightyError(
                "Invalid FLIGHTY_TOOL_GROUPS. Use 'all' alone or a comma-separated selection "
                f"from {', '.join(TOOL_GROUPS)}. Empty entries are invalid."
            )

    def write_flags(self) -> dict[str, bool]:
        """Only public permission settings, safe to include in MCP discovery."""
        return {
            WRITES: self.allow_writes,
            DESTRUCTIVE: self.allow_destructive_writes,
            SOCIAL: self.allow_social_writes,
            ACCOUNT: self.allow_account_writes,
            ACCOUNT_DELETION: self.allow_account_deletion,
            TELEMETRY: self.allow_telemetry,
        }

    def missing_flags(self, required: tuple[str, ...]) -> list[str]:
        flags = self.write_flags()
        return [name for name in required if not flags[name]]

    @classmethod
    def from_env(cls) -> Settings:
        groups = os.environ.get("FLIGHTY_TOOL_GROUPS", "all").split(",")
        try:
            settings = cls(
                tool_groups=tuple(dict.fromkeys(group.strip().lower() for group in groups)),
                build_token=secret_env("FLIGHTY_BUILD_TOKEN"),
                device_id=os.environ.get("FLIGHTY_DEVICE_ID", "").strip(),
                locale=os.environ.get("FLIGHTY_LOCALE", "en_US").strip(),
                user_agent=os.environ.get("FLIGHTY_USER_AGENT", USER_AGENT).strip(),
                allow_writes=env_bool(WRITES, default=True),
                allow_destructive_writes=env_bool(DESTRUCTIVE),
                allow_social_writes=env_bool(SOCIAL),
                allow_account_writes=env_bool(ACCOUNT),
                allow_account_deletion=env_bool(ACCOUNT_DELETION),
                allow_telemetry=env_bool(TELEMETRY),
                timeout=float(os.environ.get("FLIGHTY_TIMEOUT", "60")),
                cache_ttl=float(os.environ.get("FLIGHTY_CACHE_TTL", "120")),
                max_pages=int(os.environ.get("FLIGHTY_MAX_PAGES", "100")),
            )
        except ValueError:
            raise FlightyError("Invalid numeric FLIGHTY configuration.") from None
        if settings.timeout <= 0 or settings.cache_ttl < 0 or not 1 <= settings.max_pages <= 1000:
            raise FlightyError("Timeout/max-pages must be positive and cache TTL nonnegative.")
        if not settings.locale or not settings.user_agent:
            raise FlightyError("Locale and User-Agent must not be empty.")
        for value in (settings.device_id, settings.locale, settings.user_agent):
            if any(c in value for c in "\r\n\0"):
                raise FlightyError("Invalid Flighty request header configuration.")
        return settings
