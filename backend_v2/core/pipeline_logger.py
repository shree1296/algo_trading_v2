"""Structured pipeline logger for backend_v2.

This module exposes `PipelineLogger` with a simple in-memory record list and
helpers for emitting structured events. It also subscribes to the existing
`event_bus` and maps several runtime events to canonical pipeline events so
tests can assert observability without instrumenting every module.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from backend_v2.core import pipeline_events as events
from backend_v2.core.event_bus import event_bus

logger = logging.getLogger("pipeline")
logger.addHandler(logging.NullHandler())


class PipelineLogger:
    """Simple structured pipeline logger.

    - `records` holds emitted structured logs (list[dict])
    - `log()` appends a structured record and emits via standard logger
    """

    records: list[dict[str, Any]] = []
    _seen_keys: set = set()

    @classmethod
    def clear(cls) -> None:
        cls.records.clear()
        cls._seen_keys = set()

    @classmethod
    def log(cls, *, execution_id: str | None = None, stage: str | None = None, event: str = "", status: str | None = None, payload: dict | None = None) -> None:
        rec = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "execution_id": execution_id,
            "stage": stage,
            "event": event,
            "status": status,
            "payload": payload or {},
        }
        # Dedupe within this capture session: ensure each (event,stage,symbol) is recorded once
        try:
            key = (event, stage, rec.get("payload", {}).get("symbol"))
            if key in cls._seen_keys:
                return
            cls._seen_keys.add(key)
        except Exception:
            logger.exception("P3-1: suppressed exception in pipeline_logger.py:53 function=<module>")
        cls.records.append(rec)
        try:
            logger.info(json.dumps(rec, default=str))
        except Exception:
            logger.info(str(rec))

    @classmethod
    def log_event(cls, event: str, **kw) -> None:
        cls.log(event=event, **kw)


# Map existing runtime events to canonical pipeline events.
# This lets us capture observability without editing many modules.
_MAPPING = {
    # Only map feature vector updates automatically; other canonical events
    # are emitted explicitly by the pipeline instrumentation to guarantee
    # one-per-run semantics and avoid duplication.
    "FEATURE_VECTOR_UPDATED_EVENT": (events.FEATURE_VECTOR_UPDATED_EVENT, "Layer4"),
}

_SUBSCRIPTIONS: dict[str, Callable[..., Any]] = {}


def _handle_raw_event(payload: dict | Any, event_name: str) -> None:
    mapped = _MAPPING.get(event_name)
    if not mapped:
        return
    canonical, stage = mapped
    # try to pull an execution_id or symbol from payload
    exec_id = None
    try:
        if isinstance(payload, dict):
            exec_id = payload.get("execution_id") or payload.get("order_id") or payload.get("metadata", {}).get("execution_id")
    except Exception:
        exec_id = None
    PipelineLogger.log_event(event=canonical, stage=stage, execution_id=exec_id, payload=payload)


def _get_subscription_callback(src: str) -> Callable[..., Any]:
    if src not in _SUBSCRIPTIONS:
        def _cb(payload, _src=src):
            _handle_raw_event(payload, _src)

        _SUBSCRIPTIONS[src] = _cb
    return _SUBSCRIPTIONS[src]


# Subscribe to the event bus for a set of raw events
def _subscribe_mappings() -> None:
    for src in list(_MAPPING.keys()):
        callback = _get_subscription_callback(src)
        try:
            event_bus.subscribe(src, callback)
        except Exception:
            # event_bus may not be ready during import in some tests; ignore
            logger.exception("P3-1: suppressed exception in pipeline_logger.py:108 function=<module>")


def resubscribe_mappings() -> None:
    """Re-register canonical pipeline event subscriptions after EventBus reset."""
    _subscribe_mappings()


# eagerly subscribe on import
_subscribe_mappings()
