import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend_v2.layer1_market.option_chain_service import OptionChainService

for symbol in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
    OptionChainService.invalidate_all()
    chain = OptionChainService.get_chain(symbol, expiry=None)
    print(symbol, 'expiry=', chain.get('expiry'), 'rows=', len(chain.get('data', [])))
    if chain.get('data'):
        print('first_row=', chain['data'][0])
