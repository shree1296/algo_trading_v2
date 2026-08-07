"""Enterprise Event Bus — partitioning strategy.

Deterministic partition assignment by aggregate root.

Ownership: Event Bus.
"""

from __future__ import annotations

import hashlib
from typing import Any


def partition_for(aggregate_root: str, num_partitions: int = 16) -> int:
    """Deterministic partition index for an aggregate root."""
    if num_partitions <= 1:
        return 0
    digest = hashlib.sha256(aggregate_root.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % num_partitions
