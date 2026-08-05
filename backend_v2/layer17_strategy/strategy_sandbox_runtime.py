from __future__ import annotations

import inspect
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class SandboxContext:
    """Execution context provided to strategies during sandboxed evaluation."""

    def __init__(self, strategy_name: str, event: dict[str, Any]) -> None:
        self.strategy_name = strategy_name
        self.event = event
        self.state: dict[str, Any] = {}
        self.metadata: dict[str, Any] = {"strategy": strategy_name}


class StrategySandboxRuntime:
    """Execute strategies in an isolated thread with timeout and error containment."""

    def __init__(
        self,
        strategy_registry: Any | None = None,
        replay_runtime: Any | None = None,
        replay_market_feed: Any | None = None,
        event_bus_instance: Any | None = None,
        timeout_seconds: float = 1.0,
    ) -> None:
        self.strategy_registry = strategy_registry
        self.replay_runtime = replay_runtime
        self.replay_market_feed = replay_market_feed
        self.bus = event_bus_instance or event_bus
        self.timeout_seconds = timeout_seconds
        self._started = False
        self._lock = threading.RLock()
        self.runtime_state: dict[str, Any] = {
            "status": "idle",
            "events_seen": 0,
            "last_event": None,
            "executions": 0,
            "strategies": 0,
        }
        self._execution_history: list[dict[str, Any]] = []

    def start(self) -> dict[str, Any]:
        with self._lock:
            if not self._started:
                self._started = True
                self._subscribe()
            self.runtime_state["status"] = "running"
            self.runtime_state["events_seen"] = 0
            self.runtime_state["last_event"] = None
            self.runtime_state["executions"] = 0
            self.runtime_state["strategies"] = len(self._registered_strategy_names())
            return self.get_state()

    def stop(self) -> dict[str, Any]:
        with self._lock:
            self._started = False
            self.runtime_state["status"] = "stopped"
            return self.get_state()

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            state = dict(self.runtime_state)
            state["execution_history"] = list(self._execution_history[-5:])
            return state

    def _subscribe(self) -> None:
        self.bus.subscribe("TICK_UPDATE_EVENT", self.handle_event)
        self.bus.subscribe("REPLAY_STARTED", self.handle_event)
        self.bus.subscribe("REPLAY_FINISHED", self.handle_event)

    def handle_event(self, payload: Any = None, **kwargs: Any) -> None:
        event = payload if isinstance(payload, dict) else kwargs
        if event is None:
            event = {}
        with self._lock:
            self.runtime_state["events_seen"] += 1
            self.runtime_state["last_event"] = event
        self.execute_registered_strategies(event)

    def execute_registered_strategies(self, event: dict[str, Any]) -> list[dict[str, Any]]:
        if not self._started:
            self.start()
        strategies = self._registered_strategy_entries()
        results: list[dict[str, Any]] = []
        for strategy in strategies:
            result = self.execute_strategy(strategy["name"], event)
            results.append(result)
        return results

    def execute_strategy(self, strategy_name: str, event: dict[str, Any]) -> dict[str, Any]:
        if self.strategy_registry is None:
            return {"strategy": strategy_name, "status": "skipped", "reason": "no_registry"}

        strategy_entry = self.strategy_registry.load_strategy(strategy_name)
        if strategy_entry is None:
            return {"strategy": strategy_name, "status": "skipped", "reason": "not_found"}

        handler = strategy_entry.get("handler")
        if handler is None:
            return {"strategy": strategy_name, "status": "skipped", "reason": "no_handler"}

        sandbox = SandboxContext(strategy_name=strategy_name, event=event)
        started_at = time.perf_counter()
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(self._invoke_handler, handler, event, sandbox)
            try:
                result = future.result(timeout=self.timeout_seconds)
                status = "completed"
                error = None
                error_type = None
            except TimeoutError:
                status = "timed_out"
                result = None
                error = "strategy execution timed out"
                error_type = "TimeoutError"
            except Exception as exc:  # pragma: no cover - defensive path
                status = "failed"
                result = None
                error = str(exc)
                error_type = exc.__class__.__name__

        duration = round(time.perf_counter() - started_at, 6)
        execution_result = {
            "strategy": strategy_name,
            "status": status,
            "result": result,
            "sandbox_state": dict(sandbox.state),
            "metadata": dict(sandbox.metadata),
            "duration_seconds": duration,
            "error": error,
            "error_type": error_type,
            "event": event,
        }
        with self._lock:
            self.runtime_state["executions"] += 1
            self._execution_history.append(execution_result)
        return execution_result

    def _invoke_handler(self, handler: Any, event: dict[str, Any], sandbox: SandboxContext) -> Any:
        signature = inspect.signature(handler)
        if "sandbox" in signature.parameters:
            return handler(event, sandbox=sandbox)
        return handler(event)

    def _registered_strategy_names(self) -> list[str]:
        if self.strategy_registry is None:
            return []
        try:
            return [name for name in self.strategy_registry.list_strategies().keys()]
        except Exception:
            return []

    def _registered_strategy_entries(self) -> list[dict[str, Any]]:
        if self.strategy_registry is None:
            return []
        try:
            values = self.strategy_registry.list_strategies().values()
            return list(values)
        except Exception:
            return []
