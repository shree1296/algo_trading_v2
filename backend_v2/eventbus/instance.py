"""Module-level singleton for the Phase 1 Enterprise Event Bus.

This is the backward-compatible facade instance wired around the legacy
``backend_v2.core.event_bus.event_bus``. It is ADDITIVE: it does not replace
or modify the legacy bus. The legacy bus remains the primary delivery path for
existing subscribers; the enterprise facade adds versioned envelopes,
idempotency, ordering, contract validation, an event store, retry, DLQ, and
metrics for consumers that opt into the new API.

Ownership: Event Bus. No business logic lives here.
"""

from __future__ import annotations

from typing import Optional

from .bus import EnterpriseEventBus
from .event_contract_registry import EventContractRegistry


def _create_enterprise_bus(legacy_bus=None) -> EnterpriseEventBus:
    """Create the enterprise bus wrapping the legacy event bus singleton."""
    if legacy_bus is None:
        from backend_v2.core.event_bus import event_bus as _legacy

        legacy_bus = _legacy
    return EnterpriseEventBus(
        legacy_bus,
        producer="ENG.GOVERNANCE.EVENTBUS",
        enable_contract_validation=True,
    )


# Lazy singleton: created on first access so importing this module does not
# force importing the legacy runtime in a pure-governance context.
_enterprise_bus: Optional[EnterpriseEventBus] = None


def get_enterprise_bus() -> EnterpriseEventBus:
    """Return the process-wide enterprise event bus singleton."""
    global _enterprise_bus
    if _enterprise_bus is None:
        _enterprise_bus = _create_enterprise_bus()
    return _enterprise_bus


def reset_enterprise_bus() -> None:
    """Reset the singleton (used in tests to avoid cross-test contamination)."""
    global _enterprise_bus
    _enterprise_bus = None


def enterprise_contract_registry() -> EventContractRegistry:
    """Return the enterprise contract registry (governance EVENT_SCHEMA_REGISTRY)."""
    return get_enterprise_bus().contracts


__all__ = [
    "get_enterprise_bus",
    "reset_enterprise_bus",
    "enterprise_contract_registry",
]
