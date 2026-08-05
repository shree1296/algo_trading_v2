from types import SimpleNamespace

from backend_v2.core import application as app_module


class DummyRuntimeManager:
    def __init__(self) -> None:
        self.initialized = False
        self.started = False

    def initialize(self) -> None:
        self.initialized = True

    def start(self) -> None:
        self.started = True


class DummyMarketFeed:
    def __init__(self) -> None:
        self.started = False

    def startup(self) -> None:
        self.started = True


class DummySubscriptionManager:
    def __init__(self) -> None:
        self.started = False

    def startup(self) -> None:
        self.started = True


class DummyServiceRegistry:
    def __init__(self, services: dict) -> None:
        self._services = services

    def get(self, name: str):
        return self._services.get(name)


def test_start_runtime_services_starts_market_feed_and_subscription_manager() -> None:
    runtime_manager = DummyRuntimeManager()
    market_feed = DummyMarketFeed()
    subscription_manager = DummySubscriptionManager()
    lifecycle_manager = SimpleNamespace(
        service_registry=DummyServiceRegistry(
            {
                "runtime_manager": runtime_manager,
                "market_feed": market_feed,
                "subscription_manager": subscription_manager,
            }
        )
    )

    app_module._start_runtime_services(lifecycle_manager)

    assert runtime_manager.initialized is True
    assert runtime_manager.started is True
    assert market_feed.started is True
    assert subscription_manager.started is True
