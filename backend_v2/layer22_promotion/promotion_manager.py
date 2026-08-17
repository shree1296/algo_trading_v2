from __future__ import annotations
import logging

from threading import RLock
from typing import Any

logger = logging.getLogger(__name__)
MODEL_PROMOTED_EVENT = "MODEL_PROMOTED_EVENT"
MODEL_ROLLBACK_EVENT = "MODEL_ROLLBACK_EVENT"
RESEARCH_COMPLETED_EVENT = "RESEARCH_COMPLETED_EVENT"


class PromotionManager:
    """Orchestrates validation, canary, activation and publishing of promotion events."""

    def __init__(self, repository, event_bus, engine, validator, canary) -> None:
        self._lock = RLock()
        self._repo = repository
        self._event_bus = event_bus
        self._engine = engine
        self._validator = validator
        self._canary = canary

    def handle_research_completed(self, event_payload: dict[str, Any]) -> None:
        candidate = event_payload.get("candidate")
        if not candidate:
            return
        # Persist raw event
        self._repo.save("PRODUCTION_EVENTS", {"event": RESEARCH_COMPLETED_EVENT, "payload": event_payload})
        # Run validation
        # require a minimal benchmark threshold for promotion (local policy)
        validation = self._validator.validate(candidate, threshold=0.5, required_schema={})
        self._repo.save("VALIDATION_RESULTS", {"model_id": candidate.get("model_id"), "result": validation})
        if not validation.get("ok"):
            # publish rejection as no-op (no external event besides logs)
            return
        # Run canary
        historical = event_payload.get("historical_dataset", [])
        canary_res = self._canary.run_replay(candidate, historical)
        active = self._repo.get_latest("ACTIVE_MODEL") or {"summary": {"samples": len(historical)}}
        compare = self._canary.compare_to_active(canary_res, active)
        self._repo.save("CANARY_RESULTS", {"model_id": candidate.get("model_id"), "canary": canary_res, "compare": compare})
        # Decision
        decision = self._engine.decide(candidate, validation, compare)
        if decision.get("approved"):
            # persist model
            self._repo.save("PRODUCTION_MODELS", candidate)
            activated = self._repo.activate_model(candidate.get("model_id"))
            self._repo.save("ACTIVE_MODEL", {"model_id": candidate.get("model_id"), "version_id": candidate.get("version_id"), "candidate": candidate})
            self._repo.save("PROMOTION_HISTORY", {"action": "promote", "model": candidate})
            self._repo.save("PRODUCTION_EVENTS", {"event": MODEL_PROMOTED_EVENT, "model_id": candidate.get("model_id")})
            # Publish thread-safe event for other local services (readonly)
            try:
                self._event_bus.publish_threadsafe(MODEL_PROMOTED_EVENT, {"model_id": candidate.get("model_id"), "version_id": candidate.get("version_id")})
            except Exception:
                logger.exception("P3-1: suppressed exception in promotion_manager.py:55 function=<module>")
        else:
            # Not approved, store decision
            self._repo.save("PROMOTION_HISTORY", {"action": "reject", "model": candidate, "decision": decision})

    def rollback(self, version_id: str) -> None:
        with self._lock:
            res = self._repo.rollback(version_id)
            if res:
                self._repo.save("PRODUCTION_EVENTS", {"event": MODEL_ROLLBACK_EVENT, "version_id": version_id})
                try:
                    self._event_bus.publish_threadsafe(MODEL_ROLLBACK_EVENT, {"version_id": version_id})
                except Exception:
                    logger.exception("P3-1: suppressed exception in promotion_manager.py:68 function=<module>")
