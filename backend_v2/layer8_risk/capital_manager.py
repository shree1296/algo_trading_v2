"""
[DEPRECATED] NON-LIVE / ORPHANED

CAP-003 / C2 disposition:
    This module is NOT part of the live capital ownership path. It is an
    orphaned Layer 8 capital accounting stub with NO live consumers and NO
    live lifecycle registration.

DO NOT USE FOR LIVE CAPITAL OWNERSHIP.

CANONICAL OWNER (ENG.CAPITAL / Layer 19):
    Layer 19 = SOLE capital authority.
        backend_v2/layer19_capital/  -> CapitalEngine / CapitalManager /
                                         CapitalAllocationResult

PROHIBITED:
    - Re-register this module as a live capital DI key.
    - Promote this module (or its math) into the execution/gating decision.
    - Treat its capital fields as canonical (capitalRequired/qty/positionSize
      are owned by ENG.CAPITAL / Layer 19).

Retained in-tree temporarily for compatibility/audit/history. Deletion is
intentionally deferred until a later cleanup phase. Do NOT use this module
for any live capital ownership; do NOT re-wire it into the runtime graph.
"""

from __future__ import annotations

from typing import Any


class CapitalManager:
    """[DEPRECATED] Real capital allocation, exposure, and risk tracking for Layer 8.

    Tracks:
      - Total capital pool and reserves
      - Allocated vs available capital
      - Daily loss limit (circuit breaker)
      - Open position count and exposure
      - Per-trade risk percentage
    """

    def __init__(
        self,
        max_capital: float = 100_000.0,
        reserved_margin_pct: float = 0.20,
        max_daily_loss_pct: float = 0.05,
        max_open_positions: int = 5,
        max_exposure_pct: float = 0.80,
        risk_per_trade_pct: float = 0.02,
    ) -> None:
        # --- Static config ---
        self.max_capital = max_capital
        self.reserved_margin_pct = reserved_margin_pct
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_open_positions = max_open_positions
        self.max_exposure_pct = max_exposure_pct
        self.risk_per_trade_pct = risk_per_trade_pct

        # --- Dynamic runtime state ---
        self.allocated_capital: float = 0.0       # Sum of margin locked in open positions
        self.daily_loss: float = 0.0              # Cumulative realized P&L loss today
        self.open_exposure: float = 0.0            # Total notional exposure across positions
        self._position_count: int = 0              # Number of open positions

    # ------------------------------------------------------------------
    # Computed properties
    # ------------------------------------------------------------------

    @property
    def reserved_margin(self) -> float:
        """Absolute reserved margin (cannot be traded)."""
        return self.max_capital * self.reserved_margin_pct

    @property
    def max_daily_loss(self) -> float:
        """Absolute max daily loss before circuit breaker."""
        return self.max_capital * self.max_daily_loss_pct

    @property
    def max_exposure(self) -> float:
        """Absolute max total exposure."""
        return self.max_capital * self.max_exposure_pct

    @property
    def available_capital(self) -> float:
        """Capital free to deploy right now."""
        return (
            self.max_capital
            - self.allocated_capital
            - self.daily_loss
            - self.reserved_margin
        )

    @property
    def position_count(self) -> int:
        """Current number of open positions."""
        return self._position_count

    @property
    def remaining_positions(self) -> int:
        """Slots still available for new positions."""
        return max(0, self.max_open_positions - self._position_count)

    # ------------------------------------------------------------------
    # State mutators — called by Execution / Position layers
    # ------------------------------------------------------------------

    def allocate(self, amount: float, exposure: float = 0.0) -> None:
        """Record capital allocation when a position is opened."""
        self.allocated_capital += abs(amount)
        self.open_exposure += abs(exposure)
        self._position_count += 1

    def deallocate(self, amount: float, exposure: float = 0.0) -> None:
        """Release capital when a position is closed."""
        self.allocated_capital = max(0.0, self.allocated_capital - abs(amount))
        self.open_exposure = max(0.0, self.open_exposure - abs(exposure))
        self._position_count = max(0, self._position_count - 1)

    def record_loss(self, loss: float) -> None:
        """Accumulate realized loss toward daily limit."""
        if loss > 0:
            self.daily_loss += loss

    def reset_daily(self) -> None:
        """Reset daily counters (call at market open)."""
        self.daily_loss = 0.0
        self._position_count = 0
        self.allocated_capital = 0.0
        self.open_exposure = 0.0

    # ------------------------------------------------------------------
    # Validation helpers (used by RiskEngine._check_capital)
    # ------------------------------------------------------------------

    def can_allocate(self, amount: float, estimated_exposure: float = 0.0) -> tuple[bool, str | None]:
        """Check if a new trade of *amount* is permissible under all limits.

        Returns (allowed, reason) where reason is None if allowed.
        """
        # 1. Daily loss circuit breaker
        if self.daily_loss >= self.max_daily_loss:
            return (
                False,
                f"daily loss {self.daily_loss:.2f} >= {self.max_daily_loss:.2f} circuit breaker",
            )

        # 2. Max positions
        if self._position_count >= self.max_open_positions:
            return (
                False,
                f"position count {self._position_count} >= {self.max_open_positions} max",
            )

        # 3. Available capital
        needed = abs(amount)
        if needed > self.available_capital:
            return (
                False,
                f"requires {needed:.2f} but only {self.available_capital:.2f} available",
            )

        # 4. Exposure limit
        new_exposure = self.open_exposure + abs(estimated_exposure)
        if new_exposure > self.max_exposure:
            return (
                False,
                f"estimated exposure {new_exposure:.2f} would exceed {self.max_exposure:.2f} max",
            )

        return True, None

    def to_dict(self) -> dict[str, Any]:
        """Snapshot of current capital state (for dashboard / audit)."""
        return {
            "max_capital": self.max_capital,
            "reserved_margin": self.reserved_margin,
            "available_capital": self.available_capital,
            "allocated_capital": self.allocated_capital,
            "daily_loss": self.daily_loss,
            "max_daily_loss": self.max_daily_loss,
            "position_count": self._position_count,
            "max_open_positions": self.max_open_positions,
            "open_exposure": self.open_exposure,
            "max_exposure": self.max_exposure,
            "risk_per_trade_pct": self.risk_per_trade_pct,
        }

