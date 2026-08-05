import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend_v2.core.event_bus import event_bus
from backend_v2.core.current_decision_service import current_decision_service
from backend_v2.core.bot_log_events import SIGNAL_GENERATED_EVENT, PROBABILITY_UPDATED_EVENT

print('before', flush=True)
print(current_decision_service.get_current(), flush=True)

payload_prob = {
    'probability': 0.82,
    'confidence': 0.8,
    'symbol': 'NIFTY',
    'instrument': {'symbol': 'NIFTY'},
}
payload_sig = {
    'action': 'BUY',
    'symbol': 'NIFTY',
    'probability': 0.82,
    'confidence': 0.8,
    'instrument': {'symbol': 'NIFTY'},
}

event_bus.publish_sync(PROBABILITY_UPDATED_EVENT, payload_prob)
event_bus.publish_sync(SIGNAL_GENERATED_EVENT, payload_sig)

print('after', flush=True)
print(current_decision_service.get_current(), flush=True)
