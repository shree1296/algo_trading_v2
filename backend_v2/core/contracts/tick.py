"""Market tick contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Tick:
    """Placeholder market tick payload."""

    symbol: str
    timestamp: str | None = None
    price: float | None = None
    volume: float | None = None
