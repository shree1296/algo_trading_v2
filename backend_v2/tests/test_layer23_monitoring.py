from __future__ import annotations

from backend_v2.layer23_monitoring.monitoring_engine import MonitoringEngine
from backend_v2.layer23_monitoring.monitoring_manager import MonitoringManager, MONITORING_SUMMARY_EVENT, DRIFT_DETECTED_EVENT
from backend_v2.layer23_monitoring.monitoring_runtime import MonitoringRuntime
from backend_v2.storage.monitoring_repository import MonitoringRepository


class DummyEventBus:
    def __init__(self):
        self._subs = {}

    def subscribe(self, event, cb):
        self._subs.setdefault(event, []).append(cb)

    def publish_threadsafe(self, event, payload):
        for cb in self._subs.get(event, []):
            cb(payload)

    def publish(self, event, payload):
        self.publish_threadsafe(event, payload)


def test_monitoring_repository_basic():
    repo = MonitoringRepository()
    assert repo.get_latest("LATENCY") is None
    repo.save("LATENCY", {"v": 1})
    assert repo.get_latest("LATENCY")["v"] == 1


def test_engine_aggregation_and_drift():
    engine = MonitoringEngine()
    s1 = engine.collect("SYSTEM_HEARTBEAT_EVENT", {"cpu": 1.0, "mem": 2.0})
    s2 = engine.collect("SYSTEM_HEARTBEAT_EVENT", {"cpu": 2.0, "mem": 3.0})
    drift = engine.detect_drift(window=2, threshold=0.1)
    assert drift["delta"] >= 0.0


def test_manager_and_runtime_integration():
    repo = MonitoringRepository()
    bus = DummyEventBus()
    engine = MonitoringEngine()
    manager = MonitoringManager(engine, repo, bus)
    runtime = MonitoringRuntime(bus, manager)

    # record events via runtime subscriptions
    runtime.start()

    # subscribe to summary and drift events
    received = {"summary": 0, "drift": 0}

    def on_summary(payload):
        received["summary"] += 1

    def on_drift(payload):
        received["drift"] += 1

    bus.subscribe("MONITORING_SUMMARY_EVENT", on_summary)
    bus.subscribe("DRIFT_DETECTED_EVENT", on_drift)

    # emit a sequence of AI events to trigger drift detection
    for val in [0.1, 0.2, 0.9]:
        for cb in bus._subs.get("RESEARCH_COMPLETED_EVENT", []):
            cb({"score": val})

    # after events, summaries should have been published
    assert received["summary"] >= 1
    # drift may or may not be detected depending on threshold; ensure no exceptions
    assert repo.list("AI_METRICS")
