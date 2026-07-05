"""Application configuration.

Loads Binance API credentials and runtime settings from environment
variables (populated from a local .env file). Nothing here is ever
hardcoded — if credentials are missing, we fail loudly and early
rather than letting a request hit the API with empty keys.
"""

from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
import os

# Load variables from a .env file in the project root, if present.
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")


class ConfigError(Exception):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the trading bot."""

    api_key: str
    api_secret: str
    log_file: Path

    @classmethod
    def load(cls) -> "Settings":
        """Build Settings from environment variables.

        Raises:
            ConfigError: if BINANCE_API_KEY or BINANCE_API_SECRET are missing.
        """
        api_key = os.getenv("BINANCE_API_KEY", "").strip()
        api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

        if not api_key or not api_secret:
            raise ConfigError(
                "Missing BINANCE_API_KEY or BINANCE_API_SECRET. "
                "Copy .env.example to .env and fill in your testnet credentials."
            )

        log_dir = Path(__file__).resolve().parent.parent / "logs"
        log_dir.mkdir(exist_ok=True)

        return cls(api_key=api_key, api_secret=api_secret, log_file=log_dir / "trading.log")


settings = None  # populated lazily via get_settings() to avoid import-time crashes


def get_settings() -> Settings:
    """Return cached Settings, loading them on first access."""
    global settings
    if settings is None:
        settings = Settings.load()
    return settings
