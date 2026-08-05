from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .ast_parser import PublisherInfo, SubscriberInfo


@dataclass
class EventRegistry:
    # event_name -> publishers/subscribers
    publishers: Dict[str, List[PublisherInfo]] = field(default_factory=dict)
    subscribers: Dict[str, List[SubscriberInfo]] = field(default_factory=dict)

    def add_publisher(self, info: PublisherInfo) -> None:
        self.publishers.setdefault(info.event_name, []).append(info)

    def add_subscriber(self, info: SubscriberInfo) -> None:
        self.subscribers.setdefault(info.subscribed_event, []).append(info)

    def all_events(self) -> set[str]:
        return set(self.publishers.keys()) | set(self.subscribers.keys())


def build_registry(publishers: List[PublisherInfo], subscribers: List[SubscriberInfo]) -> EventRegistry:
    reg = EventRegistry()
    for p in publishers:
        reg.add_publisher(p)
    for s in subscribers:
        reg.add_subscriber(s)
    return reg

