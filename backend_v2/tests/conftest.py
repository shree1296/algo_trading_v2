"""Shared pytest fixtures for backend_v2 tests.

Resets singleton state between tests to prevent cross-test contamination
from ServiceRegistry, DependencyContainer, LifecycleManager bootstrap cache,
and EventBus subscribers.
"""

import sys
import os

# Ensure project root is on sys.path for direct python test execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.event_bus import event_bus
from backend_v2.layer1_market import (
    LIVE_QUOTES,
    websocket_manager,
)


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset all singleton registries and caches before each test.

    This ensures each test starts with a clean state regardless of
    what previous tests registered, preventing cross-test contamination.

    Registries cleared:
    - ServiceRegistry._shared_services
    - DependencyContainer._shared_instances
    - LifecycleManager._bootstrapped flag
    - EventBus subscribers
    - LIVE_QUOTES dict
    """
    # Reset registries
    ServiceRegistry().clear()
    DependencyContainer().clear()

    # Reset lifecycle bootstrap cache so bootstrap() runs fresh
    LifecycleManager._bootstrapped = False
    LifecycleManager._bootstrap_result = None
    LifecycleManager._bootstrap = None

    # Clear EventBus subscribers to prevent handler fanout
    event_bus.clear()

    # Clear the global LIVE_QUOTES dict
    LIVE_QUOTES.clear()

    # Reset websocket_manager to INITIALIZING state (it's a module singleton)
    websocket_manager._set_connection_state(
        type(websocket_manager._connection_state).INITIALIZING
    )
    websocket_manager.running = False
    websocket_manager._retry_count = 0
    websocket_manager._ticks_received = 0
    websocket_manager._reconnect_count = 0
    websocket_manager.subscriptions.clear()
    websocket_manager._buffered_subscriptions.clear()
    websocket_manager._last_error = None

    yield

    # Teardown: ensure clean state after test too
    ServiceRegistry().clear()
    DependencyContainer().clear()
    LifecycleManager._bootstrapped = False
    LifecycleManager._bootstrap_result = None
    LifecycleManager._bootstrap = None
    event_bus.clear()
    LIVE_QUOTES.clear()

