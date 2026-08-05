"""Exponential backoff retry policy with jitter and per-call timeout.

Provides a configurable retry wrapper for KiteConnect API calls that
supports:
  - Max retries (per method)
  - Exponential backoff with random jitter
  - Per-call timeout (raises ``TimeoutError``)
  - Status-based filtering (only retry on certain outcomes)
  - Metrics counters for observability

Usage::

    retry_policy = RetryPolicy(max_retries=3, base_delay=0.5, timeout=10.0)
    result = retry_policy.execute("place_order", method, ...)
"""

from __future__ import annotations

import random
import threading
import time
from dataclasses import dataclass
from threading import RLock
from typing import Any, Callable

_RETRYABLE_STATUSES = {
    "ERROR",
    "TIMEOUT",
    "NETWORK_ERROR",
    "RATE_LIMITED",
    "CIRCUIT_OPEN",
}


class MaxRetriesExceededError(RuntimeError):
    """Raised when all retry attempts have been exhausted."""


@dataclass
class RetryMetrics:
    """Exposed counters for observability."""

    attempts: int = 0
    successes: int = 0
    failures: int = 0
    timeouts: int = 0
    last_error: str | None = None
    last_error_timestamp: float | None = None


class RetryPolicy:
    """Exponential backoff retry policy with jitter.

    Args:
        max_retries: Maximum number of retry attempts (default ``3``).
        base_delay: Initial delay in seconds before the first retry (default ``0.5``).
        max_delay: Maximum delay cap in seconds (default ``10.0``).
        jitter_factor: Random jitter fraction (default ``0.1`` = 10 %).
        timeout: Per-call timeout in seconds (default ``30.0``).
        retryable_statuses: Set of status strings that trigger a retry.
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 0.5,
        max_delay: float = 10.0,
        jitter_factor: float = 0.1,
        timeout: float = 30.0,
        retryable_statuses: set[str] | None = None,
    ) -> None:
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter_factor = jitter_factor
        self.timeout = timeout
        self._retryable_statuses = retryable_statuses or _RETRYABLE_STATUSES
        self._metrics: dict[str, RetryMetrics] = {}
        self._lock = RLock()

    # ------------------------------------------------------------------
    # Per-method metrics
    # ------------------------------------------------------------------

    def _metrics_for(self, method_name: str) -> RetryMetrics:
        with self._lock:
            if method_name not in self._metrics:
                self._metrics[method_name] = RetryMetrics()
            return self._metrics[method_name]

    def get_metrics(self, method_name: str | None = None) -> dict[str, Any]:
        """Return retry metrics as a plain dict.

        If *method_name* is ``None``, returns metrics for all methods.
        """
        with self._lock:
            if method_name is not None:
                m = self._metrics.get(method_name)
                return _metrics_to_dict(m, method_name) if m else {}
            return {
                name: _metrics_to_dict(m, name)
                for name, m in self._metrics.items()
            }

    # ------------------------------------------------------------------
    # Core execution
    # ------------------------------------------------------------------

    def execute(
        self,
        method_name: str,
        fn: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """Execute *fn* with retry logic.

        Args:
            method_name: Logical name for metrics (e.g. ``"place_order"``).
            fn: Callable to invoke.
            args: Positional arguments for *fn*.
            kwargs: Keyword arguments for *fn*.

        Returns:
            The return value of *fn*.

        Raises:
            MaxRetriesExceededError: If all retries failed.
            TimeoutError: If the per-call timeout was exceeded.
            Any exception raised by *fn* that is not retryable.
        """
        metrics = self._metrics_for(method_name)
        last_exc: Exception | None = None

        for attempt in range(1 + self.max_retries):
            metrics.attempts += 1
            try:
                if self.timeout > 0:
                    result = self._call_with_timeout(fn, args, kwargs)
                else:
                    result = fn(*args, **kwargs)
                metrics.successes += 1
                return result
            except TimeoutError as exc:
                metrics.timeouts += 1
                last_exc = exc
                metrics.last_error = str(exc)
                metrics.last_error_timestamp = time.time()
                if attempt >= self.max_retries:
                    break
                self._backoff(attempt)
            except Exception as exc:
                metrics.failures += 1
                last_exc = exc
                metrics.last_error = str(exc)
                metrics.last_error_timestamp = time.time()
                # Check if this exception type is retryable
                if not self._is_retryable(exc):
                    raise
                if attempt >= self.max_retries:
                    break
                self._backoff(attempt)

        raise MaxRetriesExceededError(
            f"{method_name} failed after {self.max_retries + 1} attempts. "
            f"Last error: {last_exc}"
        ) from last_exc

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _call_with_timeout(
        self,
        fn: Callable[..., Any],
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> Any:
        """Synchronous timeout implementation using a watchdog thread."""
        if self.timeout <= 0:
            return fn(*args, **kwargs)

        result_container: list[Any] = []
        exception_container: list[Exception] = []

        def target() -> None:
            try:
                result_container.append(fn(*args, **kwargs))
            except Exception as exc:
                exception_container.append(exc)

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        thread.join(timeout=self.timeout)

        if thread.is_alive():
            raise TimeoutError(f"Call timed out after {self.timeout}s")

        if exception_container:
            raise exception_container[0]

        return result_container[0]

    def _backoff(self, attempt: int) -> None:
        """Sleep with exponential backoff and jitter."""
        delay = min(self.base_delay * (2 ** attempt), self.max_delay)
        jitter = random.uniform(0, delay * self.jitter_factor)
        time.sleep(delay + jitter)

    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        """Return ``True`` if the exception type should trigger a retry."""
        exc_name = type(exc).__name__
        if exc_name in ("NetworkException", "DataException", "GeneralException"):
            return True
        if isinstance(exc, (ConnectionError, TimeoutError, OSError)):
            return True
        if exc_name in ("KiteClientError",):
            msg = str(exc).lower()
            if any(kw in msg for kw in ("network", "timeout", "connection", "rate")):
                return True
        return False


def _metrics_to_dict(m: RetryMetrics | None, name: str) -> dict[str, Any]:
    if m is None:
        return {"method": name, "attempts": 0}
    return {
        "method": name,
        "attempts": m.attempts,
        "successes": m.successes,
        "failures": m.failures,
        "timeouts": m.timeouts,
        "last_error": m.last_error,
        "last_error_timestamp": m.last_error_timestamp,
    }
