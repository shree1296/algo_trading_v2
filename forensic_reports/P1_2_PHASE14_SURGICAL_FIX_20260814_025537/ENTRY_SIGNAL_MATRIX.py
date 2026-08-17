
from copy import deepcopy

from backend_v2.layer7_signals.entry_signal import EntrySignal


engine = EntrySignal()


BASE_BUY = {
    "symbol": "NIFTYCE22000",
    "win_probability": 78.0,
    "confidence": 82.0,
    "probability": 78.0,
    "metadata": {
        "scanner_name": "momentum_burst",
        "pcr": 1.4,
        "gamma_proxy": 700000.0,
        "max_pain_distance": 120.0,
        "spread_pct": 0.9,
        "volume": 2500.0,
        "oi": 1200.0,
        "slippage": 0.3,
        "iv": 26.0,
        "iv_change": 0.8,
        "oi_buildup": 1.2,
        "feature_strength": 0.82,
        "scanner_strength": 0.79,
        "regime": "MOMENTUM_BULL",
        "option_chain_complete": True,
    },
}


BASE_SELL = {
    "symbol": "BANKNIFTY",
    "win_probability": 76.0,
    "confidence": 80.0,
    "probability": 76.0,
    "metadata": {
        "pcr": 0.7,
        "regime": "MOMENTUM_BEAR",
        "feature_strength": 0.78,
        "scanner_strength": 0.74,
        "option_chain_complete": True,
    },
}


def run(name, payload):

    try:

        result = engine.evaluate(payload)

        action = getattr(
            result,
            "action",
            None,
        )

        print(
            name,
            "=>",
            action,
            "|",
            result,
        )

        return action

    except Exception as exc:

        print(
            name,
            "=> ERROR",
            type(exc).__name__,
            str(exc),
        )

        return "ERROR"


buy_action = run(
    "BASE_BUY",
    deepcopy(BASE_BUY),
)

sell_action = run(
    "BASE_SELL",
    deepcopy(BASE_SELL),
)


# Candidate field locations that frequently participate in
# current signal contracts. We only use these to observe behavior;
# the script does NOT assume any one of them is correct.

candidate_values = {
    "brain_score": 80.0,
    "brain_score_value": 80.0,
    "minimum_brain_score": 80.0,
    "signal_strength": 0.90,
    "trade_strength": 0.90,
    "entry_probability": 78.0,
    "entry_confidence": 82.0,
    "market_strength": 0.90,
    "confirmation": True,
    "confirmed": True,
    "direction": "CALL",
    "side": "BUY",
    "action": "BUY",
}


print()
print("BUY MUTATION MATRIX")

for key, value in candidate_values.items():

    payload = deepcopy(BASE_BUY)

    payload[key] = value

    payload["metadata"][key] = value

    run(
        "BUY+" + key,
        payload,
    )


print()
print("SELL MUTATION MATRIX")

for key, value in candidate_values.items():

    payload = deepcopy(BASE_SELL)

    payload[key] = value

    payload["metadata"][key] = value

    run(
        "SELL+" + key,
        payload,
    )
