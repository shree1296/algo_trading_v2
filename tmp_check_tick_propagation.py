import time
from backend_v2.layer1_market.market_feed import websocket_manager
from backend_v2.layer1_market.market_state import LIVE_QUOTES, LAST_KNOWN_QUOTES, MARKET_STATE_LOCK
from backend_v2.core.event_bus import event_bus

print('before', len(LIVE_QUOTES), len(LAST_KNOWN_QUOTES), event_bus.health_check())
time.sleep(2)
with MARKET_STATE_LOCK:
    print('after_live_keys', list(LIVE_QUOTES.keys())[:10])
    print('after_nifty', LIVE_QUOTES.get('NIFTY'))
    print('after_last_known', LAST_KNOWN_QUOTES.get('NIFTY'))
    print('after_eventbus', event_bus.health_check())
