from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry

from backend_v2.services.market_intelligence_service import MarketIntelligenceService
from backend_v2.services.replay_runtime import (
    DatasetRegistry,
    HistoricalReplayRuntime,
    ReplayClock,
    ReplayMarketFeed,
)


def test_replay_runtime_registers_in_lifecycle_and_container():
    lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())

    runtime = lifecycle.initialize_replay_runtime()

    assert runtime is not None
    assert lifecycle.service_registry.get("replay_clock") is not None
    assert lifecycle.service_registry.get("replay_market_feed") is not None
    assert lifecycle.service_registry.get("dataset_registry") is not None
    assert lifecycle.service_registry.get("historical_replay_runtime") is runtime
    assert lifecycle.dependency_container.resolve("historical_replay_runtime") is runtime


def test_replay_clock_and_market_feed_are_deterministic():
    event_bus.clear()
    registry = DatasetRegistry()
    registry.register_dataset(
        "NIFTY",
        "v1",
        [
            {"timestamp": "2024-06-03T09:15:00", "price": 100.0, "volume": 1200},
            {"timestamp": "2024-06-03T09:16:00", "price": 101.0, "volume": 1250},
            {"timestamp": "2024-06-03T09:17:00", "price": 102.0, "volume": 1300},
        ],
    )

    clock = ReplayClock()
    feed = ReplayMarketFeed(replay_clock=clock, dataset_registry=registry)
    runtime = HistoricalReplayRuntime(replay_clock=clock, replay_market_feed=feed, dataset_registry=registry)

    emitted = []
    event_bus.subscribe("TICK_UPDATE_EVENT", lambda payload: emitted.append(payload))

    runtime.start(run_id="rt_001", dataset_id="NIFTY", dataset_version="v1")
    runtime.next_tick()
    runtime.next_tick()

    assert len(emitted) >= 2
    assert emitted[0]["timestamp"] == "2024-06-03T09:15:00"
    assert emitted[1]["timestamp"] == "2024-06-03T09:16:00"
    assert runtime.get_state()["status"] == "running"


def test_dataset_registry_resolves_latest_version_when_requested():
    registry = DatasetRegistry()
    registry.register_dataset("BANKNIFTY", "v1", [{"timestamp": "2024-06-03T09:15:00", "price": 200.0}])
    registry.register_dataset("BANKNIFTY", "v2", [{"timestamp": "2024-06-03T09:16:00", "price": 205.0}])

    resolved = registry.resolve_dataset("BANKNIFTY", version="v2")
    latest = registry.resolve_dataset("BANKNIFTY")

    assert resolved["version"] == "v2"
    assert latest["version"] == "v2"
    assert resolved["rows"][0]["price"] == 205.0


def test_market_intelligence_service_accepts_keyword_payloads():
    service = MarketIntelligenceService(bus=event_bus)
    service.start()

    try:
        event_bus.publish_sync("TICK_UPDATE_EVENT", symbol="NIFTY", price=100.0, volume=1200)
        assert service._events_seen >= 1
    finally:
        service.stop()
