from __future__ import annotations

from threading import RLock
from typing import Any


class GovernanceManager:
    """Handle model lifecycle decisions and publish governance events."""

    def __init__(
        self,
        model_registry: Any,
        approval_engine: Any,
        rollback_manager: Any,
        audit_tracker: Any,
        event_bus: Any,
    ) -> None:
        self.model_registry = model_registry
        self.approval_engine = approval_engine
        self.rollback_manager = rollback_manager
        self.audit_tracker = audit_tracker
        self.event_bus = event_bus
        self._lock = RLock()

    def handle_model_updated(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return

        version = payload.get("version")
        if not version:
            return

        with self._lock:
            self.model_registry.register_model(version, payload)
            if self.approval_engine.is_approvable(payload):
                approved_model = self.model_registry.approve_model(version)
                self.audit_tracker.track_action("APPROVED", {"version": version, "payload": payload})
                self.event_bus.publish_threadsafe(
                    "MODEL_APPROVED_EVENT",
                    {
                        "version": version,
                        "active_model": self.model_registry.get_active_model(),
                        "timestamp": payload.get("timestamp"),
                    },
                )
            else:
                self.model_registry.reject_model(version)
                self.audit_tracker.track_action("REJECTED", {"version": version, "payload": payload})
                self.event_bus.publish_threadsafe(
                    "GOVERNANCE_AUDIT_EVENT",
                    {
                        "action": "REJECTED",
                        "version": version,
                        "reason": "thresholds_not_met",
                    },
                )

    def rollback_previous_version(self) -> dict[str, Any] | None:
        with self._lock:
            rollback_payload = self.rollback_manager.rollback_previous_version()
            if rollback_payload is None:
                return None

            self.audit_tracker.track_action("ROLLED_BACK", rollback_payload)
            self.event_bus.publish_threadsafe("MODEL_ROLLBACK_EVENT", rollback_payload)
            return rollback_payload

    def list_patterns(self) -> list[dict[str, Any]]:
        try:
            if self.model_registry is None:
                return []
            active_model = getattr(self.model_registry, "get_active_model", lambda: None)()
            if active_model is None:
                return []
            return [{"id": active_model.get("version") or "active", "weight": 1.0, "model": active_model}]
        except Exception:
            return []
