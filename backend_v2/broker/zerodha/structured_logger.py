"""Broker-specific structured JSON logger.

Does **not** modify the global logging configuration.  Instead it provides
a standalone logger that emits JSON lines for broker operations.

Usage::

    logger = get_broker_logger()
    logger.info("place_order", extra={"symbol": "NIFTY", "quantity": 50})
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from backend_v2.broker.zerodha.trace_context import TraceContext

_BROKER_LOGGER_NAME = "broker.zerodha"


def get_broker_logger() -> logging.Logger:
    """Return a broker-specific JSON logger.

    The logger is configured once and cached.  It emits one JSON object per
    line with keys: ``timestamp``, ``level``, ``logger``, ``trace_id``,
    ``message``, and any extra fields passed via ``extra``.
    """
    logger = logging.getLogger(_BROKER_LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(_JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


class _JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "trace_id": TraceContext.get() or "",
            "message": record.getMessage(),
        }
        # Merge any extra fields passed via the ``extra`` dict parameter.
        extra = getattr(record, "extra", None)
        if isinstance(extra, dict):
            payload.update(extra)
        # Include exception info if present
        if record.exc_info and record.exc_info[0] is not None:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)
