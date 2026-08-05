from __future__ import annotations

from typing import Any


class MarketContext:
    """Determine the prevailing market context used by strategy selection."""

    def evaluate(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        context = payload or {}
        regime = str(context.get("regime", "SIDEWAYS") or "SIDEWAYS")
        volatility = str(context.get("volatility", "MEDIUM") or "MEDIUM")
        liquidity = str(context.get("liquidity", "ADEQUATE") or "ADEQUATE")
        time_of_day = str(context.get("time_of_day", "NORMAL") or "NORMAL")
        expiry_status = str(context.get("expiry_status", "REGULAR") or "REGULAR")
        session_type = str(context.get("session_type", "STANDARD") or "STANDARD")
        macro_events = bool(context.get("macro_events", False))

        return {
            "regime": regime,
            "volatility": volatility,
            "liquidity": liquidity,
            "time_of_day": time_of_day,
            "expiry_status": expiry_status,
            "session_type": session_type,
            "macro_events": macro_events,
        }
