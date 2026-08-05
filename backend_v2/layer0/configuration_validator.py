"""Configuration validation for Layer 0."""

import json
import os
from pathlib import Path
from typing import Any

from backend_v2.config import settings
from backend_v2.core.constants import PROJECT_ROOT, LayerStatus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class ConfigurationValidator:
    """Validate runtime configuration and environment variables."""

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = project_root or PROJECT_ROOT

    def check(self) -> dict[str, Any]:
        try:
            env_file = self.project_root / ".env"
            config_path = self.project_root / "archive" / "backend_legacy" / "config" / "startup.json"
            if not env_file.exists():
                raise FileNotFoundError(".env file missing")
            if not config_path.exists():
                raise FileNotFoundError("backend/config/startup.json missing")

            with config_path.open("r", encoding="utf-8") as handle:
                config_data = json.load(handle)

            critical_env = ("KITE_API_KEY", "KITE_API_SECRET")
            optional_env = ("KITE_USER_ID", "KITE_PASSWORD", "KITE_TOTP")
            missing_critical = [name for name in critical_env if not getattr(settings, name, None)]
            missing_optional = [name for name in optional_env if not getattr(settings, name, None)]

            if missing_critical:
                raise RuntimeError(f"Missing critical environment variables: {missing_critical}")

            status = LayerStatus.READY.value
            if missing_optional:
                status = LayerStatus.DEGRADED.value

            return {
                "service": "configuration",
                "status": status,
                "env_file": str(env_file),
                "config_file": str(config_path),
                "runtime_config": config_data.get("runtime", {}),
                "critical_env": {name: True for name in critical_env},
                "optional_env_missing": list(missing_optional),
            }
        except Exception as exc:  # pragma: no cover - defensive path
            logger.exception("Configuration validation failed")
            return {"service": "configuration", "status": LayerStatus.FAIL.value, "error": str(exc)}
