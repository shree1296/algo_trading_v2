from __future__ import annotations

from typing import Any


class StrategySelector:
    """Select and rank candidate strategies for the current market context."""

    def __init__(self) -> None:
        self._strategies = {
            "Momentum": {"base_score": 0.4, "enabled": True, "category": "TREND"},
            "Breakout": {"base_score": 0.3, "enabled": True, "category": "TREND"},
            "Gamma": {"base_score": 0.2, "enabled": True, "category": "VOL"},
            "OI Expansion": {"base_score": 0.25, "enabled": True, "category": "VOL"},
            "Mean Reversion": {"base_score": 0.3, "enabled": True, "category": "MEAN"},
            "Volatility Crush": {"base_score": 0.2, "enabled": True, "category": "VOL"},
        }

    def select_active_strategies(self, context: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        context = context or {}
        ranked = self.rank_strategies(context)
        return [item for item in ranked if item["enabled"]]

    def rank_strategies(self, context: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        context = context or {}
        ranked: list[dict[str, Any]] = []
        for name, spec in self._strategies.items():
            score = self.calculate_strategy_score(name, spec, context)
            ranked.append({
                "name": name,
                "enabled": bool(spec.get("enabled", True)),
                "score": score,
                "category": spec.get("category", "GENERAL"),
            })
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked

    def disable_strategy(self, name: str) -> dict[str, Any] | None:
        if name not in self._strategies:
            return None
        self._strategies[name]["enabled"] = False
        return {"name": name, "enabled": False}

    def enable_strategy(self, name: str) -> dict[str, Any] | None:
        if name not in self._strategies:
            return None
        self._strategies[name]["enabled"] = True
        return {"name": name, "enabled": True}

    def calculate_strategy_score(self, name: str, spec: dict[str, Any], context: dict[str, Any]) -> float:
        score = float(spec.get("base_score", 0.0))
        regime = str(context.get("regime", "SIDEWAYS") or "SIDEWAYS").upper()
        volatility = str(context.get("volatility", "MEDIUM") or "MEDIUM").upper()
        liquidity = str(context.get("liquidity", "ADEQUATE") or "ADEQUATE").upper()
        expiry_status = str(context.get("expiry_status", "REGULAR") or "REGULAR").upper()
        macro_events = bool(context.get("macro_events", False))

        if regime in {"TRENDING", "MOMENTUM_BULL", "MOMENTUM_BEAR"} and spec.get("category") == "TREND":
            score += 0.15
        if regime == "SIDEWAYS" and spec.get("category") == "MEAN":
            score += 0.1
        if volatility == "HIGH" and spec.get("category") in {"VOL", "TREND"}:
            score += 0.05
        if liquidity == "LOW":
            score -= 0.05
        if expiry_status == "EXPIRY" and spec.get("category") == "VOL":
            score += 0.08
        if macro_events and spec.get("category") == "VOL":
            score += 0.04
        if name == "Gamma" and volatility == "HIGH":
            score += 0.04
        if name == "Mean Reversion" and regime == "SIDEWAYS":
            score += 0.05
        return round(max(score, 0.0), 4)
