"""In-memory event bus for backend_v2."""

import asyncio
import inspect
import os
import time
from collections import defaultdict
from functools import partial
from typing import Any, Callable, Optional

DEBUG_EVENT_BUS = os.getenv("DEBUG_EVENT_BUS", "0") == "1"

from .logger import get_logger

logger = get_logger(__name__)


class EventBus:
    """A simple in-memory event bus to facilitate decoupled communication."""

    def __init__(self) -> None:
        self.subscribers: dict[str, list[Callable[..., Any]]] = defaultdict(list)
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._processed_events = 0
        self._dropped_events = 0          # events with no subscribers
        self._handled_events = 0           # events with at least one subscriber
        self._ignored_events = 0           # events skipped during shutdown
        self._last_published_event: Optional[str] = None
        self._last_published_timestamp: Optional[float] = None
        # Graceful-shutdown state
        self._shutting_down = False
        self._pending_tasks: set[asyncio.Task] = set()
        # Concurrency limit for subscriber tasks (Fix 6)
        self._semaphore = asyncio.Semaphore(100)
        # Subscriber timeout (Fix 7)
        self._subscriber_timeout = 5.0

    def set_loop(self, loop: asyncio.AbstractEventLoop | None) -> None:
        self._loop = loop

    def get_loop(self) -> asyncio.AbstractEventLoop | None:
        if self._loop and not self._loop.is_closed():
            return self._loop
        return None

    async def shutdown(self) -> None:
        """Stop accepting new events and cancel/drain pending subscriber tasks."""
        self._shutting_down = True
        # Unsubscribe everyone so no further events are accepted.
        self.subscribers.clear()
        # Cancel pending tasks and wait for them to complete
        pending = list(self._pending_tasks)
        if pending:
            for task in pending:
                if not task.done():
                    task.cancel()
            # Wait for all tasks to finish, ignoring exceptions
            await asyncio.gather(*pending, return_exceptions=True)
        self._pending_tasks.clear()

    def begin_shutdown(self) -> None:
        """Initiate shutdown (sync wrapper)."""
        self._shutting_down = True
        loop = self.get_loop()
        if loop and loop.is_running():
            # Schedule shutdown asynchronously
            asyncio.run_coroutine_threadsafe(self.shutdown(), loop)
        else:
            # Fallback: clear subscribers and tasks without waiting
            self.subscribers.clear()
            for task in list(self._pending_tasks):
                if not task.done():
                    task.cancel()
            self._pending_tasks.clear()

    def clear(self) -> None:
        """Clear all subscribers and reset state."""
        self.subscribers.clear()
        self._loop = None
        self._processed_events = 0
        self._dropped_events = 0
        self._handled_events = 0
        self._ignored_events = 0
        self._last_published_event = None
        self._last_published_timestamp = None
        self._pending_tasks.clear()

    def _record_publish_attempt(self, event_type: str) -> bool:
        self._last_published_event = event_type
        self._last_published_timestamp = time.time()
        if event_type not in self.subscribers:
            self._dropped_events += 1
            return False
        self._handled_events += 1
        return True

    def publish_threadsafe(self, event_type: str, *args: Any, **kwargs: Any) -> Any:
        if self._shutting_down:
            self._ignored_events += 1
            return None
        loop = self.get_loop()
        if loop and loop.is_running():
            return asyncio.run_coroutine_threadsafe(
                self.publish(event_type, *args, **kwargs), loop
            )
        self.publish_sync(event_type, *args, **kwargs)
        return None

    def subscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        # Prevent duplicate handler registrations using (instance, func) key
        def _key(cb: Callable[..., Any]) -> tuple[Any, Any]:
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
            self.subscribers[event_type] = [
                cb for cb in self.subscribers[event_type] if _key(cb) != target_key
            ]
            if not self.subscribers[event_type]:
                del self.subscribers[event_type]

    def publish_sync(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        if self._shutting_down:
            self._ignored_events += 1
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
                    loop = self.get_loop()
                    if loop and loop.is_running():
                        # Schedule in the existing loop
                        asyncio.run_coroutine_threadsafe(result, loop)
                    else:
                        # Fallback: create a new loop (rare, but safe)
                        asyncio.run(result)
            except Exception as exc:
                logger.error("Error dispatching callback for %s: %s", event_type, exc)

    async def publish(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        if self._shutting_down:
            self._ignored_events += 1
            return
        if not self._record_publish_attempt(event_type):
            return

        # Capture subscribers list to avoid mutation during iteration
        subscribers = list(self.subscribers[event_type])

        # Use a semaphore to limit concurrency (Fix 6)
        async with self._semaphore:
            tasks = []
            for callback in subscribers:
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
                        # Run sync callbacks in thread pool
                        coro = asyncio.to_thread(callback, *args, **kwargs)

                    # Wrap with timeout (Fix 7)
                    task = asyncio.create_task(
                        asyncio.wait_for(coro, timeout=self._subscriber_timeout)
                    )
                    # Add done callback with partial (Fix 4)
                    task.add_done_callback(
                        partial(
                            self._on_task_done,
                            cb_name=getattr(callback, "__name__", repr(callback))
                        )
                    )
                    self._pending_tasks.add(task)
                    tasks.append(task)
                except RuntimeError as exc:
                    # Interpreter / loop is shutting down
                    logger.debug("Skipping callback %s during shutdown: %s", callback, exc)
                except Exception as exc:
                    logger.error("Error scheduling callback for %s: %s", event_type, exc)

            # Wait for all tasks (they are already running)
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

    def _on_task_done(self, task: asyncio.Task, cb_name: str) -> None:
        self._pending_tasks.discard(task)
        try:
            exc = task.exception()
            if exc:
                if isinstance(exc, asyncio.TimeoutError):
                    logger.warning("Subscriber task %s timed out after %s seconds", cb_name, self._subscriber_timeout)
                else:
                    logger.exception("Subscriber task %s raised an exception", cb_name, exc_info=exc)
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Failed while retrieving task result for %s", cb_name)

    def health_check(self) -> dict[str, Any]:
        callback_count = sum(len(v) for v in self.subscribers.values())
        return {
            "service": "event_bus",
            "status": "HEALTHY",
            "subscriber_count": callback_count,
            "event_types": list(self.subscribers.keys()),
            "queue_size": len(self._pending_tasks),
            "processed_events": self._processed_events,
            "handled_events": self._handled_events,
            "dropped_events": self._dropped_events,
            "ignored_events": self._ignored_events,
            "last_published_event": self._last_published_event,
            "last_published_timestamp": self._last_published_timestamp,
            "shutting_down": self._shutting_down,
        }


event_bus = EventBus()