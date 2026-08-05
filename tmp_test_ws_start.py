import time
from backend_v2.layer1_market.market_feed import WebsocketManager
from backend_v2.broker.zerodha.session_manager import SessionManager
from backend_v2.broker.zerodha.kite_client import KiteClient

manager = WebsocketManager()
print('access_token_present', bool(SessionManager.get_access_token()))
try:
    profile = KiteClient().get_profile()
    print('profile', profile)
except Exception as exc:
    print('profile_error', type(exc).__name__, exc)

print('starting...')
started = manager.start()
print('start_result', started)
print('state', manager.connection_state)
print('health', manager.health_check())
for _ in range(5):
    print('loop_state', manager.connection_state.value, 'health', manager.health_check())
    time.sleep(1)
