"""Singleton trace_id generator and propagator.

One owner (currently the scanner / trace manager) generates the trace_id
at the start of each pipeline run. Downstream stages MUST read this
trace_id and include it in every event they publish. No downstream
stage should ever generate a new trace_id.

Usage
-----
    from backend_v2.core.trace_id_service import trace_id_service

    # At the start of a pipeline run (scanner):
    trace_id = trace_id_service.next_id()

    # In every stage's event payload:
    event_bus.publish("SOME_EVENT", payload={
        ...
        "trace_id": trace_id_service.current_id or trace_id_service.next_id(),
    })
"""

from __future__ import annotations

import threading
from datetime import datetime, timezone


class TraceIdService:
    """Thread-safe singleton that owns the trace_id lifecycle."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sequence = 0
        self._current_trace_id: str | None = None

    # ──────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────

    @property
    def current_id(self) -> str | None:
        """Return the trace_id for the current pipeline run, if any."""
        return self._current_trace_id

    def next_id(self) -> str:
        """Generate the next trace_id and set it as current.

        Format: ``YYYYMMDD-HHMMSS-XXXXXX``  (date-time-sequence)

        The sequence counter resets each day.
        """
        with self._lock:
            now = datetime.now(timezone.utc)
            self._reset_if_new_day(now)
            self._sequence += 1
            self._current_trace_id = now.strftime("%Y%m%d-%H%M%S-") + f"{self._sequence:06d}"
            return self._current_trace_id

    def set_current(self, trace_id: str) -> None:
        """Explicitly set the current trace_id (for replay / test support)."""
        with self._lock:
            self._current_trace_id = trace_id

    def clear(self) -> None:
        """Clear the current trace_id (called at the end of a pipeline run)."""
        with self._lock:
            self._current_trace_id = None

    def ensure_id(self) -> str:
        """Return the current trace_id, generating one if none exists."""
        current = self.current_id
        if current is not None:
            return current
        return self.next_id()

    # ──────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────

    def _reset_if_new_day(self, now: datetime) -> None:
        """Reset the sequence counter if the date has changed."""
        if self._current_trace_id is not None:
            today_prefix = now.strftime("%Y%m%d")
            if not self._current_trace_id.startswith(today_prefix):
                self._sequence = 0


# Module-level singleton
trace_id_service = TraceIdService()

