import asyncio
import logging
from types import SimpleNamespace

import pytest

from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.layer2_runtime.scheduler import Scheduler
from backend_v2.layer1_market import market_state as market_state_module
from archive.backend_legacy.core import market_state as legacy_market_state


class DummyService:
    def __init__(self) -> None:
        self.stop_calls = 0
        self.is_running = True

    def stop(self) -> None:
        self.stop_calls += 1
        self.is_running = False


class AsyncDummyService(DummyService):
    async def stop(self) -> None:
        self.stop_calls += 1
        self.is_running = False


def test_lifecycle_shutdown_stops_runtime_components() -> None:
    market_feed = DummyService()
    subscription_manager = AsyncDummyService()
    scheduler = DummyService()
    runtime_manager = DummyService()
    heartbeat = DummyService()

    service_registry = SimpleNamespace(
        get=lambda name: {
            "runtime_manager": runtime_manager,
            "heartbeat": heartbeat,
            "scheduler": scheduler,
            "market_feed": market_feed,
            "subscription_manager": subscription_manager,
            "event_bus": SimpleNamespace(subscribers={}),
        }.get(name),
        all=lambda: {},
    )

    lifecycle_manager = LifecycleManager(service_registry=service_registry, dependency_container=None)

    asyncio.run(lifecycle_manager.shutdown())

    assert market_feed.stop_calls == 1
    assert subscription_manager.stop_calls == 1
    assert scheduler.stop_calls == 1
    assert runtime_manager.stop_calls == 1
    assert heartbeat.stop_calls == 1


def test_scheduler_stop_exposes_shutdown_api() -> None:
    scheduler = Scheduler()
    scheduler.start()
    scheduler.stop()

    assert scheduler.is_running is False
    assert scheduler.get_status()["status"] == "STOPPED"


def test_invalid_tick_logging_is_rate_limited(caplog) -> None:
    caplog.set_level(logging.WARNING, logger=market_state_module.__name__)
    market_state_module._INVALID_TICK_LAST_LOG_TS = 0.0
    market_state_module._INVALID_TICK_LOG_INTERVAL_SECONDS = 60.0

    market_state_module.update_live_quote(
        "TEST",
        {"ltp": 0.0, "timestamp": 1.0, "received_timestamp": 1.0},
        token=12345,
    )
    market_state_module.update_live_quote(
        "TEST",
        {"ltp": 0.0, "timestamp": 2.0, "received_timestamp": 2.0},
        token=12345,
    )

    assert sum("REJECTED_TICK" in record.message for record in caplog.records) == 1


def test_legacy_invalid_tick_logging_is_rate_limited(caplog) -> None:
    caplog.set_level(logging.WARNING, logger=legacy_market_state.__name__)
    legacy_market_state._INVALID_TICK_LOG_INTERVAL_SECONDS = 60.0
    legacy_market_state._INVALID_TICK_LAST_LOG_TS = 0.0

    legacy_market_state.update_live_quote(
        "TEST",
        {"ltp": 0.0, "timestamp": 1.0, "received_timestamp": 1.0},
        token=12345,
    )
    legacy_market_state.update_live_quote(
        "TEST",
        {"ltp": 0.0, "timestamp": 2.0, "received_timestamp": 2.0},
        token=12345,
    )

    assert sum("REJECTED invalid tick" in record.message for record in caplog.records) == 1
