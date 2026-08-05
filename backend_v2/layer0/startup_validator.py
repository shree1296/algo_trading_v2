"""Startup infrastructure validation for Layer 0."""

import importlib.util
import tempfile
from pathlib import Path
from typing import Any

from backend_v2.core.constants import PROJECT_ROOT, LayerStatus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class StartupValidator:
    """Validate the presence of required directories, files, and runtime modules."""

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = project_root or PROJECT_ROOT

    def check(self) -> dict[str, Any]:
        try:
            directory_policy = {
                "archive_backend_legacy": False,
                "backend/storage": False,
                "backend/models": False,
                "backend/logs": True,
                "backend/config": False,
                "backend/broker": False,
                "backend/data": False,
                "backend/learning": False,
                "backend/cache": True,
                "backend/reports": True,
                "backend/snapshots": True,
            }
            required_files = [
                ".env",
                "backend/main.py",
                "backend/config/settings.py",
                "backend/config/startup.json",
                "backend/broker/zerodha/kite_client.py",
                "backend/data/websocket_manager.py",
                "backend/event_bus.py",
                "backend/storage/prediction_db.py",
                "requirements.txt",
                "pipeline.md",
            ]
            required_modules = {
                "fastapi": "fastapi",
                "uvicorn": "uvicorn",
                "kiteconnect": "kiteconnect",
                "python-dotenv": "dotenv",
                "pandas": "pandas",
            }

            created_directories: list[str] = []
            for relative_path, create_if_missing in directory_policy.items():
                path = self.project_root / relative_path
                if path.exists():
                    continue
                if create_if_missing:
                    path.mkdir(parents=True, exist_ok=True)
                    created_directories.append(relative_path)
                else:
                    raise FileNotFoundError(f"Missing required directory: {relative_path}")

            missing_files = [path for path in required_files if not (self.project_root / path).exists()]
            missing_modules = [name for name, module_name in required_modules.items() if importlib.util.find_spec(module_name) is None]
            if missing_files or missing_modules:
                raise RuntimeError(f"missing_files={missing_files}, missing_modules={missing_modules}")

            return {
                "service": "startup",
                "status": LayerStatus.READY.value,
                "created_directories": created_directories,
                "required_files": required_files,
                "dependencies": sorted(required_modules),
            }
        except Exception as exc:  # pragma: no cover - defensive path
            logger.exception("Startup validation failed")
            return {"service": "startup", "status": LayerStatus.FAIL.value, "error": str(exc)}
