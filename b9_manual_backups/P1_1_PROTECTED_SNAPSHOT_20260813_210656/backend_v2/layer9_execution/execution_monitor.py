from __future__ import annotations

from typing import Any


class ExecutionMonitor:
    """Track execution lifecycle states and simple status transitions."""

    def __init__(self) -> None:
        self._states: dict[str, str] = {}

    def track(self, order_id: str | None, status: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        if order_id is not None:
            self._states[order_id] = status
        return {"order_id": order_id, "status": status, "metadata": metadata or {}}
