"""
Option Chain Data Pipeline Debugger

Traces every step of the option chain data flow:
1. LIVE_QUOTES content (tokens, symbols)
2. Instrument CSV loading
3. Chain base (strikes, trading symbols)
4. _build_chain_from_live_quotes() output
5. LAST_KNOWN_OPTION_CONTRACT_QUOTES
6. option_chain_cache
7. REST API call to test endpoint

Usage:
    cd c:/Users/Romala/algo_trading_v2
    python tools/debug_option_chain_data.py

    # Or with a running backend to test API endpoint:
    # python tools/debug_option_chain_data.py --api
"""

import sys
import os
import json
import argparse

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Set up environment before imports
os.environ.setdefault("MARKET_MODE", "LIVE")


def debug_option_chain():
    """Trace the full option chain data pipeline step by step."""
    print("=" * 80)
    print(" OPTION CHAIN DATA PIPELINE DEBUGGER")
    print("=" * 80)

    # Step 1: Instrument CSV
    print("\n[1] INSTRUMENT CSV")
    print("-" * 40)
    from backend_v2.data.instrument_service import InstrumentService
    df = InstrumentService.load_instruments()
    print(f"  CSV loaded: {len(df)} instruments")
    nifty_opts = df[(df["name"] == "NIFTY") & (df["segment"] == "NFO-OPT")]
    banknifty_opts = df[(df["name"] == "BANKNIFTY") & (df["segment"] == "NFO-OPT")]
    print(f"  NIFTY options: {len(nifty_opts)}")
    print(f"  BANKNIFTY options: {len(banknifty_opts)}")

    # Step 2: Chain Base Structure
    print("\n[2] CHAIN BASE (OptionChainService._get_chain_base)")
    print("-" * 40)
    from backend_v2.layer1_market.option_chain_service import OptionChainService
    for symbol in ["NIFTY", "BANKNIFTY"]:
        base = OptionChainService._get_chain_base(symbol)
        data = base.get("data", [])
        expiry = base.get("expiry", "N/A")
        print(f"  {symbol}: expiry={expiry}, strikes={len(data)}")
        if data:
            sample = data[0]
            print(f"    Sample strike: {sample.get('strike')}")
            print(f"    Sample CE symbol: {sample.get('ce_symbol')}")
            print(f"    Sample PE symbol: {sample.get('pe_symbol')}")
            print(f"    Sample CE token: {sample.get('ce_token')}")
            print(f"    Sample PE token: {sample.get('pe_token')}")

    # Step 3: LIVE_QUOTES
    print("\n[3] LIVE_QUOTES SNAPSHOT")
    print("-" * 40)
    from backend_v2.layer1_market.market_state import (
        LIVE_QUOTES, MARKET_STATE_LOCK, LAST_KNOWN_QUOTES,
        LAST_KNOWN_OPTION_CONTRACT_QUOTES, TOKEN_SYMBOL_MAP
    )
    with MARKET_STATE_LOCK:
        print(f"  LIVE_QUOTES total keys: {len(LIVE_QUOTES)}")
        for key in ["NIFTY", "BANKNIFTY", 256265, 260105]:
            q = LIVE_QUOTES.get(key, "MISSING")
            if q != "MISSING" and isinstance(q, dict):
                print(f"  LIVE_QUOTES[{key!r}]: ltp={q.get('ltp')}, oi={q.get('oi')}")
            else:
                print(f"  LIVE_QUOTES[{key!r}]: {q}")

        opt_keys = [k for k in LIVE_QUOTES if isinstance(k, str) and ("CE" in k or "PE" in k)]
        print(f"  Option contract keys in LIVE_QUOTES: {len(opt_keys)}")
        if opt_keys:
            for k in opt_keys[:5]:
                q = LIVE_QUOTES[k]
                print(f"    {k}: ltp={q.get('ltp')}, oi={q.get('oi')}")
        else:
            print("    (none - WebSocket may not be subscribed to option contracts)")

        print(f"  TOKEN_SYMBOL_MAP entries: {len(TOKEN_SYMBOL_MAP)}")
        print(f"  LAST_KNOWN_QUOTES (NIFTY): {LAST_KNOWN_QUOTES.get('NIFTY', 'EMPTY')}")
        print(f"  LAST_KNOWN_OPTION_CONTRACT_QUOTES entries: {len(LAST_KNOWN_OPTION_CONTRACT_QUOTES)}")

    # Step 4: Build Chain From LIVE_QUOTES
    print("\n[4] _build_chain_from_live_quotes()")
    print("-" * 40)
    from backend_v2.layer3_optionchain.analytics_service import AnalyticsService
    analytics = AnalyticsService()
    for symbol in ["NIFTY", "BANKNIFTY"]:
        chain = analytics._build_chain_from_live_quotes(symbol)
        non_zero = sum(1 for r in chain if (float(r.get("ce_ltp", 0) or 0) > 0) or (float(r.get("pe_ltp", 0) or 0) > 0))
        print(f"  {symbol}: total={len(chain)}, non-zero LTP rows={non_zero}")
        if chain and non_zero == 0:
            for r in chain[:3]:
                print(f"    strike={r['strike']} ce_ltp={r['ce_ltp']} pe_ltp={r['pe_ltp']} ce_oi={r['ce_oi']}")

    # Step 5: Build Full Snapshot
    print("\n[5] chain_builder.build_snapshot()")
    print("-" * 40)
    for symbol in ["NIFTY", "BANKNIFTY"]:
        chain = analytics._build_chain_from_live_quotes(symbol)
        spot = LIVE_QUOTES.get("NIFTY" if symbol == "NIFTY" else "BANKNIFTY", {})
        if not spot or not isinstance(spot, dict):
            spot = LIVE_QUOTES.get(256265 if symbol == "NIFTY" else 260105, {})
        spot_val = spot.get("ltp", 0) if isinstance(spot, dict) else 0
        if not spot_val:
            spot_val = LAST_KNOWN_QUOTES.get(symbol, {}).get("ltp", 0)
        print(f"  {symbol}: spot={spot_val}")
        snapshot = analytics.chain_builder.build_snapshot(symbol, chain, spot_val)
        has_data = any(
            float(r.get("ce_ltp", 0) or 0) > 0 or float(r.get("pe_ltp", 0) or 0) > 0
            for r in snapshot.get("chain", [])
        )
        print(f"  {symbol} snapshot: chain_len={len(snapshot.get('chain', []))}, has_data={has_data}")
        print(f"  {symbol} pcr={snapshot.get('pcr')} max_pain={snapshot.get('max_pain')}")

        from backend_v2.api.option_chain_router import _has_non_zero_ltp
        if chain:
            print(f"  _has_non_zero_ltp() returns: {_has_non_zero_ltp(chain)}")

    # Step 6: Check option_chain_cache
    print("\n[6] AnalyticsService.option_chain_cache")
    print("-" * 40)
    print(f"  Cached symbols: {list(analytics.option_chain_cache.keys())}")
    for sym in analytics.option_chain_cache:
        cached = analytics.option_chain_cache[sym]
        ch = cached.get("chain", [])
        print(f"  {sym}: chain_len={len(ch)} spot={cached.get('spot')} pcr={cached.get('pcr')}")

    # Step 7: Summary
    print("\n" + "=" * 80)
    print(" DIAGNOSTIC SUMMARY")
    print("=" * 80)

    with MARKET_STATE_LOCK:
        nifty_live = LIVE_QUOTES.get("NIFTY", None) or LIVE_QUOTES.get(256265, None)
        banknifty_live = LIVE_QUOTES.get("BANKNIFTY", None) or LIVE_QUOTES.get(260105, None)

    print(f"  NIFTY index LIVE: {'YES' if nifty_live and isinstance(nifty_live, dict) and nifty_live.get('ltp', 0) else 'NO'}")
    print(f"  BANKNIFTY index LIVE: {'YES' if banknifty_live and isinstance(banknifty_live, dict) and banknifty_live.get('ltp', 0) else 'NO'}")

    nifty_chain = analytics._build_chain_from_live_quotes("NIFTY")
    banknifty_chain = analytics._build_chain_from_live_quotes("BANKNIFTY")
    nifty_nonzero = sum(1 for r in nifty_chain if float(r.get("ce_ltp", 0) or 0) > 0 or float(r.get("pe_ltp", 0) or 0) > 0)
    bn_nonzero = sum(1 for r in banknifty_chain if float(r.get("ce_ltp", 0) or 0) > 0 or float(r.get("pe_ltp", 0) or 0) > 0)
    print(f"  NIFTY option chain non-zero strikes: {nifty_nonzero}")
    print(f"  BANKNIFTY option chain non-zero strikes: {bn_nonzero}")
    print(f"  LAST_KNOWN_OPTION_CONTRACT_QUOTES entries: {len(LAST_KNOWN_OPTION_CONTRACT_QUOTES)}")

    print()
    if nifty_live and isinstance(nifty_live, dict) and nifty_live.get("ltp", 0):
        print("  NIFTY index LTP is live in LIVE_QUOTES")
    else:
        nifty_last = LAST_KNOWN_QUOTES.get("NIFTY", {})
        if nifty_last.get("ltp"):
            print("  NIFTY from LAST_KNOWN_QUOTES (market closed / stale)")
        else:
            print("  NIFTY index has NO data at all - WebSocket not running or not connected")

    print()
    print("  To fix: ensure WebSocket is connected and feeding ticks,")
    print("    or seed LAST_KNOWN_OPTION_CONTRACT_QUOTES from persisted data")
    print("=" * 80)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", action="store_true", help="Also test the API endpoint")
    args = parser.parse_args()

    debug_option_chain()

    if args.api:
        print("\n\n[API ENDPOINT TEST]")
        print("-" * 40)
        try:
            import requests
            r = requests.get("http://localhost:8000/api/v1/market/nifty-option-chain", timeout=10)
            data = r.json()
            print(f"  Status: {r.status_code}")
            print(f"  Has data: {data.get('_has_data', 'N/A')}")
            print(f"  Spot: {data.get('spot', 'N/A')}")
            print(f"  Chain length: {len(data.get('chain', []))}")
            non_zero = sum(1 for row in data.get("chain", [])
                          if float(row.get("ce_ltp", 0) or 0) > 0 or float(row.get("pe_ltp", 0) or 0) > 0)
            print(f"  Non-zero LTP rows: {non_zero}")
        except Exception as e:
            print(f"  API call failed: {e}")

