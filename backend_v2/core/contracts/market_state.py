"""Market state contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class MarketState:
    """Placeholder representation of the current market state."""

    symbol: str
    regime: str = "unknown"
    metadata: dict[str, Any] = field(default_factory=dict)
