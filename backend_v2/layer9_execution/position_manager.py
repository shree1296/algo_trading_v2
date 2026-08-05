"""Position manager — tracks open positions by composite instrument key.

Composite key format: ``{symbol}:{option_type}:{strike}:{expiry}``

This allows simultaneous positions on different option contracts of the same
underlying (e.g. NIFTY CE and NIFTY PE at different strikes/expiries).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


# ---------------------------------------------------------------------------
# Instrument key helpers
# ---------------------------------------------------------------------------

def build_instrument_key(
    symbol: str,
    option_type: str | None = None,
    strike: str | int | float | None = None,
    expiry: str | None = None,
) -> str:
    """Build a composite instrument identifier for position tracking.

    The key is ``{symbol}:{option_type}:{strike}:{expiry}``.
    Missing components default to empty string segments.
    """
    parts = [
        str(symbol or "").upper().strip(),
        str(option_type or "").upper().strip(),
        str(strike or "").strip(),
        str(expiry or "").strip(),
    ]
    return ":".join(parts)


def parse_instrument_key(key: str) -> dict[str, str]:
    """Reverse *build_instrument_key* into its components."""
    parts = key.split(":", 3) if ":" in key else [key, "", "", ""]
    return {
        "symbol": parts[0] if len(parts) > 0 else "",
        "option_type": parts[1] if len(parts) > 1 else "",
        "strike": parts[2] if len(parts) > 2 else "",
        "expiry": parts[3] if len(parts) > 3 else "",
    }


def extract_instrument_from_payload(payload: dict[str, Any]) -> str:
    """Build a composite instrument key from a signal/risk payload."""
    symbol = payload.get("symbol", "UNKNOWN")
    meta = payload.get("metadata") or {}
    option_type = meta.get("option_type") or payload.get("option_type")
    strike = meta.get("strike") or payload.get("strike")
    expiry = meta.get("expiry") or payload.get("expiry")
    return build_instrument_key(symbol, option_type, strike, expiry)


# ---------------------------------------------------------------------------
# PositionManager
# ---------------------------------------------------------------------------

class PositionManager:
    """Track open positions by composite instrument key.

    Provides:
      - has_open_position(key) — duplicate detection by full instrument identity
      - store_position(key, data) — record after execution
      - update_position(key, updates) — modify an existing position
      - close_position(key) — mark closed
    """

    def __init__(self) -> None:
        self.positions: dict[str, dict[str, object]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def has_open_position(self, key: str) -> bool:
        """Return True if there is an OPEN position for this instrument key."""
        if not key:
            return False
        entry = self.positions.get(key)
        if entry is None:
            # Also check by plain symbol for backward compatibility
            entry = self.positions.get(key.split(":")[0]) if ":" in key else None
        if entry is None:
            return False
        return str(entry.get("status", "OPEN")).upper() == "OPEN"

    def has_open_position_for_instrument(
        self,
        symbol: str,
        option_type: str | None = None,
        strike: str | int | float | None = None,
        expiry: str | None = None,
    ) -> bool:
        """Check by individual components — builds composite key internally."""
        return self.has_open_position(
            build_instrument_key(symbol, option_type, strike, expiry)
        )

    def store_position(self, key: str, data: dict[str, Any]) -> None:
        """Store position details after execution.

        Args:
            key: Composite instrument key (``symbol:option_type:strike:expiry``)
                 or plain symbol for backward compat.
            data: Position data including entry_price, quantity, order_id,
                  stop_loss, target, trailing_sl, timestamp, status
        """
        data.setdefault("instrument_key", key)
        data.setdefault("status", "SUBMITTED")
        data.setdefault("entry_time", datetime.now(timezone.utc).isoformat())
        self.positions[key] = data

        # Also store under plain symbol if the key is composite,
        # so legacy ``has_open_position(symbol)`` calls still work.
        if ":" in key:
            plain = key.split(":")[0]
            if plain and plain not in self.positions:
                self.positions[plain] = data

    def update_position(self, key: str, updates: dict[str, Any]) -> None:
        """Update fields on an existing position."""
        entry = self.positions.get(key)
        if entry is None and ":" in key:
            # Fall back to plain symbol
            entry = self.positions.get(key.split(":")[0])
        if entry is not None:
            entry.update(updates)

    def close_position(self, key: str) -> None:
        """Mark a position as CLOSED."""
        entry = self.positions.get(key)
        if entry is None and ":" in key:
            entry = self.positions.get(key.split(":")[0])
        if entry is not None:
            entry["status"] = "CLOSED"
            entry["exit_time"] = datetime.now(timezone.utc).isoformat()

    def get_open_symbols(self) -> list[str]:
        """Return list of instrument keys with OPEN positions."""
        return [k for k, v in self.positions.items()
                if str(v.get("status", "OPEN")).upper() == "OPEN"]

    def get_position(self, key: str) -> dict[str, object] | None:
        """Get position data for an instrument key, or None if not found."""
        entry = self.positions.get(key)
        if entry is None and ":" in key:
            entry = self.positions.get(key.split(":")[0])
        return entry

