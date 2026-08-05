from backend_v2.core.lifecycle import LifecycleManager


def _runtime_snapshot(lm: LifecycleManager) -> dict:
    registry = lm.service_registry

    return {
        "scanner_manager": id(registry.get("scanner_manager")),
        "probability_manager": id(registry.get("probability_manager")),
        "signal_manager": id(registry.get("signal_manager")),
        "risk_manager": id(registry.get("risk_manager")),
        "execution_manager": id(registry.get("execution_manager")),
        "outcome_runtime": id(registry.get("outcome_runtime")),
        "explanation_manager": id(registry.get("explanation_manager")),
        "market_memory_runtime": id(registry.get("market_memory_runtime")),
    }


def test_runtime_object_graph_stable():
    lm = LifecycleManager()
    lm.bootstrap()

    before = _runtime_snapshot(lm)

    scanner = lm.service_registry.get("scanner_manager")

    payload = {
        "symbol": "NIFTY",
        "features": {},
        "normalized_features": {},
        "market_data": {},
    }

    # simulate several scans
    for _ in range(5):
        scanner.handle_feature_vector(payload)

    after = _runtime_snapshot(lm)

    assert before == after


def test_service_registry_singletons():
    lm = LifecycleManager()
    lm.bootstrap()

    registry = lm.service_registry

    scanner1 = registry.get("scanner_manager")
    scanner2 = registry.get("scanner_manager")

    probability1 = registry.get("probability_manager")
    probability2 = registry.get("probability_manager")

    signal1 = registry.get("signal_manager")
    signal2 = registry.get("signal_manager")

    execution1 = registry.get("execution_manager")
    execution2 = registry.get("execution_manager")

    assert scanner1 is scanner2
    assert probability1 is probability2
    assert signal1 is signal2
    assert execution1 is execution2


def test_pipeline_does_not_create_new_runtime_objects():
    from backend_v2.core.event_bus import event_bus
    import time

    lm = LifecycleManager()
    lm.bootstrap()

    registry = lm.service_registry

    ids_before = {
        name: id(registry.get(name))
        for name in [
            "scanner_manager",
            "probability_manager",
            "signal_manager",
            "risk_manager",
            "execution_manager",
            "outcome_runtime",
            "explanation_manager",
            "market_memory_runtime",
        ]
    }

    payload = {
        "symbol": "NIFTY",
        "timestamp": "2026-07-10",
        "features": {},
        "normalized_features": {},
        "market_data": {},
    }

    for _ in range(3):
        event_bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", payload)
        time.sleep(0.5)

    ids_after = {
        name: id(registry.get(name))
        for name in ids_before
    }

    assert ids_before == ids_after

