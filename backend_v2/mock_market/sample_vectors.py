"""Sample market vectors for deterministic mock market testing."""

from typing import Any


def bullish_spike_symbol_payload() -> dict[str, Any]:
    return {
        "symbol": "NIFTY",
        "ltp": 23450.75,
        "volume": 18500,
        "oi": 122000,
        "timestamp": "2026-01-01T09:45:00Z",
    }


def bearish_drift_symbol_payload() -> dict[str, Any]:
    return {
        "symbol": "BANKNIFTY",
        "ltp": 59950.25,
        "volume": 22300,
        "oi": 98000,
        "timestamp": "2026-01-01T10:05:00Z",
    }
