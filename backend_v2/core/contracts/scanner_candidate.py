"""Scanner candidate contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ScannerCandidate:
    """Placeholder scan candidate record."""

    symbol: str
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    instrument: dict[str, Any] | None = None
