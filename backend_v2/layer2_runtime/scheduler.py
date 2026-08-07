"""Canonical scheduler for Layer 2 Runtime.

This module is the SINGLE scheduler in the project (Single Source of Truth).
It is the union of:

1. The canonical asyncio runtime scheduler (``register_job`` / ``run_job`` /
   ``register_task`` / ``run_every`` / ``pause`` / ``resume`` / ``cancel_all``)
   used by ``SchedulerRuntime``, ``RuntimeManager``, ``heartbeat``,
   ``startup_pipeline`` and ``shutdown_pipeline``.

2. The cadence-driven engine ticker capabilities from the former Phase 2
   engine-framework scheduler: cadence categories (``CADENCE_INTERVALS``),
   ``ScheduledEngine``, and periodic engine tick handling via ``add_engine`` /
   ``remove_engine`` / ``scheduled_ids`` / ``snapshot``.

No other scheduler may exist in the codebase.
"""

from __future__ import annotations

import asyncio
import inspect
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from .service_monitor import ServiceMonitor
from .runtime_state import RuntimeState

#: cadence -> default interval seconds (from governance scheduler_architecture.json)
CADENCE_INTERVALS: Dict[str, float] = {
    "EVENT": 0.0,
    "FAST": 1.0,
    "NORMAL": 15.0,
    "SLOW": 60.0,
}


class ScheduledEngine:
    """A single engine scheduled at a cadence (engine-framework ticker)."""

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
    """Lightweight asyncio scheduler for runtime jobs + periodic engine ticks.

    Runtime jobs are scheduled with ``register_job`` / ``run_every`` and run on
    the asyncio event loop. Engine tickers are registered via ``add_engine`` and
    run on a background daemon thread at a cadence. Both coexist in the single
    canonical scheduler owned by Layer 2.
    """

    def __init__(self, monitor: ServiceMonitor | None = None, runtime_state: RuntimeState | None = None) -> None:
        self._tasks: dict[str, asyncio.Task] = {}
        self._paused = False
        self._started = False
        self._stop_event = asyncio.Event()
        self.monitor = monitor
        self.runtime_state = runtime_state
        self.status = "NOT_STARTED"
        self._jobs: dict[str, dict[str, Any]] = {}
        self._deferred_tasks: dict[str, tuple[Callable[..., Any], int | None, int, int | None]] = {}
        # Engine ticker (cadence) state.
        self._scheduled: Dict[str, ScheduledEngine] = {}
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

    # ── Runtime asyncio job API ────────────────────────────────────────────
    def register_job(self, name: str, coro: Callable[..., Any], interval: int | None = None, depends_on: list[str] | None = None, retry: int = 0, timeout: int | None = None) -> None:
        if name in self._jobs:
            raise ValueError(f"Task '{name}' already registered")

        self._jobs[name] = {
            "coro": coro,
            "interval": interval,
            "depends_on": list(depends_on or []),
            "retry": retry,
            "timeout": timeout,
        }
        self._deferred_tasks[name] = (coro, interval, retry, timeout)

        if self._started:
            self._start_job(name, coro, interval=interval, retry=retry, timeout=timeout)

    def register_task(self, name: str, coro: Callable[..., Any], interval: int | None = None) -> None:
        self.register_job(name, coro, interval=interval)

    def start(self) -> None:
        if self._started:
            return

        self._started = True
        self._paused = False
        self._stop_event.clear()
        for name, job in self._jobs.items():
            if job["interval"] is None:
                continue
            self._start_job(name, job["coro"], interval=job["interval"], retry=job.get("retry", 0), timeout=job.get("timeout"))

        self.status = "RUNNING"
        if self.runtime_state:
            self.runtime_state.scheduler_status = "RUNNING"
            self.runtime_state.touch()

    def _start_job(self, name: str, coro: Callable[..., Any], interval: int | None = None, retry: int = 0, timeout: int | None = None) -> None:
        if name in self._tasks:
            return
        self._register_task(name, coro, interval=interval, retry=retry, timeout=timeout)

    def _register_task(self, name: str, coro: Callable[..., Any], interval: int | None = None, retry: int = 0, timeout: int | None = None) -> None:
        async def task_loop() -> None:
            while not self._stop_event.is_set():
                if self._paused:
                    await asyncio.sleep(1)
                    continue
                await self._run_once(coro, retry=retry, timeout=timeout)
                if interval is None:
                    return
                await asyncio.sleep(interval)

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop is not None:
            task = asyncio.create_task(task_loop())
            self._tasks[name] = task
        self.status = "RUNNING"
        if self.runtime_state:
            self.runtime_state.scheduler_status = "RUNNING"
            self.runtime_state.touch()

    async def _run_once(self, coro: Callable[..., Any], retry: int = 0, timeout: int | None = None) -> None:
        attempts = retry + 1
        for attempt in range(attempts):
            try:
                if timeout is not None:
                    result = coro()
                    if inspect.isawaitable(result):
                        await asyncio.wait_for(result, timeout=timeout)
                else:
                    result = coro()
                    if inspect.isawaitable(result):
                        await result
                return
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if attempt == attempts - 1:
                    if self.monitor:
                        self.monitor.record_error("scheduler", exc)
                    raise

    async def run_job(self, name: str) -> None:
        job = self._jobs.get(name)
        if job is None:
            return

        deps = job.get("depends_on", []) or []
        for dep in deps:
            if dep in self._jobs:
                await self.run_job(dep)
        await self._run_once(job["coro"], retry=job.get("retry", 0), timeout=job.get("timeout"))

    def run_every(self, name: str, coro: Callable[..., Any], seconds: int) -> None:
        if seconds <= 0:
            raise ValueError("Interval must be a positive integer")
        self.register_task(name, coro, interval=seconds)

    def remove_task(self, name: str) -> None:
        if name not in self._tasks:
            return
        task = self._tasks.pop(name)
        task.cancel()
        self._update_status()

    def cancel(self, name: str) -> None:
        self.remove_task(name)

    def cancel_all(self) -> None:
        self._stop_event.set()
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        for name in list(self._tasks.keys()):
            self.remove_task(name)
        self._started = False
        self._paused = False
        self.status = "STOPPED"
        if self.runtime_state:
            self.runtime_state.scheduler_status = "STOPPED"
            self.runtime_state.touch()

    def pause(self) -> None:
        self._paused = True
        self.status = "PAUSED"
        if self.runtime_state:
            self.runtime_state.scheduler_status = "PAUSED"
            self.runtime_state.touch()

    def resume(self) -> None:
        if not self._started:
            self.start()
            return

        self._paused = False
        self.status = "RUNNING"
        if self.runtime_state:
            self.runtime_state.scheduler_status = "RUNNING"
            self.runtime_state.touch()

    def _update_status(self) -> None:
        if self._tasks or self._scheduled:
            self.status = "RUNNING"
        else:
            self.status = "STOPPED"
        if self.runtime_state:
            self.runtime_state.scheduler_status = self.status
            self.runtime_state.touch()

    def stop(self) -> None:
        self.cancel_all()

    @property
    def is_running(self) -> bool:
        return self._started and not self._paused and (bool(self._tasks) or bool(self._scheduled)) and not self._stop_event.is_set()

    def get_status(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "task_count": len(self._tasks),
            "paused": self._paused,
            "jobs": list(self._jobs.keys()),
        }

    # ── Engine ticker (cadence) API ───────────────────────────────────────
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

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._tick()
            self._stop.wait(0.1)

    def start_tickers(self) -> None:
        """Start the background cadence engine-ticker thread (idempotent)."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="engine-scheduler", daemon=True)
        self._thread.start()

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
