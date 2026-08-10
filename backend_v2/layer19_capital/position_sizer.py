"""PositionSizer — Layer 19 single owner of position sizing + risk/reward.

Computes, from a risk budget:
  - ``position_size``   = QUANTITY (units / contracts) sized to the risk budget
  - ``capital_deployed`` = position_size * entry (monetary notional)
  - ``risk_reward_ratio`` = reward per unit / risk per unit

Rule (never fabricate): when authoritative inputs (entry, stop_loss, target,
equity / risk-per-trade) are unavailable, the numeric fields are ``None``.
"""

from __future__ import annotations

from threading import RLock
from typing import Any, Optional


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


class PositionSizer:
    """Size a trade relative to the configured risk budget (Layer 19)."""

    def __init__(self, risk_per_trade_pct: float = 0.02) -> None:
        self.risk_per_trade_pct = risk_per_trade_pct
        self._lock = RLock()

    def size(
        self,
        payload: dict[str, Any] | None,
        equity: float | None = None,
        entry: float | None = None,
        stop_loss: float | None = None,
        target: float | None = None,
        risk_per_trade_pct: float | None = None,
    ) -> dict[str, Any]:
        """Compute position size (quantity), capital deployed, and risk/reward ratio.

        Returns a dict with:
          - position_size       (quantity, NEVER a monetary notional)
          - capital_deployed    (position_size * entry — monetary)
          - risk_reward_ratio   (reward / risk per unit)
          - qty / risk_per_trade_pct (audit)

        Any may be ``None`` when the required input is missing. Never fabricates.
        """
        with self._lock:
            p = payload or {}

            equity_f = _safe_float(equity) or _safe_float(p.get("equity") or p.get("total_capital"))
            entry_f = _safe_float(entry) or _safe_float(p.get("entry") or p.get("spot") or p.get("ltp") or p.get("live_price"))
            stop_f = _safe_float(stop_loss) or _safe_float(p.get("stop_loss") or p.get("stoploss"))
            target_f = _safe_float(target) or _safe_float(p.get("target") or p.get("target1"))
            risk_pct = (_safe_float(risk_per_trade_pct)
                        if risk_per_trade_pct is not None
                        else _safe_float(p.get("risk_per_trade_pct"))
                        or self.risk_per_trade_pct)

            # position_size requires equity + entry + stop_loss.
            if equity_f is None or equity_f <= 0 or entry_f is None or entry_f <= 0:
                return {"position_size": None, "capital_deployed": None, "risk_reward_ratio": None,
                        "reason": "position size unavailable — missing equity/entry"}
            if stop_f is None or stop_f <= 0:
                return {"position_size": None, "capital_deployed": None, "risk_reward_ratio": None,
                        "reason": "position size unavailable — missing stop_loss"}

            risk_per_unit = abs(entry_f - stop_f)
            max_risk = equity_f * (risk_pct or 0.0)
            # Qty steps the risk budget forward — this is the canonical QUANTITY.
            qty = max_risk / risk_per_unit if risk_per_unit > 0 else 0.0
            position_size = qty
            capital_deployed = qty * entry_f

            # risk_reward_ratio requires target as well.
            rr = None
            if target_f is not None:
                reward_per_unit = abs(target_f - entry_f)
                rr = reward_per_unit / risk_per_unit if risk_per_unit > 0 else None

            return {
                "position_size": round(position_size, 3) if position_size is not None else None,
                "capital_deployed": round(capital_deployed, 3) if capital_deployed is not None else None,
                "risk_reward_ratio": round(rr, 3) if rr is not None else None,
                "qty": round(qty, 3),
                "risk_per_trade_pct": round(float(risk_pct or 0.0), 4),
            }
