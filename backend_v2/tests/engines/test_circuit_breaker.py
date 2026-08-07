"""Unit tests for the circuit breaker."""

import pytest

from backend_v2.engines.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerState,
    CircuitOpenError,
)


def test_initial_state_closed():
    cb = CircuitBreaker(name="test")
    assert cb.state == CircuitBreakerState.CLOSED
    assert cb.allow() is True


def test_trips_after_threshold_failures():
    cb = CircuitBreaker(name="test", failure_threshold=3)
    for _ in range(3):
        cb.on_failure(ValueError("boom"))
    assert cb.state == CircuitBreakerState.OPEN
    assert cb.allow() is False


def test_does_not_trip_below_threshold():
    cb = CircuitBreaker(name="test", failure_threshold=3)
    cb.on_failure(ValueError("boom"))
    cb.on_failure(ValueError("boom"))
    assert cb.state == CircuitBreakerState.CLOSED


def test_success_resets_failures():
    cb = CircuitBreaker(name="test", failure_threshold=3)
    cb.on_failure(ValueError("boom"))
    cb.on_success()
    cb.on_failure(ValueError("boom"))
    cb.on_failure(ValueError("boom"))
    assert cb.state == CircuitBreakerState.CLOSED


def test_call_raises_when_open():
    cb = CircuitBreaker(name="test", failure_threshold=1)
    cb.on_failure(ValueError("boom"))
    with pytest.raises(CircuitOpenError):
        cb.call(lambda: "should-not-run")


def test_call_success():
    cb = CircuitBreaker(name="test")
    assert cb.call(lambda: 42) == 42
    assert cb.snapshot()["consecutive_failures"] == 0


def test_call_failure_trips():
    cb = CircuitBreaker(name="test", failure_threshold=1)
    with pytest.raises(ValueError):
        cb.call(lambda: (_ for _ in ()).throw(ValueError("boom")))
    assert cb.state == CircuitBreakerState.OPEN


def test_reset_restores_closed():
    cb = CircuitBreaker(name="test", failure_threshold=1)
    cb.on_failure(ValueError("boom"))
    assert cb.state == CircuitBreakerState.OPEN
    cb.reset()
    assert cb.state == CircuitBreakerState.CLOSED
    assert cb.allow() is True


def test_snapshot_shape():
    cb = CircuitBreaker(name="test")
    snap = cb.snapshot()
    assert snap["name"] == "test"
    assert snap["state"] == CircuitBreakerState.CLOSED
    assert snap["failure_threshold"] == 3
