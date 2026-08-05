"""Option chain contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class OptionChain:
    """Placeholder option chain container."""

    symbol: str
    contracts: list[dict[str, Any]] = field(default_factory=list)
