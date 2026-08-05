from __future__ import annotations

from datetime import datetime
from typing import Any


class AuditTracker:
    """Record every governance action for traceability."""

    def __init__(self, repository: Any) -> None:
        self.repository = repository

    def track_action(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        audit_entry = {
            "action": action,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self.repository.save("AI_GOVERNANCE_AUDIT", audit_entry)
        return audit_entry
