"""Unit tests for the Phase 2 engine health aggregation."""

from backend_v2.engines.health import HealthManager


class _FakeRegistry:
    """Minimal registry exposing ids() and _adapters."""

    def __init__(self, adapters):
        self._adapters = adapters

    def ids(self):
        return list(self._adapters.keys())


def _health(status):
    def _h(self):
        return {"status": status}
    return _h


def test_health_manager_with_no_registry():
    hm = HealthManager()
    assert hm.components() == []
    assert hm.dashboard() == {"overall": "OK", "engines": {}}


def test_health_of_no_adapter_returns_failed():
    reg = _FakeRegistry({})
    hm = HealthManager(reg)
    assert hm.health_of("ENG.X")["status"] == "FAILED"


def test_dashboard_overall_ok():
    class A:
        def health(self):
            return {"status": "OK"}

    reg = _FakeRegistry({"ENG.A": A()})
    hm = HealthManager(reg)
    dash = hm.dashboard()
    assert dash["overall"] == "OK"
    assert dash["engines"]["ENG.A"] == "OK"


def test_dashboard_worst_status_wins():
    class A:
        def health(self):
            return {"status": "OK"}

    class B:
        def health(self):
            return {"status": "FAILED"}

    reg = _FakeRegistry({"ENG.A": A(), "ENG.B": B()})
    hm = HealthManager(reg)
    dash = hm.dashboard()
    assert dash["overall"] == "FAILED"


def test_override_only_makes_worse():
    class A:
        def health(self):
            return {"status": "OK"}

    reg = _FakeRegistry({"ENG.A": A()})
    hm = HealthManager(reg)
    # Override with a worse status.
    hm.set_override("ENG.A", "DEGRADED")
    assert hm.health_of("ENG.A")["status"] == "DEGRADED"
    # Override with a better status than actual does not improve.
    hm.set_override("ENG.A", "OK")
    assert hm.health_of("ENG.A")["status"] == "OK"


def test_summary_counts():
    class A:
        def health(self):
            return {"status": "OK"}

    class B:
        def health(self):
            return {"status": "DEGRADED"}

    reg = _FakeRegistry({"ENG.A": A(), "ENG.B": B()})
    hm = HealthManager(reg)
    s = hm.summary()
    assert s["counts"]["OK"] == 1
    assert s["counts"]["DEGRADED"] == 1
    assert s["overall"] == "DEGRADED"
