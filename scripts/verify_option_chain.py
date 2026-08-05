import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend_v2.layer1_market.option_chain_service import OptionChainService

OptionChainService.invalidate_all()
for symbol in ["NIFTY", "BANKNIFTY", "FINNIFTY"]:
    print(f"=== {symbol} ===")
    print("segment", OptionChainService._get_segment(symbol))
    for expiry in ["2026-07-07", "2026-08-25", None]:
        chain = OptionChainService.get_chain(symbol, expiry=expiry)
        print("expiry", chain.get("expiry"), "rows", len(chain.get("data", [])))
        if chain.get("data"):
            print("first", chain["data"][0])
            break
    print()
