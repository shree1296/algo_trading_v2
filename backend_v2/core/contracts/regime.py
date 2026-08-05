"""Market regime contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Regime:
    """Placeholder market regime descriptor."""

    name: str = "unknown"
    confidence: float = 0.0
