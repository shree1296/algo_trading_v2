"""Trading signal contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Signal:
    """Trading signal with optional rejection metadata."""

    symbol: str
    action: str = "hold"
    strength: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    instrument: dict[str, Any] | None = None
