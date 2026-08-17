
from backend_v2.layer7_signals.entry_signal import EntrySignal


engine = EntrySignal()


BUY_PAYLOAD = {
    "symbol": "NIFTYCE22000",
    "win_probability": 78.0,
    "confidence": 82.0,
    "probability": 78.0,
    "brain_score": 80.0,
    "metadata": {
        "scanner_name": "momentum_burst",
        "pcr": 1.4,
        "gamma_proxy": 700000.0,
        "max_pain_distance": 120.0,
        "spread_pct": 0.9,
        "feature_strength": 0.82,
        "scanner_strength": 0.79,
        "regime": "MOMENTUM_BULL",
        "brain_score": 80.0,
        "option_chain_complete": True,
    },
}


SELL_PAYLOAD = {
    "symbol": "BANKNIFTY",
    "win_probability": 76.0,
    "confidence": 80.0,
    "probability": 76.0,
    "brain_score": 80.0,
    "metadata": {
        "pcr": 0.7,
        "regime": "MOMENTUM_BEAR",
        "feature_strength": 0.78,
        "scanner_strength": 0.74,
        "brain_score": 80.0,
        "option_chain_complete": True,
    },
}


def inspect(name, payload):

    result = engine.evaluate(payload)

    print(
        name,
        "ACTION=",
        getattr(result, "action", None),
        "STRENGTH=",
        getattr(result, "strength", None),
    )

    print(
        name,
        "RESULT=",
        result,
    )

    return result


buy = inspect(
    "BUY",
    BUY_PAYLOAD,
)

sell = inspect(
    "SELL",
    SELL_PAYLOAD,
)


assert buy.action == "BUY", (
    f"Expected BUY, got {buy.action}"
)

assert sell.action == "SELL", (
    f"Expected SELL, got {sell.action}"
)

print("ENTRY_SIGNAL_PROBE=PASS")
