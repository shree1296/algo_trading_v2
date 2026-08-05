"""DashboardStatusBuilder — single source for the `data_status` block.

Encapsulates the logic of mapping nullable field values to
"ok" / "pending" / "partial" health indicators.

Keeps the DashboardHeaderService free of this mapping logic
and prevents future duplication when new endpoints need
a data_status block.
"""

import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class DashboardStatusBuilder:
    """Builder for per‑field data health indicators.

    Usage:

        builder = DashboardStatusBuilder()
        builder.add("capital", capital)
        builder.add("dailyPnL", daily_pnl)
        ...
        return builder.build(data_source=data_source, feed_status=feed_status)

    This builder is **not** thread‑safe if reused across requests.
    Always create a new instance per request.
    """

    def __init__(self) -> None:
        self._fields: dict[str, tuple[Any, Callable[[Any], bool]]] = {}

    def add(self, name: str, value: Any, ok_predicate: Optional[Callable[[Any], bool]] = None) -> "DashboardStatusBuilder":
        """Register a field for status computation.

        Args:
            name: Field name (e.g. "capital", "dailyPnL").
            value: The field's value (may be None).
            ok_predicate: Optional custom predicate returning bool.
                          Defaults to ``value is not None``.
        """
        if ok_predicate is None:
            ok_predicate = lambda v: v is not None
        self._fields[name] = (value, ok_predicate)
        return self

    def build(self, data_source: str = "none", feed_status: str = "OFFLINE") -> dict[str, str]:
        """Compute the data_status dictionary.

        Returns a flat dict keyed by field name with values "ok" or "pending",
        plus top‑level "data_source" and "feed_status" passthrough values.
        """
        result: dict[str, str] = {}
        for name, (value, predicate) in self._fields.items():
            try:
                result[name] = "ok" if predicate(value) else "pending"
            except Exception:
                logger.exception("Error evaluating predicate for field '%s'", name)
                result[name] = "pending"
        result["data_source"] = data_source
        result["feed_status"] = feed_status
        return result


# Convenience singleton — matches the pattern used by all other services
dashboard_status_builder = DashboardStatusBuilder()
