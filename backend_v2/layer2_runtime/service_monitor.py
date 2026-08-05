from __future__ import annotations

import time
from typing import Any


class ServiceMonitor:
    """Track runtime service health, heartbeats, and errors."""

    def __init__(self) -> None:
        self.services: dict[str, dict[str, Any]] = {}

    def register_service(self, name: str, status: str = "NOT_STARTED") -> None:
        self.services[name] = {
            "status": status,
            "uptime": 0.0,
            "last_heartbeat": None,
            "errors": [],
            "restart_count": 0,
            "created_at": time.time(),
        }

    def update_status(self, name: str, status: str) -> None:
        service = self.services.setdefault(name, {})
        service["status"] = status
        service["last_heartbeat"] = time.time()

    def record_heartbeat(self, name: str) -> None:
        service = self.services.setdefault(name, {})
        service["last_heartbeat"] = time.time()

    def record_error(self, name: str, error: Exception) -> None:
        service = self.services.setdefault(name, {})
        service.setdefault("errors", []).append({
            "timestamp": time.time(),
            "error": repr(error),
        })

    def record_restart(self, name: str) -> None:
        service = self.services.setdefault(name, {})
        service["restart_count"] = service.get("restart_count", 0) + 1

    def get_report(self) -> dict[str, Any]:
        return {name: dict(data) for name, data in self.services.items()}
