from datetime import datetime

from backend_v2.core.event_bus import event_bus

# Make sure lifecycle is already initialized
from backend_v2.core.lifecycle_manager import lifecycle_manager

# initialize everything
lifecycle_manager.initialize()

payload = {
    "symbol": "NIFTY",
    "action": "BUY_CALL",

    # ---- Auto Trading Gate ----
    "probability": 72,
    "confidence": 75,
    "win_probability": 74,

    "spot_price": 24950,

    "quantity": 50,

    "metadata": {
        "entry_price": 24950,
        "institutional_score": 81,
        "gamma_exposure": "LOW",
        "market_regime": "TRENDING",
    },

    "reasons": [
        "Institutional buying",
        "Bullish crossover",
        "PCR supportive"
    ],

    "timestamp": datetime.utcnow().isoformat()
}

print("=" * 60)
print("Publishing RISK_APPROVED_EVENT")
print("=" * 60)

event_bus.publish_threadsafe(
    "RISK_APPROVED_EVENT",
    payload,
)

print("Done.")