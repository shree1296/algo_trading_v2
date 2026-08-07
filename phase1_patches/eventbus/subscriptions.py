"""Enterprise Event Bus — subscription registry with per-subscription health.

Owns the set of consumers per topic and exposes per-subscription health so
the bus can surface subscription coverage to observability.

Ownership: Event Bus.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any, Callable, DefaultDict, Dict, List, Optional


class SubscriptionRegistry:
    """Thread-safe topic -> consumers registry.

    Consumers are identified by a stable (instance, function) key to avoid
    duplicate registration, mirroring the legacy bus behaviour.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._subs: DefaultDict[str, Dict[str, Callable[..., Any]]] = defaultdict(dict)
        self._labels: DefaultDict[str, Dict[str, str]] = defaultdict(dict)

    @staticmethod
    def _key(cb: Callable[..., Any]) -> str:
        inst = getattr(cb, "__self__", None)
        func = getattr(cb, "__func__", cb)
        return f"{id(inst) if inst is not None else 'static'}:{id(func)}"

    def subscribe(self, topic: str, callback: Callable[..., Any], label: Optional[str] = None) -> None:
        with self._lock:
            key = self._key(callback)
            self._subs[topic][key] = callback
            self._labels[topic][key] = label or getattr(callback, "__name__", repr(callback))

    def unsubscribe(self, topic: str, callback: Callable[..., Any]) -> None:
        with self._lock:
            self._subs[topic].pop(self._key(callback), None)
            self._labels[topic].pop(self._key(callback), None)
            if not self._subs[topic]:
                self._subs.pop(topic, None)
                self._labels.pop(topic, None)

    def subscribers(self, topic: str) -> List[Callable[..., Any]]:
        with self._lock:
            return list(self._subs.get(topic, {}).values())

    def labels(self, topic: str) -> List[str]:
        with self._lock:
            return list(self._labels.get(topic, {}).values())

    def topics(self) -> List[str]:
        with self._lock:
            return list(self._subs.keys())

    def total_subscribers(self) -> int:
        with self._lock:
            return sum(len(v) for v in self._subs.values())

    def topic_health(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return {
                topic: {
                    "subscriber_count": len(cbs),
                    "subscribers": list(self._labels.get(topic, {}).values()),
                }
                for topic, cbs in self._subs.items()
            }

    def clear(self) -> None:
        with self._lock:
            self._subs.clear()
            self._labels.clear()
