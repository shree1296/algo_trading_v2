"""Trading signal contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Signal:
    """Trading signal with optional rejection metadata.

    ``confirmed`` is an observability flag that marks whether the signal
    passed all upstream confirmation gates (risk filter + confirmation engine
    + entry/exit thresholds). It carries NO trading logic of its own — it is
    a pure projection of whether a valid, actionable BUY/SELL signal was
    produced (as opposed to a NEUTRAL/no-trade decision).

    ``trace_id`` and ``signal_version`` are observability metadata to support
    end-to-end pipeline traceability.
    """

    symbol: str
    action: str = "hold"
    strength: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    instrument: dict[str, Any] | None = None
    confirmed: bool = False
    trace_id: str | None = None
    signal_version: str = "1.0"
