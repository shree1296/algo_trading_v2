"""EventBus Validator — validates EventBus publisher→event→subscriber flows.

Automatically verifies:
  publisher → event → subscriber → received → processed → published next

Produces statuses:
  PASS, FAIL, MISSING SUBSCRIBER, MISSING PUBLISHER,
  DUPLICATE SUBSCRIBER, ORPHAN EVENT

Does NOT modify any production logic, services, or EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer

from .validation_models import (
    EventBusValidationResult,
    EventBusValidationStatus,
    RuntimeContext,
    LAYER_DEFINITIONS,
)

logger = logging.getLogger(__name__)


class EventBusValidator:
    """Validates EventBus event flows.

    For each canonical event type, checks:
      - Publisher exists (some layer is expected to publish it)
      - Subscriber exists (at least one callback registered)
      - No duplicate subscribers (same callback registered twice)
      - No orphan events (event published but no subscriber)
      - Event flow continuity (subscriber → published next)

    Supports two modes:
      - LIVE: uses RuntimeContext with live EventBus reference
      - OFFLINE: creates new EventBus singleton (empty when run standalone)
    """

    # Map of event types to their expected publisher layer
    EVENT_PUBLISHER_MAP: dict[str, str] = {}
    # Map of event types to their expected subscriber layers
    EVENT_SUBSCRIBER_MAP: dict[str, list[str]] = {}

    @classmethod
    def _build_event_maps(cls) -> None:
        """Build canonical event→publisher and event→subscriber maps from layer definitions."""
        if cls.EVENT_PUBLISHER_MAP:
            return  # Already built

        for layer_def in LAYER_DEFINITIONS:
            layer_name = layer_def["name"]
            for event in layer_def.get("events_published", []):
                if event not in cls.EVENT_PUBLISHER_MAP:
                    cls.EVENT_PUBLISHER_MAP[event] = layer_name
            for event in layer_def.get("events_subscribed", []):
                if event not in cls.EVENT_SUBSCRIBER_MAP:
                    cls.EVENT_SUBSCRIBER_MAP[event] = []
                if layer_name not in cls.EVENT_SUBSCRIBER_MAP[event]:
                    cls.EVENT_SUBSCRIBER_MAP[event].append(layer_name)

    def __init__(self, runtime_context: RuntimeContext | None = None) -> None:
        self._runtime_context = runtime_context
        self._build_event_maps()

    def _get_eventbus(self) -> Any:
        """Get the EventBus instance (live or module-level)."""
        if self._runtime_context and self._runtime_context.is_live and self._runtime_context.event_bus is not None:
            return self._runtime_context.event_bus
        return event_bus

    def _get_subscribers(self) -> dict[str, list[Any]]:
        """Get current EventBus subscriber map."""
        bus = self._get_eventbus()
        subscribers = getattr(bus, "subscribers", {})
        if callable(subscribers):
            try:
                subscribers = subscribers()
            except Exception:
                return {}
        return dict(subscribers) if subscribers else {}

    def _get_callback_identities(self, callbacks: list[Any]) -> list[tuple[str, int]]:
        """Get unique identities (name, id) for each callback."""
        identities: list[tuple[str, int]] = []
        for cb in callbacks:
            cb_name = getattr(cb, "__name__", repr(cb))
            cb_id = id(cb)
            identities.append((cb_name, cb_id))
        return identities

    def _detect_duplicates(
        self, callbacks: list[Any]
    ) -> list[str]:
        """Detect duplicate callback registrations."""
        seen_ids: set[int] = set()
        duplicates: list[str] = []
        for cb in callbacks:
            cb_id = id(cb)
            if cb_id in seen_ids:
                cb_name = getattr(cb, "__name__", repr(cb))
                duplicates.append(cb_name)
            seen_ids.add(cb_id)
        return duplicates

    def _infer_publisher_layer(self, event_type: str) -> str | None:
        """Infer which layer is expected to publish this event."""
        return self.EVENT_PUBLISHER_MAP.get(event_type)

    def _infer_subscriber_layers(
        self, event_type: str
    ) -> list[str]:
        """Infer which layers are expected to subscribe to this event."""
        return self.EVENT_SUBSCRIBER_MAP.get(event_type, [])

    def validate_event(self, event_type: str) -> EventBusValidationResult:
        """Validate a single EventBus event flow.

        Args:
            event_type: The event type string (e.g. "SIGNAL_GENERATED_EVENT").

        Returns:
            EventBusValidationResult with status and diagnostics.
        """
        bus = self._get_eventbus()
        subscribers = self._get_subscribers()
        callbacks = subscribers.get(event_type, [])
        callback_count = len(callbacks)

        # Determine expected publisher and subscribers
        publisher_layer = self._infer_publisher_layer(event_type)
        expected_subscriber_layers = self._infer_subscriber_layers(event_type)

        result = EventBusValidationResult(
            event_type=event_type,
            publisher_layer=publisher_layer,
            subscriber_count=callback_count,
            subscriber_layers=[],  # Will be filled if we can determine
        )

        # Check for orphan events (no subscribers)
        if callback_count == 0 and expected_subscriber_layers:
            result.status = EventBusValidationStatus.ORPHAN_EVENT
            result.errors.append(
                f"Event '{event_type}' has no subscribers but is expected by: "
                f"{', '.join(expected_subscriber_layers)}"
            )
            return result

        if callback_count == 0 and publisher_layer:
            result.status = EventBusValidationStatus.ORPHAN_EVENT
            result.errors.append(
                f"Event '{event_type}' is published by {publisher_layer} "
                f"but has no subscribers"
            )
            return result

        if callback_count == 0:
            result.status = EventBusValidationStatus.ORPHAN_EVENT
            result.errors.append(f"Event '{event_type}' has no subscribers")
            return result

        # Check for missing publisher (event exists but no layer claims it)
        if publisher_layer is None:
            result.status = EventBusValidationStatus.MISSING_PUBLISHER
            result.warnings.append(
                f"Event '{event_type}' has {callback_count} subscriber(s) "
                f"but no known publisher layer"
            )

        # Check for missing subscribers
        if expected_subscriber_layers and callback_count < len(expected_subscriber_layers):
            result.status = EventBusValidationStatus.MISSING_SUBSCRIBER
            result.errors.append(
                f"Event '{event_type}' has {callback_count} subscriber(s) "
                f"but expected {len(expected_subscriber_layers)}: "
                f"{', '.join(expected_subscriber_layers)}"
            )

        # Check for duplicate subscribers
        duplicates = self._detect_duplicates(callbacks)
        if duplicates:
            result.status = EventBusValidationStatus.DUPLICATE_SUBSCRIBER
            result.warnings.append(
                f"Event '{event_type}' has duplicate subscribers: "
                f"{', '.join(duplicates)}"
            )

        # Try to identify subscriber layers from callback metadata
        result.subscriber_layers = list(expected_subscriber_layers)

        # Determine continuity (does this event lead to downstream events?)
        # Check if this event's subscribers are known publishers of other events
        downstream_events: list[str] = []
        for sub_layer in expected_subscriber_layers:
            for layer_def in LAYER_DEFINITIONS:
                if layer_def["name"] == sub_layer:
                    downstream_events.extend(layer_def.get("events_published", []))
        result.published_next = list(set(downstream_events))

        # If no issues found, mark as PASS
        if result.status == EventBusValidationStatus.PASS:
            # Check if this event is known to be published by a layer
            if publisher_layer is not None and expected_subscriber_layers:
                result.status = EventBusValidationStatus.PASS
            else:
                result.status = EventBusValidationStatus.PASS

        # Mark as received/processed for observability
        health = getattr(bus, "health_check", None)
        if callable(health):
            try:
                health_data = health()
                if isinstance(health_data, dict):
                    processed = health_data.get("processed_events", 0)
                    dropped = health_data.get("dropped_events", 0)
                    last_published = health_data.get("last_published_event")
                    result.received = last_published == event_type or processed > 0
                    result.processed = processed > 0
            except Exception:
                logger.exception("P3-1: suppressed exception in event_validator.py:227 function=<module>")

        return result

    def validate_all(self) -> list[EventBusValidationResult]:
        """Validate all known EventBus event flows.

        Validates:
          - All events defined in LAYER_DEFINITIONS
          - All events currently registered in EventBus subscribers

        Returns:
            List of EventBusValidationResult for each event.
        """
        # Collect all known event types from layer definitions
        known_events: set[str] = set()
        for layer_def in LAYER_DEFINITIONS:
            known_events.update(layer_def.get("events_published", []))
            known_events.update(layer_def.get("events_subscribed", []))

        # Also include events currently registered in EventBus
        subscribers = self._get_subscribers()
        known_events.update(subscribers.keys())

        results: list[EventBusValidationResult] = []
        for event_type in sorted(known_events):
            try:
                result = self.validate_event(event_type)
                results.append(result)
                logger.info(
                    "Event '%s': %s (%d subscribers)",
                    event_type,
                    result.status.value,
                    result.subscriber_count,
                )
            except Exception as exc:
                logger.exception(
                    "Failed to validate event '%s': %s",
                    event_type,
                    exc,
                )
                results.append(EventBusValidationResult(
                    event_type=event_type,
                    publisher_layer=None,
                    subscriber_count=0,
                    status=EventBusValidationStatus.FAIL,
                    errors=[str(exc)],
                ))
        return results

    @property
    def mode(self) -> str:
        """Return the runtime mode: 'LIVE' or 'OFFLINE'."""
        if self._runtime_context and self._runtime_context.is_live:
            return "LIVE"
        return "OFFLINE"
