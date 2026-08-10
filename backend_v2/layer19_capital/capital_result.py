"""CapitalAllocationResult — the ONLY typed contract crossing Layer 19 -> Layer 8.

Layer 19 (single owner of the capital domain) produces this immutable result.
Layer 8 RiskEngine consumes it and validates; it NEVER computes capital metrics.

Field ownership:
  - Layer 19 owns: allocated_capital, capital_deployed, available_capital,
    capital_allocation_percent, position_size, risk_reward_ratio, max_exposure,
    capital_status, calculation_status, reason, trace_id, timestamp,
    market_session, data_source, version.
  - Layer 8 owns: risk_score, spread_ok, liquidity_ok, capital_ok, approval, stoploss.

Semantics (approved Option C):
  - position_size   = QUANTITY (units / contracts / shares)
  - capital_deployed = quantity * entry (monetary notional exposed to the market)

Rule (never fabricate data): when any authoritative input is unavailable, the
corresponding numeric field is ``None`` and ``calculation_status`` is set to a
non-SUCCESS code (MARKET_CLOSED / NO_OPTION_CHAIN / NO_LIVE_PRICE /
INSUFFICIENT_HISTORY / INVALID_INPUT / CAPITAL_NOT_AVAILABLE / NOT_COMPUTED).
A value is never invented (no silent 0.0).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


# ---------------------------------------------------------------------------
# Calculation-status constants (shared across Layer 19 producers and the
# Layer 8 consumer / validators / dashboard projection).
# ---------------------------------------------------------------------------
class CalculationStatus:
    """Authoritative calculation-status vocabulary for capital allocation."""

    SUCCESS = "SUCCESS"
    MARKET_CLOSED = "MARKET_CLOSED"
    NO_OPTION_CHAIN = "NO_OPTION_CHAIN"
    INSUFFICIENT_HISTORY = "INSUFFICIENT_HISTORY"
    NO_LIVE_PRICE = "NO_LIVE_PRICE"
    INVALID_INPUT = "INVALID_INPUT"
    CAPITAL_NOT_AVAILABLE = "CAPITAL_NOT_AVAILABLE"
    NOT_COMPUTED = "NOT_COMPUTED"


# Statuses for which ``None`` values are EXPECTED (not a failure). A value is
# only mandatory when the status is SUCCESS.
UNAVAILABLE_STATUSES = frozenset({
    CalculationStatus.MARKET_CLOSED,
    CalculationStatus.NO_OPTION_CHAIN,
    CalculationStatus.INSUFFICIENT_HISTORY,
    CalculationStatus.NO_LIVE_PRICE,
    CalculationStatus.INVALID_INPUT,
    CalculationStatus.CAPITAL_NOT_AVAILABLE,
    CalculationStatus.NOT_COMPUTED,
})


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True, slots=True)
class CapitalAllocationResult:
    """Immutable, versioned contract for a single capital allocation decision.

    Produced exclusively by Layer 19 (CapitalEngine -> CapitalAllocator +
    PositionSizer). Consumed by Layer 8 RiskEngine (validation) and projected
    by PortfolioService / API / dashboard.

    Frozen + slots:
      - prevents accidental mutation (deterministic pipeline)
      - thread-safe sharing
      - canonical single source of truth for the inter-layer boundary
    """

    # --- Contract versioning (bump on additive/breaking field changes) ---
    version: str = "1.0"

    # --- Layer 19 owned: allocation numbers (None when unavailable) ---
    allocated_capital: Optional[float] = None
    capital_deployed: Optional[float] = None
    available_capital: Optional[float] = None
    capital_allocation_percent: Optional[float] = None
    position_size: Optional[float] = None
    risk_reward_ratio: Optional[float] = None
    max_exposure: Optional[float] = None

    # --- Status / reason ---
    capital_status: str = CalculationStatus.NOT_COMPUTED
    calculation_status: str = CalculationStatus.NOT_COMPUTED
    reason: Optional[str] = None

    # --- Traceability ---
    trace_id: Optional[str] = None
    timestamp: str = field(default_factory=_now_iso)
    market_session: str = "UNKNOWN"
    data_source: str = "layer19"
    symbol: Optional[str] = None
    action: Optional[str] = None

    # --- Layer 19 metadata (sizing inputs, kept for audit) ---
    details: Dict[str, Any] = field(default_factory=dict)

    # ------------------------------------------------------------------
    # Projection / serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        """Flat dict projection for APIs / dashboards / serialization.

        Note: the inter-layer contract itself remains TYPED (this dataclass).
        to_dict() is only for transport to non-Python boundaries.
        """
        return {
            "version": self.version,
            "allocated_capital": self.allocated_capital,
            "capital_deployed": self.capital_deployed,
            "available_capital": self.available_capital,
            "capital_allocation_percent": self.capital_allocation_percent,
            "position_size": self.position_size,
            "risk_reward_ratio": self.risk_reward_ratio,
            "max_exposure": self.max_exposure,
            "capital_status": self.capital_status,
            "calculation_status": self.calculation_status,
            "reason": self.reason,
            "trace_id": self.trace_id,
            "timestamp": self.timestamp,
            "market_session": self.market_session,
            "data_source": self.data_source,
            "symbol": self.symbol,
            "action": self.action,
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @property
    def is_success(self) -> bool:
        return self.calculation_status == CalculationStatus.SUCCESS

    @property
    def values_available(self) -> bool:
        """True when all capital fields carry a real (non-None) value."""
        return all(
            v is not None
            for v in (
                self.capital_allocation_percent,
                self.position_size,
                self.capital_deployed,
                self.risk_reward_ratio,
                self.max_exposure,
                self.available_capital,
            )
        )

    def without_details(self) -> "CapitalAllocationResult":
        """Return a copy with a fresh (empty) details map for cheap projection."""
        return CapitalAllocationResult(
            version=self.version,
            allocated_capital=self.allocated_capital,
            capital_deployed=self.capital_deployed,
            available_capital=self.available_capital,
            capital_allocation_percent=self.capital_allocation_percent,
            position_size=self.position_size,
            risk_reward_ratio=self.risk_reward_ratio,
            max_exposure=self.max_exposure,
            capital_status=self.capital_status,
            calculation_status=self.calculation_status,
            reason=self.reason,
            trace_id=self.trace_id,
            timestamp=self.timestamp,
            market_session=self.market_session,
            data_source=self.data_source,
            symbol=self.symbol,
            action=self.action,
        )
