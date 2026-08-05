from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .ast_parser import PublisherInfo, SubscriberInfo
from .graph import SimpleDiGraph
from .registry_builder import EventRegistry



@dataclass(frozen=True)
class NodeIds:
    event: str
    callback: str


def build_event_graph(registry: EventRegistry) -> SimpleDiGraph:

    """Construct directed graph:

    publisher -> event -> subscriber

    For simplicity, callbacks are represented as unique nodes by (file:line:callback_name).
    """

    g = SimpleDiGraph()


    def pub_node(p: PublisherInfo) -> str:
        return f"PUB|{p.publisher_file}:{p.publisher_call_site_line}:{p.publisher_class or ''}.{p.publisher_method or ''}"

    def ev_node(event_name: str) -> str:
        return f"EV|{event_name}"

    def sub_node(s: SubscriberInfo) -> str:
        return f"SUB|{s.subscriber_file}:{s.callback_line}:{s.subscriber_class or ''}.{s.subscriber_method or ''}::{s.callback_name}"

    for event_name in sorted(registry.all_events()):
        ev = ev_node(event_name)
        g.add_node(ev, kind="event", event_name=event_name)

        for p in registry.publishers.get(event_name, []):
            pn = pub_node(p)
            g.add_node(pn, kind="publisher", **p.__dict__)
            g.add_edge(pn, ev, rel="publishes")

        for s in registry.subscribers.get(event_name, []):
            sn = sub_node(s)
            g.add_node(sn, kind="subscriber", **s.__dict__)
            g.add_edge(ev, sn, rel="subscribes")

    return g

