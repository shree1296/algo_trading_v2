"""Feature vector contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class FeatureVector:
    """Placeholder feature vector for downstream models."""

    values: list[float] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
