
from backend_v2.layer7_signals.entry_signal import EntrySignal

engine = EntrySignal()

payloads = [
    {
        "name": "CURRENT_BUY_FIXTURE",
        "payload": {
            "symbol": "NIFTYCE22000",
            "win_probability": 78.0,
            "confidence": 82.0,
            "probability": 78.0,
            "metadata": {
                "pcr": 1.4,
                "regime": "MOMENTUM_BULL",
                "feature_strength": 0.85,
                "scanner_strength": 0.82,
            },
        },
    },
    {
        "name": "CURRENT_SELL_FIXTURE",
        "payload": {
            "symbol": "BANKNIFTY",
            "win_probability": 76.0,
            "confidence": 80.0,
            "probability": 76.0,
            "metadata": {
                "pcr": 0.7,
                "regime": "MOMENTUM_BEAR",
                "feature_strength": 0.78,
                "scanner_strength": 0.74,
            },
        },
    },
]

print("ENTRY_SIGNAL_CLASS:", type(engine).__name__)

for item in payloads:

    print()
    print("CASE:", item["name"])
    print("PAYLOAD:", item["payload"])

    try:

        result = engine.evaluate(
            item["payload"]
        )

        print(
            "RESULT:",
            result,
        )

        print(
            "ACTION:",
            getattr(
                result,
                "action",
                None,
            ),
        )

    except Exception as exc:

        print(
            "ERROR:",
            type(exc).__name__,
            str(exc),
        )
