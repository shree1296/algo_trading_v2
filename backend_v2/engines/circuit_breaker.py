"""CircuitBreaker — minimal failure isolation with auto-recovery.

Simple model (per approved lean design):
    3 consecutive failures  ->  OPEN (engine disabled + alert)
    after timeout            ->  HALF_OPEN (probe)
    1 successful execution   ->  CLOSED (running again)
    1 probe failure          ->  back to OPEN

Small, self-contained, thread-safe for a local single-user runtime.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Optional


class CircuitBreakerState:
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreaker:
    """Trips after ``failure_threshold`` consecutive failures."""

    def __init__(
        self,
        name: str = "engine",
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
    ) -> None:
        self.name = name
        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_timeout = max(0.0, float(recovery_timeout))
        self._lock = threading.RLock()
        self._consecutive_failures = 0
        self._state = CircuitBreakerState.CLOSED
        self._opened_at: Optional[float] = None
        self._alert: Optional[str] = None

    # -- state -------------------------------------------------------------
    @property
    def state(self) -> str:
        with self._lock:
            if self._state == CircuitBreakerState.OPEN:
                if time.monotonic() - (self._opened_at or 0.0) >= self.recovery_timeout:
                    # Auto-recover to HALF_OPEN for a probe.
                    self._state = CircuitBreakerState.HALF_OPEN
            return self._state

    def allow(self) -> bool:
        """Return True if a call may be executed."""
        s = self.state
        return s != CircuitBreakerState.OPEN

    def on_success(self) -> None:
        with self._lock:
            self._consecutive_failures = 0
            if self._state == CircuitBreakerState.HALF_OPEN:
                # 1 successful probe -> CLOSED.
                self._state = CircuitBreakerState.CLOSED
                self._opened_at = None
                self._alert = None

    def on_failure(self, error: Exception) -> None:
        with self._lock:
            if self._state == CircuitBreakerState.HALF_OPEN:
                # Probe failure -> back to OPEN.
                self._state = CircuitBreakerState.OPEN
                self._opened_at = time.monotonic()
                self._consecutive_failures = 1
                self._alert = f"probe failed: {error}"
                return
            self._consecutive_failures += 1
            if self._consecutive_failures >= self.failure_threshold:
                self._state = CircuitBreakerState.OPEN
                self._opened_at = time.monotonic()
                self._alert = f"{self.failure_threshold} consecutive failures: {error}"

    def reset(self) -> None:
        with self._lock:
            self._consecutive_failures = 0
            self._state = CircuitBreakerState.CLOSED
            self._opened_at = None
            self._alert = None

    def snapshot(self) -> dict:
        return {
            "name": self.name,
            "state": self.state,
            "consecutive_failures": self._consecutive_failures,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "alert": self._alert,
        }

    # -- protected execution -----------------------------------------------
    def call(self, fn: Callable, *args, **kwargs):
        """Execute ``fn`` guarded by the breaker. Raises CircuitOpen if OPEN."""
        if not self.allow():
            raise CircuitOpenError(self.name, self._alert)
        try:
            result = fn(*args, **kwargs)
        except Exception as exc:
            self.on_failure(exc)
            raise
        self.on_success()
        return result


class CircuitOpenError(RuntimeError):
    """Raised when a call is attempted while the breaker is OPEN."""

    def __init__(self, name: str, alert: Optional[str] = None) -> None:
        self.name = name
        self.alert = alert
        super().__init__(f"circuit open for '{name}': {alert or 'disabled'}")


def execute_guarded(
    breaker: CircuitBreaker,
    fn: Callable,
    *args,
    on_open: Optional[Callable] = None,
    **kwargs,
):
    """Execute ``fn`` under ``breaker``; if open, call ``on_open()`` instead."""
    if not breaker.allow():
        if on_open is not None:
            return on_open()
        raise CircuitOpenError(breaker.name, breaker._alert)
    try:
        result = fn(*args, **kwargs)
    except Exception as exc:
        breaker.on_failure(exc)
        raise
    breaker.on_success()
    return result
