from __future__ import annotations

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer17_strategy.strategy_registry import StrategyRegistry
from backend_v2.layer17_strategy.strategy_sandbox_runtime import StrategySandboxRuntime
from backend_v2.services.replay_runtime import DatasetRegistry, HistoricalReplayRuntime, ReplayClock, ReplayMarketFeed


def test_strategy_registry_supports_versioned_registration_and_loading():
    registry = StrategyRegistry()

    def alpha(event, sandbox=None):
        return {"action": "BUY", "symbol": event.get("symbol")}

    def beta(event, sandbox=None):
        return {"action": "SELL", "symbol": event.get("symbol")}

    registry.register_strategy("momentum", version="v1", handler=alpha, metadata={"owner": "team-a"})
    registry.register_strategy("momentum", version="v2", handler=beta, metadata={"owner": "team-b"})

    latest = registry.load_strategy("momentum")
    specific = registry.load_strategy("momentum", version="v1")

    assert latest["version"] == "v2"
    assert specific["version"] == "v1"
    assert latest["handler"] is beta


def test_strategy_sandbox_runtime_isolates_state_and_contains_failures():
    event_bus.clear()
    registry = StrategyRegistry()

    def stateful_strategy(event, sandbox=None):
        sandbox.state["calls"] = sandbox.state.get("calls", 0) + 1
        return {"action": "BUY", "calls": sandbox.state["calls"]}

    def timeout_strategy(event, sandbox=None):
        import time
        time.sleep(0.2)
        return {"action": "HOLD"}

    def failing_strategy(event, sandbox=None):
        raise RuntimeError("boom")

    registry.register_strategy("stateful", version="v1", handler=stateful_strategy)
    registry.register_strategy("timeout", version="v1", handler=timeout_strategy)
    registry.register_strategy("failing", version="v1", handler=failing_strategy)

    runtime = StrategySandboxRuntime(strategy_registry=registry, timeout_seconds=0.05)
    runtime.start()

    first = runtime.execute_strategy("stateful", {"symbol": "NIFTY", "price": 100.0})
    second = runtime.execute_strategy("stateful", {"symbol": "BANKNIFTY", "price": 200.0})
    timeout_result = runtime.execute_strategy("timeout", {"symbol": "NIFTY", "price": 100.0})
    failure_result = runtime.execute_strategy("failing", {"symbol": "NIFTY", "price": 100.0})

    assert first["status"] == "completed"
    assert second["status"] == "completed"
    assert first["sandbox_state"]["calls"] == 1
    assert second["sandbox_state"]["calls"] == 1
    assert timeout_result["status"] == "timed_out"
    assert failure_result["status"] == "failed"
    assert failure_result["error_type"] == "RuntimeError"


def test_sandbox_runtime_receives_replay_events_and_registers_with_lifecycle():
    event_bus.clear()
    lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())

    replay_clock = ReplayClock()
    dataset_registry = DatasetRegistry()
    dataset_registry.register_dataset("NIFTY", "v1", [{"timestamp": "2024-06-03T09:15:00", "price": 100.0}])
    replay_market_feed = ReplayMarketFeed(replay_clock=replay_clock, dataset_registry=dataset_registry)
    replay_runtime = HistoricalReplayRuntime(replay_clock=replay_clock, replay_market_feed=replay_market_feed, dataset_registry=dataset_registry)
    strategy_registry = StrategyRegistry()

    def replay_handler(event, sandbox=None):
        return {"action": "REPLAY", "symbol": event.get("symbol")}

    strategy_registry.register_strategy("replay", version="v1", handler=replay_handler)

    sandbox_runtime = StrategySandboxRuntime(
        strategy_registry=strategy_registry,
        replay_runtime=replay_runtime,
        replay_market_feed=replay_market_feed,
        timeout_seconds=0.05,
    )
    sandbox_runtime.start()
    lifecycle.service_registry.register("replay_clock", replay_clock)
    lifecycle.service_registry.register("dataset_registry", dataset_registry)
    lifecycle.service_registry.register("replay_market_feed", replay_market_feed)
    lifecycle.service_registry.register("historical_replay_runtime", replay_runtime)
    lifecycle.service_registry.register("strategy_registry", strategy_registry)
    lifecycle.service_registry.register("strategy_sandbox_runtime", sandbox_runtime)
    lifecycle.dependency_container.register("strategy_sandbox_runtime", sandbox_runtime)

    replay_runtime.start(run_id="phase3", dataset_id="NIFTY", dataset_version="v1")
    replay_runtime.next_tick()

    assert sandbox_runtime.runtime_state["events_seen"] >= 1
    assert sandbox_runtime.runtime_state["last_event"] is not None
    assert lifecycle.service_registry.get("strategy_sandbox_runtime") is sandbox_runtime
    assert lifecycle.dependency_container.resolve("strategy_sandbox_runtime") is sandbox_runtime
