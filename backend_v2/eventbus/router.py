"""Enterprise Event Bus — routing.

Routes an envelope to subscribed consumers. Route is deterministic per topic.

Ownership: Event Bus.
"""

from __future__ import annotations

from typing import Any, List

from .envelope import EventEnvelope
from .subscriptions import SubscriptionRegistry


class Router:
    """Resolves consumers for an event topic."""

    def __init__(self, subscriptions: SubscriptionRegistry) -> None:
        self._subs = subscriptions

    def route(self, envelope: EventEnvelope) -> List[Any]:
        return self._subs.subscribers(envelope.event_type)
