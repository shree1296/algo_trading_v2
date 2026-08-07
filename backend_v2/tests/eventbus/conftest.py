"""Shared fixtures for Phase 1 Enterprise Event Bus tests.

These tests exercise the additive enterprise bus facade with a lightweight
in-memory FakeLegacyBus so they are deterministic, fast, and do not require
the full runtime. The real legacy ``backend_v2.core.event_bus`` is verified
separately by the backward-compatibility test in ``test_bus.py``.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Callable, Dict, List

import pytest


class FakeLegacyBus:
    """Minimal stand-in for the legacy in-memory ``EventBus``.

    Mirrors the subset of the legacy API the enterprise facade uses:
    ``subscribe``, ``unsubscribe``, ``publish``, ``publish_sync``, ``shutdown``.
    """

    def __init__(self) -> None:
        self.subscribers: Dict[str, List[Callable[..., Any]]] = defaultdict(list)
        self.delivered: List[tuple] = []
        self.shutdown_called = False

    def subscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        if callback not in self.subscribers[event_type]:
            self.subscribers[event_type].append(callback)

    def unsubscribe(self, event_type: str, callback: Callable[..., Any]) -> None:
        if callback in self.subscribers[event_type]:
            self.subscribers[event_type].remove(callback)

    def publish(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        self.publish_sync(event_type, *args, **kwargs)

    def publish_sync(self, event_type: str, *args: Any, **kwargs: Any) -> None:
        self.delivered.append((event_type, args, kwargs))
        for cb in list(self.subscribers.get(event_type, [])):
            try:
                result = cb(*args, **kwargs)
                if asyncio.iscoroutine(result):
                    asyncio.get_event_loop().run_until_complete(result)
            except Exception:
                pass

    async def shutdown(self) -> None:
        self.shutdown_called = True
        self.subscribers.clear()


@pytest.fixture
def legacy_bus() -> FakeLegacyBus:
    return FakeLegacyBus()


@pytest.fixture
def event_store_path(tmp_path) -> str:
    return str(tmp_path / "events.jsonl")
