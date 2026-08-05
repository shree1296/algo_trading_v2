from __future__ import annotations

from datetime import datetime
from typing import Any


class RollbackManager:
    """Restore the previous approved model version."""

    def __init__(self, model_registry: Any, audit_tracker: Any, repository: Any) -> None:
        self.model_registry = model_registry
        self.audit_tracker = audit_tracker
        self.repository = repository

    def rollback_previous_version(self) -> dict[str, Any] | None:
        previous = self.model_registry.get_previous_approved_version()
        if previous is None:
            return None

        current = self.model_registry.get_active_model()
        restored = self.model_registry.rollback_to_version(previous["version"])
        if restored is None:
            return None

        rollback_record = {
            "action": "ROLLED_BACK",
            "from_version": current.get("version") if current else None,
            "to_version": previous["version"],
            "timestamp": datetime.utcnow().isoformat(),
        }
        self.repository.save("AI_MODEL_ROLLBACKS", rollback_record)
        self.audit_tracker.track_action("ROLLED_BACK", rollback_record)
        return rollback_record
