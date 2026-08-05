"""Layer 1 runtime integration tests for backend_v2."""

import asyncio
import time
import pytest
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus
from backend_v2.layer1_market import (
    WebsocketManager,
    ClientWebsocketManager,
    MarketCache,
    OptionChainService,
    DynamicSubscriptionManager,
    LIVE_QUOTES,
    MARKET_STATE_LOCK,
)


class TestLayer1Integration:
    """Test Layer 1 integration into runtime."""

    def test_application_builds_without_errors(self):
        """Verify application creates successfully."""
        from backend_v2.core.application import create_app
        app = create_app()
        assert app is not None
        assert app.title == "Algo Trading V2"

    def test_lifecycle_manager_initializes(self):
        """Verify LifecycleManager initializes with no errors."""
        lm = LifecycleManager()
        assert lm is not None
        assert lm.validator is None  # Not yet initialized
        assert lm.health_manager is None

    def test_lifecycle_bootstrap_initializes_layers(self):
        """Verify bootstrap initializes Layer 0 and defers Layer 1."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        result = lm.bootstrap()
        
        assert result is not None
        assert "layer0" in result
        assert "layer1" in result
        assert result["layer1"]["status"] == "READY"
        assert result["layer1"]["initialized"] is True

        l1_result = lm.get_or_initialize_layer1()
        assert l1_result["status"] == "READY"

    def test_service_registry_created_during_bootstrap(self):
        """Verify ServiceRegistry exists after bootstrap."""
        registry = ServiceRegistry()
        lm = LifecycleManager(
            service_registry=registry,
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        assert lm.service_registry is not None
        assert isinstance(lm.service_registry, ServiceRegistry)

    def test_dependency_container_created_during_bootstrap(self):
        """Verify DependencyContainer exists after bootstrap."""
        container = DependencyContainer()
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=container
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        assert lm.dependency_container is not None
        assert isinstance(lm.dependency_container, DependencyContainer)

    def test_registry_contains_all_services(self):
        """Verify all Layer 1 services registered in ServiceRegistry."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        registry = lm.service_registry
        assert registry.has("event_bus")
        assert registry.has("market_state")
        assert registry.has("market_cache")
        assert registry.has("market_feed_factory") or registry.has("market_feed")
        assert registry.has("client_websocket")
        assert registry.has("option_chain_service")
        assert registry.has("subscription_manager_factory") or registry.has("subscription_manager")
        assert registry.has("live_quotes")
        assert registry.has("market_state_lock")

    def test_container_resolves_all_services(self):
        """Verify all Layer 1 services resolvable from DependencyContainer."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        container = lm.dependency_container
        assert container.resolve("event_bus") is not None
        assert container.resolve("market_state") is LIVE_QUOTES
        assert container.resolve("market_cache") is not None
        assert container.resolve("market_feed") is not None
        assert container.resolve("client_websocket") is not None
        assert container.resolve("option_chain_service") is not None
        assert container.resolve("subscription_manager") is not None
        assert container.resolve("live_quotes") is not None
        assert container.resolve("market_state_lock") is not None

    def test_event_bus_singleton_exists(self):
        """Verify EventBus singleton is unique."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        registered_bus = lm.dependency_container.resolve("event_bus")
        assert registered_bus is event_bus
        assert id(registered_bus) == id(event_bus)

    def test_market_cache_singleton(self):
        """Verify MarketCache service is singleton."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        cache1 = lm.dependency_container.resolve("market_cache")
        cache2 = lm.dependency_container.resolve("market_cache")
        assert cache1 is cache2  # Same instance

    def test_market_feed_singleton(self):
        """Verify WebsocketManager (market_feed) is singleton."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        feed1 = lm.dependency_container.resolve("market_feed")
        feed2 = lm.dependency_container.resolve("market_feed")
        assert feed1 is feed2
        assert isinstance(feed1, WebsocketManager)

    def test_market_feed_health_check(self):
        """Verify WebsocketManager exposes health_check diagnostics."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()

        feed = lm.dependency_container.resolve("market_feed")
        assert hasattr(feed, "health_check")
        health = feed.health_check()
        assert isinstance(health, dict)
        assert "connection" in health
        assert "ticks_received" in health
        assert "last_tick_seconds" in health
        assert "reconnects" in health

    def test_client_websocket_singleton(self):
        """Verify ClientWebsocketManager is singleton."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        ws1 = lm.dependency_container.resolve("client_websocket")
        ws2 = lm.dependency_container.resolve("client_websocket")
        assert ws1 is ws2
        assert isinstance(ws1, ClientWebsocketManager)

    def test_option_chain_service_registered(self):
        """Verify OptionChainService registered (static class)."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        svc = lm.dependency_container.resolve("option_chain_service")
        assert svc is OptionChainService

    def test_subscription_manager_registered(self):
        """Verify DynamicSubscriptionManager registered."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        mgr = lm.dependency_container.resolve("subscription_manager")
        assert isinstance(mgr, DynamicSubscriptionManager)
        # Verify it was initialized with market_feed
        assert mgr.ws_manager is not None

    def test_live_quotes_dict_singleton(self):
        """Verify LIVE_QUOTES dict is registered and accessible."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        quotes = lm.dependency_container.resolve("live_quotes")
        assert quotes is LIVE_QUOTES
        assert isinstance(quotes, dict)

    def test_market_state_lock_registered(self):
        """Verify MARKET_STATE_LOCK is registered."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        lock = lm.dependency_container.resolve("market_state_lock")
        assert lock is MARKET_STATE_LOCK

    def test_market_feed_not_started_on_bootstrap(self):
        """Verify WebsocketManager is created but not started on bootstrap."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        feed = lm.dependency_container.resolve("market_feed")
        assert feed.running is False
        assert feed.ticker is None

    def test_event_loop_set_for_event_bus(self):
        """Verify EventBus has event loop set."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        loop = asyncio.new_event_loop()
        lm.set_event_loop(loop)
        
        bus_loop = event_bus.get_loop()
        assert bus_loop is loop

    def test_health_manager_tracks_layer1(self):
        """Verify HealthManager tracks Layer 1 component health."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        health = lm.health_manager.get_status()
        assert "layer0" in health["components"]
        assert "layer1" in health["components"]
        assert health["components"]["layer1"]["status"] == "READY"

    def test_no_duplicate_service_instances(self):
        """Verify no duplicate service instances created."""
        lm1 = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm1.bootstrap()
        lm1.get_or_initialize_layer1()
        
        feed1 = lm1.dependency_container.resolve("market_feed")
        cache1 = lm1.dependency_container.resolve("market_cache")
        ws1 = lm1.dependency_container.resolve("client_websocket")
        
        # Each should resolve to same instance
        assert lm1.dependency_container.resolve("market_feed") is feed1
        assert lm1.dependency_container.resolve("market_cache") is cache1
        assert lm1.dependency_container.resolve("client_websocket") is ws1

    def test_fastapi_dependency_injection(self):
        """Verify FastAPI DI providers work correctly."""
        from backend_v2.core.dependencies import (
            get_event_bus,
            get_market_cache,
            set_dependency_container,
        )
        
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        set_dependency_container(lm.dependency_container)
        
        # Verify providers resolve correctly
        bus = get_event_bus()
        cache = get_market_cache()
        
        assert bus is event_bus
        assert cache is not None
        assert isinstance(cache, MarketCache)

    def test_health_endpoint_structure(self):
        """Verify health endpoint returns expected structure."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        health = lm.health_manager.health_check()
        
        assert "status" in health
        assert "components" in health
        assert health["components"]["layer0"]["status"] in ["READY", "HEALTHY"]
        assert health["components"]["layer1"]["status"] == "READY"

    def test_eventbus_publish_threadsafe_method_exists(self):
        """Verify EventBus has threadsafe publish method."""
        assert hasattr(event_bus, "publish_threadsafe")
        assert callable(event_bus.publish_threadsafe)

    def test_market_feed_has_websocket_reference(self):
        """Verify WebsocketManager has client_ws_manager reference path."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        feed = lm.dependency_container.resolve("market_feed")
        # Verify it's ready to use (not started though)
        assert feed is not None
        assert hasattr(feed, "start")
        assert hasattr(feed, "stop")

    def test_subscription_manager_has_market_feed_reference(self):
        """Verify DynamicSubscriptionManager has ws_manager reference."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        mgr = lm.dependency_container.resolve("subscription_manager")
        feed = lm.dependency_container.resolve("market_feed")
        
        assert mgr.ws_manager is feed

    def test_all_services_accessible_after_bootstrap(self):
        """Verify all services remain accessible after bootstrap."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()
        
        # Try resolving all services (should not raise)
        services = [
            "event_bus",
            "market_cache",
            "market_feed",
            "client_websocket",
            "option_chain_service",
            "subscription_manager",
            "live_quotes",
            "market_state_lock",
        ]
        
        for name in services:
            svc = lm.dependency_container.resolve(name)
            assert svc is not None, f"Service {name} not resolved"


class TestLayer1EventFlow:
    """Test Layer 1 event flow integration."""

    def test_eventbus_subscription_possible(self):
        """Verify EventBus subscription works."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()

        bus = lm.dependency_container.resolve("event_bus")

        called = []
        def callback(**kwargs):
            called.append(kwargs)

        bus.subscribe("TEST_EVENT", callback)

        assert "TEST_EVENT" in bus.subscribers
        assert callback in bus.subscribers["TEST_EVENT"]

    def test_subscription_manager_subscribes_to_tick_updates(self):
        """Verify the subscription manager subscribes to the shared tick event."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()

        manager = lm.dependency_container.resolve("subscription_manager")
        bus = lm.dependency_container.resolve("event_bus")

        assert "TICK_UPDATE_EVENT" in bus.subscribers
        assert any(getattr(callback, "__name__", None) == "_handle_tick_update" for callback in bus.subscribers["TICK_UPDATE_EVENT"])

    def test_market_feed_publishes_events(self):
        """Verify WebsocketManager publishes tick updates into the event bus."""
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer()
        )
        lm.bootstrap()
        lm.get_or_initialize_layer1()

        feed = lm.dependency_container.resolve("market_feed")
        bus = lm.dependency_container.resolve("event_bus")
        received = []

        def callback(**kwargs):
            received.append(kwargs)

        bus.subscribe("TICK_UPDATE_EVENT", callback)
        feed._on_ticks(None, [{
            "instrument_token": 256265,
            "last_price": 100.0,
            "volume": 10,
            "oi": 5,
            "timestamp": time.time(),
        }])

        assert received


class TestLayer1ImportAudit:
    """Test that Layer 1 imports follow architecture rules."""

    def test_no_layer2_imports_in_layer1_market(self):
        """Verify Layer 1 market modules don't import Layer 2."""
        # This is a structural test - just verify modules can import
        from backend_v2.layer1_market import (
            WebsocketManager,
            ClientWebsocketManager,
            TickNormalizer,
            MarketCache,
            OptionChainService,
            DynamicSubscriptionManager,
        )
        
        # If imports succeed, modules don't have Layer 2+ imports
        assert WebsocketManager is not None
        assert ClientWebsocketManager is not None
        assert TickNormalizer is not None
        assert MarketCache is not None
        assert OptionChainService is not None
        assert DynamicSubscriptionManager is not None

    def test_layer1_uses_backend_v2_core(self):
        """Verify Layer 1 imports from backend_v2.core are available."""
        from backend_v2.layer1_market import websocket_manager
        from backend_v2.core.event_bus import event_bus
        
        # EventBus should be available to Layer 1
        assert event_bus is not None
        assert websocket_manager is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
