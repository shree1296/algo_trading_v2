from __future__ import annotations

import time
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.layer2_runtime.runtime_state import RuntimeState


class RuntimeManager:
    """Orchestrate runtime lifecycle without creating services."""

    def __init__(self, container: DependencyContainer) -> None:
        self.container = container
        self.runtime_state = container.resolve("runtime_state")
        self.scheduler = container.resolve("scheduler")
        self.heartbeat = container.resolve("heartbeat")
        self.service_monitor = container.resolve("service_monitor")
        self.status_value = "NOT_STARTED"

    def initialize(self) -> None:
        if self.status_value != "NOT_STARTED":
            return
        if self.runtime_state:
            self.runtime_state.boot_time = time.time()
            self.runtime_state.runtime_mode = "INITIALIZED"
            self.runtime_state.overall_health = "INITIALIZED"  # Changed from "READY"
            self.runtime_state.touch()
        self.status_value = "READY"
        if self.service_monitor:
            self.service_monitor.update_status("RuntimeManager", "INITIALIZED")  # Changed from "READY"

    def start(self) -> None:
        if self.status_value == "RUNNING":
            return
        if self.scheduler:
            self.scheduler.resume()
        if self.heartbeat:
            self.heartbeat.start()
        self.status_value = "RUNNING"
        if self.runtime_state:
            self.runtime_state.runtime_mode = "RUNNING"
            self.runtime_state.overall_health = "RUNNING"
            self.runtime_state.touch()
        if self.service_monitor:
            self.service_monitor.update_status("RuntimeManager", "RUNNING")

    def pause(self) -> None:
        if self.scheduler:
            self.scheduler.pause()
        self.status_value = "PAUSED"
        if self.runtime_state:
            self.runtime_state.runtime_mode = "PAUSED"
            self.runtime_state.touch()
        if self.service_monitor:
            self.service_monitor.update_status("RuntimeManager", "PAUSED")

    def resume(self) -> None:
        if self.status_value != "PAUSED":
            return
        if self.scheduler:
            self.scheduler.resume()
        if self.heartbeat:
            self.heartbeat.start()
        self.status_value = "RUNNING"
        if self.runtime_state:
            self.runtime_state.runtime_mode = "RUNNING"
            self.runtime_state.touch()
        if self.service_monitor:
            self.service_monitor.update_status("RuntimeManager", "RUNNING")

    def stop(self) -> None:
        if self.heartbeat:
            self.heartbeat.stop()
        if self.scheduler:
            self.scheduler.cancel_all()
        self.status_value = "STOPPED"
        if self.runtime_state:
            self.runtime_state.runtime_mode = "STOPPED"
            self.runtime_state.overall_health = "STOPPED"
            self.runtime_state.touch()
        if self.service_monitor:
            self.service_monitor.update_status("RuntimeManager", "STOPPED")

    def restart(self) -> None:
        if self.service_monitor:
            self.service_monitor.record_restart("RuntimeManager")
        self.stop()
        self.start()

    @property
    def is_running(self) -> bool:
        return self.status_value == "RUNNING"

    def status(self) -> dict[str, Any]:
        return {
            "status": self.status_value,
            "runtime_state": self.runtime_state,
        }