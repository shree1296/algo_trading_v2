from __future__ import annotations

import threading
from typing import Any


def assert_service_registry_empty(registry: Any) -> None:
    assert registry is not None, "ServiceRegistry must be provided"
    assert registry.all() == {}, (
        f"Expected ServiceRegistry to be empty after shutdown, but found {registry.all()}"
    )


def assert_dependency_container_empty(container: Any) -> None:
    assert container is not None, "DependencyContainer must be provided"
    assert container.all() == {}, (
        f"Expected DependencyContainer to be empty after shutdown, but found {container.all()}"
    )


def assert_event_bus_clean(event_bus: Any, permitted_event_counts: dict[str, int] | None = None) -> None:
    assert event_bus is not None, "EventBus must be provided"

    permitted_event_counts = permitted_event_counts or {}
    current = {event_type: len(callbacks) for event_type, callbacks in event_bus.subscribers.items()}

    for event_type, callback_count in current.items():
        assert event_type in permitted_event_counts, (
            f"Unexpected EventBus subscription for {event_type}: {callback_count} callbacks"
        )
        assert callback_count == permitted_event_counts[event_type], (
            f"Expected {permitted_event_counts[event_type]} subscriber(s) for {event_type}, got {callback_count}"
        )

    for event_type, expected_count in permitted_event_counts.items():
        actual_count = len(event_bus.subscribers.get(event_type, []))
        assert actual_count == expected_count, (
            f"Expected {expected_count} subscriber(s) for {event_type}, got {actual_count}"
        )


def assert_thread_names_terminated(thread_names: set[str]) -> None:
    alive_names = {thread.name for thread in threading.enumerate()}
    for name in thread_names:
        assert name not in alive_names, f"Thread '{name}' should not be alive after cleanup"
