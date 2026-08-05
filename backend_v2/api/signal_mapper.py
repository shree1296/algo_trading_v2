"""
API mappers for signal endpoints.

Converts internal SignalManager payloads into frontend-friendly
contracts.

Pure functions only.
No dependencies.
No business logic.
"""

from __future__ import annotations

from typing import Any


def map_signal(signal: dict[str, Any] | None) -> dict[str, Any]:
    """
    Map a single signal into the frontend contract.
    """

    if not isinstance(signal, dict):
        signal = {}

    return {
        # Core
        "symbol": signal.get("symbol"),
        "action": signal.get("action", "HOLD"),
        "strength": signal.get("strength", 0.0),
        "confidence": signal.get("confidence"),
        "probability": signal.get("probability"),

        # Timing
        "timestamp": signal.get("timestamp"),

        # Scanner metadata
        "candidate_id": signal.get("candidate_id"),
        "scanner": signal.get("scanner"),
        "strategy": signal.get("strategy"),
        "pattern": signal.get("pattern"),

        # Market metadata
        "market_regime": signal.get("market_regime"),
        "expiry": signal.get("expiry"),
        "spot": signal.get("spot"),

        # AI metadata
        "brain_score": signal.get("brain_score"),
        "prediction_score": signal.get("prediction_score"),

        # Risk
        "entry": signal.get("entry"),
        "target": signal.get("target"),
        "stoploss": signal.get("stoploss"),
        "risk_reward": signal.get("risk_reward"),

        # Traceability
        "trace_id": signal.get("trace_id"),
    }


def map_latest_signal(signal: dict[str, Any] | None) -> dict[str, Any]:
    """
    Latest signal endpoint.
    """

    return {
        "latest": map_signal(signal)
    }


def map_signal_explain(signal: dict[str, Any] | None) -> dict[str, Any]:
    """
    Explain why the signal was generated.

    Keeps the payload stable for future Explainability layer.
    """

    if not isinstance(signal, dict):
        signal = {}

    return {
        "symbol": signal.get("symbol"),
        "action": signal.get("action", "HOLD"),

        "reason": signal.get("reason"),
        "scanner": signal.get("scanner"),
        "pattern": signal.get("pattern"),
        "market_regime": signal.get("market_regime"),

        "confidence": signal.get("confidence"),
        "probability": signal.get("probability"),
        "brain_score": signal.get("brain_score"),

        "candidate_id": signal.get("candidate_id"),
        "trace_id": signal.get("trace_id"),
    }


def map_signal_history(history: list[dict[str, Any]] | None) -> dict[str, Any]:
    """
    Signal history contract.
    """

    return {
        "history": [map_signal(item) for item in (history or [])]
    }


def map_signal_archive(history: list[dict[str, Any]] | None) -> dict[str, Any]:
    """
    Archive contract.
    """

    return {
        "archive": [map_signal(item) for item in (history or [])]
    }


def map_active_signals(signals: list[dict[str, Any]] | None) -> dict[str, Any]:
    """
    Active signals contract.
    """

    return {
        "active": [map_signal(item) for item in (signals or [])]
    }


def map_signal_performance(metrics: dict[str, Any] | None) -> dict[str, Any]:
    """
    Performance endpoint contract.
    """

    if not isinstance(metrics, dict):
        metrics = {}

    return {
        "performance": {
            "total": metrics.get("total", 0),
            "wins": metrics.get("wins", 0),
            "losses": metrics.get("losses", 0),
            "accuracy": metrics.get("accuracy", 0.0),
            "avg_return": metrics.get("avg_return", 0.0),
            "max_drawdown": metrics.get("max_drawdown", 0.0),
        }
    }