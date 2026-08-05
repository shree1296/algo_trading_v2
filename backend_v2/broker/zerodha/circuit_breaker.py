"""Self-persisting circuit breaker for broker API calls.

Three states:

- **CLOSED** (normal operation) — requests pass through
- **OPEN** (failure threshold exceeded) — requests are rejected immediately
- **HALF_OPEN** (recovery attempt) — single probe request allowed

State transitions::

    CLOSED → (failure_count >= failure_threshold) → OPEN
    OPEN → (recovery_timeout elapsed) → HALF_OPEN
    HALF_OPEN → (probe succeeds) → CLOSED
    HALF_OPEN → (probe fails) → OPEN

Persistence: state + counters are saved to a JSON file on disk and
restored on instantiation, so the breaker survives application restarts.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from threading import RLock
from typing import Any


class CircuitState(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


@dataclass
class CircuitBreakerMetrics:
    """Observability counters exposed via get_metrics()."""

    state: str = CircuitState.CLOSED
    failure_count: int = 0
    success_count: int = 0
    rejection_count: int = 0
    last_failure_time: float | None = None
    last_success_time: float | None = None
    last_state_change: float | None = None
    consecutive_successes: int = 0  # used for half-open recovery


_STATE_FILE = Path(__file__).resolve().parents[3] / "data" / "circuit_breaker_state.json"


class CircuitBreaker:
    """Per-method circuit breaker with self-persistence.

    Args:
        failure_threshold: Consecutive failures to trip OPEN (default ``5``).
        recovery_timeout: Seconds to wait before HALF_OPEN (default ``30.0``).
        half_open_max_successes: Consecutive successes in HALF_OPEN to reset (default ``2``).
        method: Logical method name for metrics grouping.
        persist_path: Path to JSON state file (auto-detected if ``None``).
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_successes: int = 2,
        method: str = "default",
        persist_path: str | None = None,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_successes = half_open_max_successes
        self.method = method
        self._lock = RLock()
        self._metrics = CircuitBreakerMetrics()
        self._persist_path = Path(persist_path or _STATE_FILE)
        self._restore()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def allow(self) -> bool:
        """Return ``True`` if the request should be allowed.

        Side effects:
          - If OPEN and recovery timeout has elapsed, transition to HALF_OPEN.
          - If OPEN and recovery timeout hasn't elapsed, increment rejection count.
        """
        with self._lock:
            if self._metrics.state == CircuitState.CLOSED:
                return True

            if self._metrics.state == CircuitState.OPEN:
                elapsed = time.time() - (self._metrics.last_failure_time or 0)
                if elapsed >= self.recovery_timeout:
                    self._transition(CircuitState.HALF_OPEN)
                    return True  # Probe request allowed
                self._metrics.rejection_count += 1
                self._persist()
                return False

            # HALF_OPEN — allow probe
            return True

    def record_success(self) -> None:
        """Record a successful call.

        Side effects:
          - If CLOSED: increment success count.
          - If HALF_OPEN and consecutive successes >= threshold → transition to CLOSED.
          - Reset failure count on any success.
        """
        with self._lock:
            self._metrics.success_count += 1
            self._metrics.last_success_time = time.time()
            self._metrics.failure_count = 0

            if self._metrics.state == CircuitState.HALF_OPEN:
                self._metrics.consecutive_successes += 1
                if self._metrics.consecutive_successes >= self.half_open_max_successes:
                    self._transition(CircuitState.CLOSED)
            else:
                # In CLOSED state, reset consecutive successes
                self._metrics.consecutive_successes = 0

            self._persist()

    def record_failure(self) -> None:
        """Record a failed call.

        Side effects:
          - Increment failure count.
          - If failure count >= threshold → transition to OPEN.
          - Any failure in HALF_OPEN → transition back to OPEN.
        """
        with self._lock:
            self._metrics.failure_count += 1
            self._metrics.last_failure_time = time.time()
            self._metrics.consecutive_successes = 0

            if self._metrics.state == CircuitState.HALF_OPEN:
                self._transition(CircuitState.OPEN)
            elif (
                self._metrics.state == CircuitState.CLOSED
                and self._metrics.failure_count >= self.failure_threshold
            ):
                self._transition(CircuitState.OPEN)
            # Remaining: CLOSED but threshold not hit, or OPEN (record but no transition)

            self._persist()

    def state(self) -> str:
        """Return the current circuit state."""
        with self._lock:
            return self._metrics.state

    def get_metrics(self) -> dict[str, Any]:
        """Return a snapshot of metrics for observability."""
        with self._lock:
            return {
                "method": self.method,
                "state": self._metrics.state,
                "failure_count": self._metrics.failure_count,
                "success_count": self._metrics.success_count,
                "rejection_count": self._metrics.rejection_count,
                "consecutive_successes": self._metrics.consecutive_successes,
                "last_failure_time": self._metrics.last_failure_time,
                "last_success_time": self._metrics.last_success_time,
                "last_state_change": self._metrics.last_state_change,
            }

    def reset(self) -> None:
        """Manually reset the circuit breaker to CLOSED."""
        with self._lock:
            self._metrics = CircuitBreakerMetrics()
            self._metrics.last_state_change = time.time()
            self._transition(CircuitState.CLOSED)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _transition(self, new_state: CircuitState) -> None:
        """Perform state transition with logging."""
        old = self._metrics.state
        self._metrics.state = new_state
        self._metrics.last_state_change = time.time()
        self._persist()

    def _persist(self) -> None:
        """Write current state to disk."""
        try:
            data = {
                "method": self.method,
                "state": self._metrics.state,
                "failure_count": self._metrics.failure_count,
                "success_count": self._metrics.success_count,
                "rejection_count": self._metrics.rejection_count,
                "consecutive_successes": self._metrics.consecutive_successes,
                "last_failure_time": self._metrics.last_failure_time,
                "last_success_time": self._metrics.last_success_time,
                "last_state_change": self._metrics.last_state_change,
            }
            self._persist_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._persist_path, "w") as f:
                json.dump(data, f)
        except OSError:
            pass  # Fail-safe: don't crash if disk write fails

    def _restore(self) -> None:
        """Load persisted state from disk."""
        if not self._persist_path.exists():
            return
        try:
            with open(self._persist_path, "r") as f:
                data = json.load(f)
            if data.get("method") == self.method:
                self._metrics.state = data.get("state", CircuitState.CLOSED)
                self._metrics.failure_count = data.get("failure_count", 0)
                self._metrics.success_count = data.get("success_count", 0)
                self._metrics.rejection_count = data.get("rejection_count", 0)
                self._metrics.consecutive_successes = data.get("consecutive_successes", 0)
                self._metrics.last_failure_time = data.get("last_failure_time")
                self._metrics.last_success_time = data.get("last_success_time")
                self._metrics.last_state_change = data.get("last_state_change")
        except (json.JSONDecodeError, OSError, KeyError):
            pass  # Corrupted file — start fresh
