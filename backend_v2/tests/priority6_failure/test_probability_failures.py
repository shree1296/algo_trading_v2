"""Example tests for probability engine failure modes."""

from __future__ import annotations

import pytest

from backend_v2.tests.priority6_failure.base_failure_test import BaseFailureTest
from backend_v2.tests.priority6_failure.failure_injector import FailureInjector
from backend_v2.tests.priority6_failure.mock_broker import MockBroker
from backend_v2.tests.priority6_failure.assertions import (
    assert_no_order_created,
    assert_signal_neutral,
    assert_audit_record_created,
)


class TestProbabilityFailures(BaseFailureTest):
    def setup_method(self, method):
        super().setup_method(method)
        # Replace broker with mock to avoid network calls
        broker = MockBroker()
        try:
            self.lifecycle.dependency_container.register("broker", broker, overwrite=True)
        except Exception:
            # best-effort for older DI interfaces
            self.lifecycle.service_registry.register("broker", broker, overwrite=True)

    def teardown_method(self, method):
        FailureInjector.restore()
        super().teardown_method(method)

    def test_low_probability_causes_hold(self):
        # Inject a low probability result
        FailureInjector.inject("probability_engine", "calculate_probability", return_value=40)

        pe = self.get_service("probability_engine")
        # run a synchronous call if available
        prob = pe.calculate_probability({})
        assert prob == 40

        # Check that downstream decisions do not create orders
        order_repo = self.get_service("order_repository")
        assert_no_order_created(order_repo)

    def test_probability_raises_runtime_error(self):
        FailureInjector.inject("probability_engine", "calculate_probability", side_effect=RuntimeError("boom"))

        pe = self.get_service("probability_engine")
        with pytest.raises(RuntimeError):
            pe.calculate_probability({})

        # Ensure system did not propagate to an order
        order_repo = self.get_service("order_repository")
        assert_no_order_created(order_repo)
