from __future__ import annotations

from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.layer15_governance.governance_registry import GovernanceRegistry


class GovernanceRuntime:
    """Subscribe Layer 15 governance to the model update event."""

    def __init__(self, bus: Any = None, registry: Any = None, manager: Any = None) -> None:
        self.bus = bus or event_bus
        self.registry = registry or GovernanceRegistry()
        self.manager = manager

    def initialize(self) -> None:
        self.bus.subscribe("MODEL_UPDATED_EVENT", self.manager.handle_model_updated)
        self.registry.register_all(
            self.manager,
            self.manager.approval_engine,
            self.manager.rollback_manager,
            self.manager.model_registry,
            self.manager.audit_tracker,
            self,
        )
