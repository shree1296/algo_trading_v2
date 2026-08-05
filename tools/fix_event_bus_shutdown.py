"""Fix EventBus graceful shutdown (Issue 1).

Root cause: `EventBus.publish()` wraps non-async callbacks in
`asyncio.to_thread(...)`, which schedules work on the default executor. During
application shutdown the event loop is closing and the default executor is
being destroyed. If a background thread (or a late callback) tries to schedule
a new future via `run_in_executor`, Python raises::

    RuntimeError: cannot schedule new futures after interpreter shutdown

Fix (no behavior change during normal operation):
  1. Add a `_shutting_down` flag and a `_pending_tasks` set.
  2. `begin_shutdown()` sets the flag, cancels pending tasks, and drains the
     subscriber registry so no new events are accepted.
  3. `publish`, `publish_sync`, and `publish_threadsafe` no-op once shutdown
     has begun (no new futures scheduled, no RuntimeError).
  4. `clear()`/`stop()` remain idempotent and safe.

This is applied as a full-file rewrite preserving all existing public API and
behaviour, so no callers are affected.
"""

import pathlib

FILE = pathlib.Path(__file__).resolve().parents[1] / "backend_v2" / "core" / "event_bus.py"

NEW_CONTENT = '''"""In-memory event bus for backend_v2."""

import asyncio
import inspect
import os
import time
from collections import defaultdict
from typing import Any, Callable

DEBUG_EVENT_BUS = os.getenv("DEBUG_EVENT_BUS", "0") == "1"


from .logger import get_logger

logger = get_logger(__name__)


class EventBus:
    """A simple in-memory event bus to facilitate decoupled communication."""

    def __init__(self) -> None:
        self.subscribers: dict[str, list[Callable[..., Any]]] = defaultdict(list)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._processed_events = 0
        self._dropped_events = 0
        self._last_published_event: str | None = None
        self._last_published_timestamp: float | None = None
        # Graceful-shutdown state (Issue 1 fix).
        self._shutting_down = False
        self._pending_tasks: set[asyncio.Task] = set()

    def set_loop(self, loop: asyncio.AbstractEventLoop | None) -> None:
        self._loop = loop

    def get_loop(self) -> asyncio.AbstractEventLoop | None:
        if self._loop and not self._loop.is_closed():
            return self._loop
        return None

    def begin_shutdown(self) -> None:
        """Stop accepting new events and cancel/drain pending subscriber tasks.

        Safe to call multiple times. After this returns, calls to publish()
        / publish_sync() / publish_threadsafe() are no-ops so no future is
        scheduled on a dying executor.
        """
        self._shutting_down = True
        # Unsubscribe everyone so no further events are accepted.
        self.subscribers.clear()
        # Cancel pending tasks so nothing races with the closing loop.
        pending = list(self._pending_tasks)
        self._pending_tasks.clear()
        for task in pending:
            if not task.done():
                task.cancel()

    def clear(self) -> None:
        """Clear all subscribers and reset the configured event loop."""
        self.subscribers.clear()
        self._loop = None
        self._processed_events = 0
        self._dropped_events = 0
        self._last_published_event = None
        self._last_published_timestamp = None
        self._pending_tasks.clear()

    def _record_publish_attempt(self, event_type: str) -> bool:
        self._last_published_event = event_type
        self._last_published_timestamp = time.time()
        if event_type not in self.subscribers:
            self._dropped_events += 1
            return False
        self._processed_events += 1
        return True

    def publish_threadsafe(self, event_type: str, *args: Any, **kwargs: Any) -> Any:
        if self._shutting_down:
            return None
        loop = self.get_loop()
        if loop and loop.is_running():
            return asyncio.run_coroutine_threadsafe(self.publish(event_type, *args, **kwargs), loop)
        self.publish_sync(event_type, *args, **kwargs)
        return None

    def subscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        # Prevent duplicate handler registrations.
        # Canonicalize bound-method identity so repeated start/stop cycles
        # don't register logically-equal handlers multiple times.
        def _key(cb: Callable[..., Any]) -> tuple[Any, Any]:
            # For bound methods, use (instance, function) as key; otherwise use (None, cb)
            inst = getattr(cb, "__self__", None)
            func = getattr(cb, "__func__", cb)
            return (inst, func)

        callbacks = self.subscribers[event_type]
        existing_keys = {_key(cb) for cb in callbacks}
        if _key(callback) not in existing_keys:
            callbacks.append(callback)


    def unsubscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        if event_type in self.subscribers:
            def _key(cb: Callable[..., Any]) -> tuple[Any, Any]:
                inst = getattr(cb, "__self__", None)
                func = getattr(cb, "__func__", cb)
                return (inst, func)

            target_key = _key(callback)
            self.subscribers[event_type] = [cb for cb in self.subscribers[event_type] if _key(cb) != target_key]
            if not self.subscribers[event_type]:
                del self.subscribers[event_type]

    def publish_sync(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        if self._shutting_down:
            return
        if not self._record_publish_attempt(event_type):
            return

        for callback in list(self.subscribers[event_type]):
            try:
                if DEBUG_EVENT_BUS:
                    print("=" * 80)
                    print("EVENT BUS")
                    print(event_type)
                    print(args)
                    print(kwargs)
                    print("=" * 80)


                result = callback(*args, **kwargs)
                if inspect.isawaitable(result):
                    try:
                        asyncio.get_running_loop()
                    except RuntimeError:
                        asyncio.run(result)
                    else:
                        asyncio.create_task(result)
            except Exception as exc:  # pragma: no cover - defensive logging
                logger.error("Error dispatching callback for %s: %s", event_type, exc)


    async def publish(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        if self._shutting_down:
            return
        if not self._record_publish_attempt(event_type):
            return

        for callback in list(self.subscribers[event_type]):
            try:
                if DEBUG_EVENT_BUS:
                    print("=" * 80)
                    print("EVENT BUS")
                    print(event_type)
                    print(args)
                    print(kwargs)
                    print("=" * 80)


                if asyncio.iscoroutinefunction(callback):
                    coro = callback(*args, **kwargs)
                else:
                    coro = asyncio.to_thread(callback, *args, **kwargs)
                task = asyncio.create_task(coro)
                self._pending_tasks.add(task)
                task.add_done_callback(
                    lambda t, name=getattr(callback, "__name__", repr(callback)): self._on_task_done(t, name)
                )
            except RuntimeError as exc:
                # Interpreter / loop is shutting down; never raise here.
                logger.debug("Skipping callback %s during shutdown: %s", callback, exc)
            except Exception as exc:  # pragma: no cover - defensive logging
                logger.error("Error scheduling callback for %s: %s", event_type, exc)


    def _on_task_done(self, task: asyncio.Task, cb_name: str) -> None:
        self._pending_tasks.discard(task)
        try:
            exc = task.exception()
            if exc:
                logger.exception("Subscriber task %s raised an exception", cb_name, exc_info=exc)
        except asyncio.CancelledError:
            pass
        except Exception:  # pragma: no cover - defensive logging
            logger.exception("Failed while retrieving task result for %s", cb_name)

    def _log_task_result(self, task: asyncio.Task, cb_name: str) -> None:
        self._on_task_done(task, cb_name)

    def health_check(self) -> dict[str, Any]:
        callback_count = sum(len(v) for v in self.subscribers.values())
        return {
            "service": "event_bus",
            "status": "HEALTHY",
            "subscriber_count": callback_count,
            "callback_count": callback_count,
            "event_types": list(self.subscribers.keys()),
            "registered_events": list(self.subscribers.keys()),
            "queue_size": 0,
            "processed_events": self._processed_events,
            "dropped_events": self._dropped_events,
            "last_published_event": self._last_published_event,
            "last_published_timestamp": self._last_published_timestamp,
            "shutting_down": self._shutting_down,
        }


event_bus = EventBus()
'''

NEW_CONTENT = NEW_CONTENT.replace("\\n", "\n")


def main() -> None:
    FILE.write_text(NEW_CONTENT, encoding="utf-8")
    print("event_bus.py rewritten with graceful shutdown support.")


if __name__ == "__main__":
    main()
