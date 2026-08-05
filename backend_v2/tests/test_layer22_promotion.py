from __future__ import annotations

import pytest

from backend_v2.layer22_promotion.production_repository import ProductionRepository
from backend_v2.layer22_promotion.promotion_validator import PromotionValidator
from backend_v2.layer22_promotion.canary_evaluator import CanaryEvaluator
from backend_v2.layer22_promotion.promotion_engine import PromotionEngine
from backend_v2.layer22_promotion.promotion_manager import PromotionManager
from backend_v2.layer22_promotion.promotion_runtime import PromotionRuntime


class DummyEventBus:
    def __init__(self):
        self._subs = {}

    def subscribe(self, event, cb):
        self._subs.setdefault(event, []).append(cb)

    def publish_threadsafe(self, event, payload):
        # call subscribers synchronously for test
        for cb in self._subs.get(event, []):
            cb(payload)

    def publish(self, event, payload):
        self.publish_threadsafe(event, payload)


def test_promotion_flow_approved():
    repo = ProductionRepository()
    bus = DummyEventBus()
    validator = PromotionValidator(repo)
    canary = CanaryEvaluator(repo)
    engine = PromotionEngine(validator, canary)
    manager = PromotionManager(repo, bus, engine, validator, canary)
    runtime = PromotionRuntime(bus, manager)

    # subscribe runtime
    runtime.start()

    # create candidate
    candidate = {"model_id": "m1", "version_id": "v1", "checksum": "", "model_blob": "blob", "benchmarks": {"score": 1.0}, "feature_schema": {"f1": "float"}}
    # craft event
    event = {"candidate": candidate, "historical_dataset": [{"x": 1}, {"x": 2}]}

    # publish research completed
    # since runtime subscribes using event_bus.subscribe, emulate by invoking subs directly
    for cb in bus._subs.get("RESEARCH_COMPLETED_EVENT", []):
        cb(event)

    # assert model promoted and active
    latest = repo.get_latest("ACTIVE_MODEL")
    assert latest is not None
    assert latest.get("model_id") == "m1"


def test_promotion_flow_rejected():
    repo = ProductionRepository()
    bus = DummyEventBus()
    validator = PromotionValidator(repo)
    canary = CanaryEvaluator(repo)
    engine = PromotionEngine(validator, canary)
    manager = PromotionManager(repo, bus, engine, validator, canary)
    runtime = PromotionRuntime(bus, manager)

    runtime.start()

    # candidate failing benchmarks
    candidate = {"model_id": "m2", "version_id": "v1", "checksum": "", "model_blob": "blob", "benchmarks": {"score": 0.0}, "feature_schema": {"f1": "float"}}
    event = {"candidate": candidate, "historical_dataset": [{"x": 1}]}

    for cb in bus._subs.get("RESEARCH_COMPLETED_EVENT", []):
        cb(event)

    latest = repo.get_latest("ACTIVE_MODEL")
    assert latest is None
