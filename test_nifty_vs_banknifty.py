#!/usr/bin/env python
"""Compare NIFTY and BANKNIFTY option chain streaming data."""

import requests
import time
import json

def test_chain(symbol: str, api_endpoint: str):
    """Test an option chain endpoint."""
    try:
        url = f"http://127.0.0.1:8000/api/v1/market/{api_endpoint}"
        r = requests.get(url, timeout=5)
        data = r.json()
        
        chain = data.get("chain", [])
        total_strikes = len(chain)
        
        # Count non-zero prices
        ce_non_zero = sum(1 for row in chain if row.get("ce_ltp", 0) > 0)
        pe_non_zero = sum(1 for row in chain if row.get("pe_ltp", 0) > 0)
        
        print(f"\n{symbol} Option Chain:")
        print(f"  Total Strikes: {total_strikes}")
        print(f"  CE Non-Zero: {ce_non_zero}")
        print(f"  PE Non-Zero: {pe_non_zero}")
        
        # Show first 3 rows
        if chain:
            print(f"  Sample (first 3):")
            for i, row in enumerate(chain[:3]):
                print(f"    Strike {row.get('strike')}: CE_LTP={row.get('ce_ltp', 0)}, PE_LTP={row.get('pe_ltp', 0)}")
        
        return total_strikes, ce_non_zero, pe_non_zero
    except Exception as e:
        print(f"\n{symbol} Error: {e}")
        return 0, 0, 0

if __name__ == "__main__":
    print("=" * 60)
    print("Testing NIFTY vs BANKNIFTY Option Chain Streaming")
    print("=" * 60)
    
    # Give backend time to stabilize
    time.sleep(2)
    
    # Test both
    nifty = test_chain("NIFTY", "nifty-option-chain")
    banknifty = test_chain("BANKNIFTY", "banknifty-option-chain")
    
    print("\n" + "=" * 60)
    print("COMPARISON:")
    print(f"  NIFTY Strikes:     {nifty[0]}")
    print(f"  BANKNIFTY Strikes: {banknifty[0]}")
    print(f"  NIFTY CE Non-Zero: {nifty[1]}")
    print(f"  BANKNIFTY CE Non-Zero: {banknifty[1]}")
    print("=" * 60)
