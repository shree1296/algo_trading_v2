"""CapitalManager — Layer 19 canonical owner of capital allocation state.

Wraps the CapitalEngine and exposes:
  - ``allocate(...)`` -> immutable CapitalAllocationResult (typed inter-layer contract)
  - ``optimize(...)``  -> legacy rich dict (backward compatible)
  - ``max_exposure``   -> canonical exposure ceiling (max_capital * max_exposure_pct)
  - ``to_dict()``      -> projection for dashboard / audit
"""

from __future__ import annotations

from typing import Any

from .capital_engine import CapitalEngine
from .capital_registry import CapitalRegistry
from .capital_result import CapitalAllocationResult


class CapitalManager:
    """Manage capital optimization state and event interaction (Layer 19)."""

    def __init__(
        self,
        repository: Any | None = None,
        engine: CapitalEngine | None = None,
        bus: Any | None = None,
        max_capital: float | None = None,
        max_exposure_pct: float = 0.80,
    ) -> None:
        self.repository = repository
        self.engine = engine or CapitalEngine(
            max_capital=max_capital,
            max_exposure_pct=max_exposure_pct,
        )
        self.bus = bus
        self.max_capital = max_capital if max_capital is not None else self.engine.max_capital
        self.max_exposure_pct = max_exposure_pct

    # ------------------------------------------------------------------
    # Canonical typed entry point (Layer 19 -> Layer 8)
    # ------------------------------------------------------------------
    def allocate(
        self,
        payload: dict[str, Any] | None,
        trace_id: str | None = None,
        market_session: str = "UNKNOWN",
        symbol: str | None = None,
        action: str | None = None,
    ) -> CapitalAllocationResult:
        return self.engine.allocate(
            payload,
            trace_id=trace_id,
            market_session=market_session,
            symbol=symbol,
            action=action,
        )

    # ------------------------------------------------------------------
    # Canonical exposure ceiling
    # ------------------------------------------------------------------
    @property
    def max_exposure(self) -> float:
        """Absolute max total exposure (max_capital * max_exposure_pct)."""
        base = self.max_capital if self.max_capital is not None else 0.0
        return round(base * self.max_exposure_pct, 3)

    # ------------------------------------------------------------------
    # Legacy entry point (backward compatible)
    # ------------------------------------------------------------------
    def optimize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        result = self.engine.process(payload)
        if self.repository is not None and result.get("valid"):
            self.repository.save_capital_plan(result)
        return result

    def register(self, registry: CapitalRegistry) -> None:
        registry.register("Layer19 CapitalManager", self)

    # ------------------------------------------------------------------
    # Projection for dashboard / audit
    # ------------------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "max_capital": self.max_capital,
            "max_exposure": self.max_exposure,
            "max_exposure_pct": self.max_exposure_pct,
        }
