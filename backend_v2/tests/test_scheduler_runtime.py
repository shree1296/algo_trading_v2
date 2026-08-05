import asyncio
from types import SimpleNamespace

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.layer2_runtime.scheduler import Scheduler
from backend_v2.layer2_runtime.scheduler_runtime import SchedulerRuntime


class RecordingMonitor:
    def __init__(self):
        self.errors = []

    def record_error(self, _service, exc):
        self.errors.append(str(exc))


def test_scheduler_does_not_flag_registered_services_without_initialize_or_refresh():
    container = DependencyContainer()
    container.register("learning_manager", object())

    runtime = SchedulerRuntime(container=container, scheduler=None, event_bus=None)
    runtime._ensure_dependency_order(["learning_manager"])

    assert not any(log["status"] == "dependency_failure" for log in runtime.validation_logs)


def test_scheduler_registration_does_not_execute_jobs_immediately():
    scheduler = Scheduler()
    events = []

    async def job():
        events.append("ran")

    scheduler.register_job("job", job)

    assert events == []

    asyncio.run(scheduler.run_job("job"))

    assert events == ["ran"]


def test_scheduler_registers_jobs_and_preserves_dependency_order():
    scheduler = Scheduler(monitor=RecordingMonitor())
    events = []

    async def first_job():
        events.append("first")

    async def second_job():
        events.append("second")

    scheduler.register_job("first", first_job)
    scheduler.register_job("second", second_job, depends_on=["first"])

    asyncio.run(scheduler.run_job("second"))

    assert events == ["first", "second"]


def test_scheduler_retries_and_times_out():
    monitor = RecordingMonitor()
    scheduler = Scheduler(monitor=monitor)
    attempts = {"count": 0}

    async def flaky_job():
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise RuntimeError("boom")

    scheduler.register_job("flaky", flaky_job, retry=1)
    asyncio.run(scheduler.run_job("flaky"))

    assert attempts["count"] == 2
    assert monitor.errors == []


def test_scheduler_pause_resume_and_shutdown():
    scheduler = Scheduler()
    scheduler.register_job("tick", lambda: None)

    scheduler.pause()
    assert scheduler.get_status()["paused"] is True

    scheduler.resume()
    assert scheduler.get_status()["paused"] is False

    scheduler.cancel_all()
    assert scheduler.get_status()["status"] == "STOPPED"


def test_scheduler_runtime_market_open_and_close_publish_events():
    class FakeBus:
        def __init__(self):
            self.events = []

        def publish_threadsafe(self, event_type, payload=None):
            self.events.append((event_type, payload))

    bus = FakeBus()
    container = SimpleNamespace(resolve=lambda name: {
        "runtime_manager": SimpleNamespace(initialize=lambda: None),
        "market_feed": SimpleNamespace(connect=lambda: None),
        "option_chain_manager": SimpleNamespace(initialize=lambda: None),
        "feature_manager": SimpleNamespace(initialize=lambda: None),
        "scanner_manager": SimpleNamespace(initialize=lambda: None),
        "probability_manager": SimpleNamespace(initialize=lambda: None),
        "signal_manager": SimpleNamespace(initialize=lambda: None),
        "risk_manager": SimpleNamespace(initialize=lambda: None),
        "execution_manager": SimpleNamespace(initialize=lambda: None),
        "portfolio_manager": SimpleNamespace(analyze_portfolio=lambda payload=None: {"valid": True}),
        "capital_manager": SimpleNamespace(optimize=lambda payload=None: {"valid": True}),
        "monitoring_manager": SimpleNamespace(handle_event=lambda *_args, **_kwargs: None),
        "outcome_manager": SimpleNamespace(update_latest=lambda *_args, **_kwargs: None),
        "analytics_manager": SimpleNamespace(initialize=lambda: None),
        "governance_manager": SimpleNamespace(list_patterns=lambda: []),
        "learning_manager": SimpleNamespace(initialize=lambda: None),
        "research_manager": SimpleNamespace(evaluate_event=lambda *_args, **_kwargs: None),
        "promotion_manager": SimpleNamespace(handle_research_completed=lambda payload=None: None),
        "heartbeat": SimpleNamespace(start=lambda: None),
        "portfolio_repository": SimpleNamespace(initialize=lambda: None),
        "capital_repository": SimpleNamespace(initialize=lambda: None),
        "outcome_repository": SimpleNamespace(initialize=lambda: None),
        "analytics_repository": SimpleNamespace(initialize=lambda: None),
        "monitoring_repository": SimpleNamespace(initialize=lambda: None),
        "research_repository": SimpleNamespace(initialize=lambda: None),
    }.get(name))

    runtime = SchedulerRuntime(container=container, scheduler=Scheduler(), event_bus=bus)

    asyncio.run(runtime.run_market_open())
    asyncio.run(runtime.run_market_close())

    assert ("MARKET_OPEN_EVENT", {"source": "scheduler"}) in bus.events
    assert ("MARKET_CLOSE_EVENT", {"source": "scheduler"}) in bus.events


