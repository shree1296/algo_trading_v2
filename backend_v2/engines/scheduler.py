"""Scheduler — cadence-driven engine ticker.

Cadence categories (mapped from governance scheduler_architecture.json):
    EVENT  -> Market Feed + Probability + Execution (event-driven; no timer)
    FAST   -> ~1s
    NORMAL -> ~15s
    SLOW   -> ~1m

The scheduler owns a set of periodic engines and ticks them on a timer. EVENT
engines are not scheduled here; they react to events via the coordinator.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Dict, Optional

#: cadence -> default interval seconds
CADENCE_INTERVALS: Dict[str, float] = {
    "EVENT": 0.0,
    "FAST": 1.0,
    "NORMAL": 15.0,
    "SLOW": 60.0,
}


class ScheduledEngine:
    """A single engine scheduled at a cadence."""

    def __init__(self, engine_id: str, callback: Callable[[], None], cadence: str) -> None:
        self.engine_id = engine_id
        self.callback = callback
        self.cadence = cadence.upper()
        self.interval = CADENCE_INTERVALS.get(self.cadence, CADENCE_INTERVALS["NORMAL"])
        self.next_due = time.monotonic()
        self.last_run: Optional[float] = None
        self.runs = 0
        self.errors = 0

    def due(self, now: float) -> bool:
        return self.interval > 0 and now >= self.next_due

    def run(self, now: float) -> None:
        try:
            self.callback()
            self.runs += 1
        except Exception:
            self.errors += 1
        finally:
            self.last_run = now
            self.next_due = now + self.interval


class Scheduler:
    """Runs periodic engines on a background timer thread."""

    def __init__(self, engine_registry: Any = None) -> None:
        self._engine_registry = engine_registry
        self._scheduled: Dict[str, ScheduledEngine] = {}
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

    def add_engine(self, engine_id: str, callback: Callable[[], None], cadence: str) -> None:
        with self._lock:
            self._scheduled[engine_id] = ScheduledEngine(engine_id, callback, cadence)

    def remove_engine(self, engine_id: str) -> None:
        with self._lock:
            self._scheduled.pop(engine_id, None)

    def scheduled_ids(self) -> list[str]:
        with self._lock:
            return sorted(self._scheduled.keys())

    def _tick(self) -> None:
        now = time.monotonic()
        with self._lock:
            items = list(self._scheduled.values())
        for eng in items:
            if eng.due(now):
                eng.run(now)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="engine-scheduler", daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._tick()
            self._stop.wait(0.1)

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                engine_id: {
                    "cadence": eng.cadence,
                    "interval": eng.interval,
                    "runs": eng.runs,
                    "errors": eng.errors,
                    "last_run": eng.last_run,
                }
                for engine_id, eng in self._scheduled.items()
            }
