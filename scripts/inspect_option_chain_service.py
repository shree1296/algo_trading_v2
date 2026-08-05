import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend_v2.layer1_market.option_chain_service import OptionChainService
from backend_v2.layer3_optionchain.analytics_service import AnalyticsService

for symbol in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
    chain = OptionChainService.get_chain(symbol, expiry=None)
    print(symbol, 'expiry', chain.get('expiry'), 'len', len(chain.get('data', [])))
    if chain.get('data'):
        print('sample', chain['data'][:2])
        break

svc = AnalyticsService()
for symbol in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
    chain = svc._build_chain_from_live_quotes(symbol, None)
    print(symbol, 'built_chain_len', len(chain))
    if chain:
        print('sample_row', chain[0])
        break
