"""Enterprise Event Bus — retry policy.

Owns retry/backoff policy for consumer delivery.

Ownership: Event Bus.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional


class RetryPolicy:
    """Deterministic retry with exponential backoff and max attempts."""

    def __init__(self, max_attempts: int = 3, base_delay_ms: float = 50.0, factor: float = 2.0) -> None:
        self.max_attempts = max_attempts
        self.base_delay_ms = base_delay_ms
        self.factor = factor

    def delay_ms(self, attempt: int) -> float:
        """Delay before retry for a 1-based attempt number."""
        return self.base_delay_ms * (self.factor ** (attempt - 1))

    def should_retry(self, attempt: int) -> bool:
        return attempt < self.max_attempts

    def to_dict(self) -> Dict[str, Any]:
        return {
            "max_attempts": self.max_attempts,
            "base_delay_ms": self.base_delay_ms,
            "factor": self.factor,
        }
