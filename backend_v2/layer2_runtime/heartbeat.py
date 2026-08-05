from __future__ import annotations

import asyncio
import time
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import event_bus
from backend_v2.layer2_runtime.service_monitor import ServiceMonitor
from backend_v2.layer2_runtime.runtime_state import RuntimeState


class Heartbeat:
    """Heartbeat service for runtime orchestration."""

    def __init__(self, container: DependencyContainer, interval: int = 5) -> None:
        self.container = container
        self.interval = interval
        self._task: asyncio.Task | None = None
        self.running = False
        self.last_run: float | None = None
        self.errors: list[str] = []
        self.monitor = container.resolve("service_monitor")
        self.runtime_state = container.resolve("runtime_state")
        self.event_bus = container.resolve("event_bus") or event_bus

    def start(self) -> None:
        if self.running:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return

        self._task = loop.create_task(self._run())
        self.running = True
        if self.runtime_state:
            self.runtime_state.heartbeat_status = "RUNNING"
            self.runtime_state.touch()
        if self.monitor:
            self.monitor.update_status("Heartbeat", "RUNNING")

    async def _run(self) -> None:
        while self.running:
            self._publish()
            await asyncio.sleep(self.interval)

    def _publish(self) -> None:
        self.last_run = time.time()
        if self.monitor:
            self.monitor.record_heartbeat("Heartbeat")

        payload = {
            "timestamp": self.last_run,
            "runtime_mode": self.runtime_state.runtime_mode if self.runtime_state else "UNKNOWN",
            "market_feed_running": bool(self.container.resolve("market_feed")) and getattr(self.container.resolve("market_feed"), "running", False),
            "client_websocket_count": len(getattr(self.container.resolve("client_websocket"), "clients", [])) if self.container.resolve("client_websocket") else 0,
            "cache_count": self.container.resolve("market_cache").get_count() if self.container.resolve("market_cache") else 0,
            "event_bus_subscribers": len(self.event_bus.subscribers) if self.event_bus else 0,
            "overall_health": self.runtime_state.overall_health if self.runtime_state else "UNKNOWN",
        }

        try:
            if self.event_bus:
                self.event_bus.publish_threadsafe("HEARTBEAT", **payload)
        except Exception as exc:
            self.errors.append(repr(exc))
            if self.monitor:
                self.monitor.record_error("Heartbeat", exc)

    def stop(self) -> None:
        self.running = False
        if self._task:
            self._task.cancel()
            self._task = None
        if self.runtime_state:
            self.runtime_state.heartbeat_status = "STOPPED"
            self.runtime_state.touch()
        if self.monitor:
            self.monitor.update_status("Heartbeat", "STOPPED")

    async def stop_async(self) -> None:
        self.stop()
        if self._task is not None:
            try:
                await asyncio.wait_for(self._task, timeout=2)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass

    @property
    def is_running(self) -> bool:
        return bool(self.running and self._task is not None and not self._task.done())

    def get_status(self) -> dict[str, Any]:
        return {
            "running": self.running,
            "last_run": self.last_run,
            "errors": list(self.errors),
        }
