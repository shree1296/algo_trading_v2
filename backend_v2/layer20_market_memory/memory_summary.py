from __future__ import annotations

from typing import Any


class MarketMemorySummary:
    """Create concise summaries for historical market events."""

    def summarize(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if event_type == "MARKET_REGIME_EVENT":
            return {
                "regime": payload.get("regime"),
                "confidence": payload.get("confidence"),
                "timestamp": payload.get("timestamp"),
                "regime_strength": round(float(payload.get("confidence", 0.0) or 0.0), 4),
            }
        if event_type == "PORTFOLIO_SUMMARY_EVENT":
            return {
                "total_capital": payload.get("total_capital"),
                "portfolio_win_probability": payload.get("portfolio_win_probability"),
                "win_loss_ratio": payload.get("win_loss_ratio"),
                "timestamp": payload.get("timestamp"),
                "risk_context": payload.get("portfolio_win_probability"),
            }
        if event_type == "STRATEGY_SELECTED_EVENT":
            return {
                "active_strategies": payload.get("active_strategies"),
                "weights": payload.get("weights"),
                "timestamp": payload.get("timestamp"),
                "strategy_count": len(payload.get("active_strategies", []) or []),
            }
        if event_type == "OPTION_CHAIN_UPDATED_EVENT":
            return {
                "symbol": payload.get("symbol"),
                "top_compositions": payload.get("top_compositions"),
                "timestamp": payload.get("timestamp"),
                "chain_context": payload.get("symbol"),
            }
        if event_type == "ANALYTICS_UPDATED_EVENT":
            return {
                "metrics": payload.get("metrics"),
                "timestamp": payload.get("timestamp"),
                "analytics_context": payload.get("metrics"),
            }
        if event_type == "PATTERN_DISCOVERED_EVENT":
            return {
                "pattern_id": payload.get("pattern_id"),
                "confidence": payload.get("confidence"),
                "timestamp": payload.get("timestamp"),
                "pattern_confidence": payload.get("confidence"),
            }
        if event_type == "SIGNAL_GENERATED_EVENT":
            return {
                "symbol": payload.get("symbol"),
                "signal": payload.get("signal"),
                "confidence": payload.get("confidence"),
                "timestamp": payload.get("timestamp"),
                "signal_strength": payload.get("confidence"),
            }
        return None
