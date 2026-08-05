"""Prediction contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Prediction:
    """Placeholder prediction output."""

    symbol: str
    value: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    instrument: dict[str, Any] | None = None
