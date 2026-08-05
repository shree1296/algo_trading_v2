from backend_v2.layer3_optionchain.analytics_service import AnalyticsService
from backend_v2.layer1_market.market_state import LIVE_QUOTES, LAST_KNOWN_QUOTES
from backend_v2.core.underlying_registry import UnderlyingRegistry

svc = AnalyticsService()
for symbol in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
    try:
        UnderlyingRegistry.initialize(discover_from_csv=True)
    except Exception:
        pass
    chain = svc._build_chain_from_live_quotes(symbol, None)
    print(symbol, 'chain_len', len(chain))
    print('sample', chain[:3])
    print('live spot keys', [k for k in ['NIFTY', 'NIFTY 50'] if k in LIVE_QUOTES][:5])
    print('spot', LAST_KNOWN_QUOTES.get(symbol, {}))
