"""Database monitoring for Layer 0."""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from backend_v2.core.constants import PROJECT_ROOT, LayerStatus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class DatabaseMonitor:
    """Perform lightweight Layer 0 database health checks."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or (PROJECT_ROOT / "archive" / "backend_legacy" / "storage" / "predictions.db")
        self._last_health_status: dict[str, Any] | None = None

    def health_check(self) -> dict[str, Any]:
        return self.check_health()

    def check_health(self) -> dict[str, Any]:
        result = {"service": "database", "timestamp": datetime.utcnow().isoformat(), "status": LayerStatus.UNKNOWN.value}
        if not self.db_path.exists():
            result.update({"status": LayerStatus.FAIL.value, "error": "Database file missing"})
            self._last_health_status = result
            return result

        conn: sqlite3.Connection | None = None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute("PRAGMA quick_check")
            integrity = cur.fetchone()[0]
            if integrity != "ok":
                result.update({"status": LayerStatus.FAIL.value, "error": integrity})
                self._last_health_status = result
                return result
            result.update({"status": LayerStatus.READY.value, "path": str(self.db_path)})
            self._last_health_status = result
            return result
        except Exception as exc:  # pragma: no cover - defensive path
            logger.exception("Database health check failed")
            result.update({"status": LayerStatus.FAIL.value, "error": str(exc)})
            self._last_health_status = result
            return result
        finally:
            if conn is not None:
                conn.close()

    def validate(self) -> bool:
        return self.check_health().get("status") == LayerStatus.READY.value
