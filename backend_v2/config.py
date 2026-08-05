"""Configuration helpers for backend_v2."""

import importlib
import os
from pathlib import Path

try:
    dotenv_module = importlib.import_module("dotenv")
    load_dotenv = dotenv_module.load_dotenv
except ImportError:  # pragma: no cover - optional dependency
    load_dotenv = lambda *args, **kwargs: None


def load_environment() -> None:
    """Load environment variables from the project root .env file when available."""
    root_dir = Path(__file__).resolve().parent.parent
    env_path = root_dir / ".env"
    if env_path.exists():
        loaded = load_dotenv(dotenv_path=env_path)
        if not loaded:
            _load_env_file(env_path)
    else:
        load_dotenv()


def _load_env_file(path: Path) -> None:
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_environment()


class Settings:
    """Application settings mirrored from the legacy backend config module."""

    KITE_API_KEY = os.getenv("KITE_API_KEY")
    KITE_API_SECRET = os.getenv("KITE_API_SECRET")
    KITE_USER_ID = os.getenv("KITE_USER_ID")
    KITE_PASSWORD = os.getenv("KITE_PASSWORD")
    KITE_TOTP = os.getenv("KITE_TOTP")

    @property
    def MARKET_MODE(self) -> str:
        value = os.getenv("MARKET_MODE", "LIVE").strip().upper()
        if value not in {"LIVE", "MOCK"}:
            print(f"⚠️ WARNING: MARKET_MODE={value} is invalid. Falling back to LIVE.")
            return "LIVE"
        return value


    @property
    def RUNTIME_MODE(self) -> str:
        value = os.getenv("RUNTIME_MODE", "LIVE_TRADING").strip().upper()
        valid = {"LIVE_TRADING", "POST_MARKET", "RESEARCH", "BACKTEST", "MAINTENANCE"}
        if value not in valid:
            print(f"WARNING: RUNTIME_MODE={value} is invalid. Falling back to LIVE_TRADING.")
            return "LIVE_TRADING"
        return value

    if KITE_API_KEY is None:
        print("⚠️ WARNING: KITE_API_KEY is None. WebSocket connection will fail.")

    if KITE_API_SECRET is None:
        print("⚠️ WARNING: KITE_API_SECRET is None. Authentication will fail.")


settings = Settings()

__all__ = ["Settings", "settings", "load_environment"]