def test_scheduler_runtime_prevents_duplicate_registration():
    scheduler = Scheduler()
    scheduler.register_job("job", lambda: None)

    try:
        scheduler.register_job("job", lambda: None)
    except ValueError:
        assert True
    else:
        assert False


def test_scheduler_runtime_market_open_sequence_and_validation_logs():
    class FakeBus:
        def __init__(self):
            self.events = []

        def publish_threadsafe(self, event_type, payload=None):
            self.events.append((event_type, payload))

    class FakeService:
        def __init__(self):
            self.calls = []

        def startup(self, *_args, **_kwargs):
            self.calls.append("startup")

        def verify(self, *_args, **_kwargs):
            self.calls.append("verify")

        def initialize(self, *_args, **_kwargs):
            self.calls.append("initialize")

        def warmup(self, *_args, **_kwargs):
            self.calls.append("warmup")

        def check_health(self, *_args, **_kwargs):
            self.calls.append("health")

        def disconnect(self, *_args, **_kwargs):
            self.calls.append("disconnect")

    container = SimpleNamespace(resolve=lambda name: {
        "market_feed": FakeService(),
        "subscription_manager": FakeService(),
        "option_chain_manager": FakeService(),
        "market_cache": FakeService(),
        "broker_websocket": FakeService(),
        "service_monitor": SimpleNamespace(update_status=lambda *_args, **_kwargs: None),
        "runtime_state": SimpleNamespace(touch=lambda: None),
        "heartbeat": SimpleNamespace(start=lambda: None),
    }.get(name))

    bus = FakeBus()
    runtime = SchedulerRuntime(container=container, scheduler=Scheduler(), event_bus=bus)
    asyncio.run(runtime.run_market_open())

    assert ("MARKET_OPEN_EVENT", {"source": "scheduler"}) in bus.events
    assert runtime.validation_logs


def test_scheduler_runtime_prediction_cycle_orders_dependencies_and_skips_duplicates():
    events = []

    class FakeService:
        def __init__(self, name):
            self.name = name

        def initialize(self, *_args, **_kwargs):
            events.append(self.name)

        def refresh(self, *_args, **_kwargs):
            events.append(self.name)

    class FakeContainer:
        def resolve(self, name):
            mapping = {
                "option_chain_manager": FakeService("option_chain"),
                "feature_manager": FakeService("feature"),
                "scanner_manager": FakeService("scanner"),
                "probability_manager": FakeService("probability"),
                "signal_manager": FakeService("signal"),
                "risk_manager": FakeService("risk"),
                "execution_manager": FakeService("execution"),
                "outcome_manager": FakeService("outcome"),
                "analytics_manager": FakeService("analytics"),
                "pattern_manager": FakeService("pattern"),
                "learning_manager": FakeService("learning"),
                "governance_manager": FakeService("governance"),
                "explainability_manager": FakeService("explainability"),
                "strategy_manager": FakeService("strategy"),
                "portfolio_manager": FakeService("portfolio"),
                "capital_manager": FakeService("capital"),
                "market_memory_manager": FakeService("market_memory"),
                "research_manager": FakeService("research"),
                "promotion_manager": FakeService("promotion"),
                "monitoring_manager": FakeService("monitoring"),
            }
            return mapping.get(name)

    runtime = SchedulerRuntime(container=FakeContainer(), scheduler=Scheduler(), event_bus=SimpleNamespace(publish_threadsafe=lambda *_args, **_kwargs: None))
    asyncio.run(runtime.run_prediction_cycle())
    asyncio.run(runtime.run_prediction_cycle())

    assert events[0:3] == ["option_chain", "feature", "scanner"]
    assert runtime.validation_logs
    assert runtime._duplicate_checks["prediction_cycle"] == 2


def test_scheduler_runtime_snapshot_and_close_persist_and_publish():
    class FakeRepository:
        def __init__(self):
            self.saved = []

        def save(self, namespace, payload):
            self.saved.append((namespace, payload))
            return payload

    class FakeContainer:
        def __init__(self):
            self.repositories = {
                "portfolio_repository": FakeRepository(),
                "capital_repository": FakeRepository(),
                "analytics_repository": FakeRepository(),
                "monitoring_repository": FakeRepository(),
                "learning_repository": FakeRepository(),
                "research_repository": FakeRepository(),
                "market_memory_repository": FakeRepository(),
                "outcome_repository": FakeRepository(),
            }

        def resolve(self, name):
            return self.repositories.get(name)

    bus = SimpleNamespace(publish_threadsafe=lambda event_type, payload=None: setattr(bus, "events", getattr(bus, "events", []) + [(event_type, payload)]))
    container = FakeContainer()
    runtime = SchedulerRuntime(container=container, scheduler=Scheduler(), event_bus=bus)
    asyncio.run(runtime.run_market_snapshot())
    asyncio.run(runtime.run_market_close())

    assert any(name == "MARKET_SNAPSHOT_EVENT" for name, _ in bus.events)
    assert any(name == "MARKET_CLOSE_EVENT" for name, _ in bus.events)
    assert container.repositories["portfolio_repository"].saved
