#!/usr/bin/env python
"""
Monitor option subscription status.
Check if option tokens are being subscribed after market feed connects.
"""

import time
from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
from backend_v2.layer1_market.option_chain_service import OptionChainService
from backend_v2.core.dependencies import get_market_feed

print("=" * 80)
print("OPTION SUBSCRIPTION MONITOR")
print("=" * 80)

print("\nWaiting 15 seconds for market feed to subscribe to options...")
time.sleep(15)

# Get expected option tokens
nifty_chain = OptionChainService.get_nifty_chain()
nifty_expiries = OptionChainService.get_available_expiries("NIFTY")

expected_tokens = set()
for strike_info in nifty_chain['data']:
    if strike_info.get('ce_token'):
        expected_tokens.add(int(strike_info['ce_token']))
    if strike_info.get('pe_token'):
        expected_tokens.add(int(strike_info['pe_token']))

print(f"\nNIFTY Configuration:")
print(f"  Expiries: {nifty_expiries[:3]}")
print(f"  Total Strikes: {len(nifty_chain['data'])}")
print(f"  Expected Option Tokens: {len(expected_tokens)}")

# Check WebSocket Manager
try:
    market_feed = get_market_feed()
    ws_subscriptions = market_feed.ws_manager.subscriptions if market_feed.ws_manager else set()
    print(f"\nWebSocket Manager Subscriptions: {len(ws_subscriptions)}")
    
    if ws_subscriptions:
        index_subs = [t for t in ws_subscriptions if t in [256265, 260105, 256269]]
        option_subs = [t for t in ws_subscriptions if t not in [256265, 260105, 256269]]
        print(f"  Index tokens: {len(index_subs)} {index_subs}")
        print(f"  Option tokens: {len(option_subs)}")
except Exception as e:
    print(f"Could not access market feed: {e}")

# Check LIVE_QUOTES
print(f"\nLIVE_QUOTES Cache:")
with MARKET_STATE_LOCK:
    total = len(LIVE_QUOTES)
    indices = [k for k in LIVE_QUOTES.keys() if k in [256265, 260105, 256269]]
    options = [k for k in LIVE_QUOTES.keys() if k not in [256265, 260105, 256269]]

print(f"  Total: {total}")
print(f"  Index quotes: {len(indices)}")
print(f"  Option quotes: {len(options)}")

if options:
    print(f"\n  Sample option quotes in LIVE_QUOTES:")
    for token in list(options)[:5]:
        quote = LIVE_QUOTES.get(token, {})
        print(f"    {token}: LTP={quote.get('ltp')}, OI={quote.get('oi')}")
else:
    print(f"\n  ❌ NO OPTION QUOTES IN LIVE_QUOTES")
    print(f"  Expected {len(expected_tokens)} option tokens")
    print(f"  Received 0")

# Check subscription delta
subscribed_options = set(k for k in LIVE_QUOTES.keys() if k not in [256265, 260105, 256269])
missing = expected_tokens - subscribed_options
print(f"\n  Missing option tokens: {len(missing)}")

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

if len(options) == 0:
    print(f"❌ NO OPTION DATA")
    print(f"   Possible causes:")
    print(f"   1. Market is closed")
    print(f"   2. DynamicSubscriptionManager hasn't started yet (runs every 30s)")
    print(f"   3. Option subscriptions weren't sent to Zerodha")
    print(f"   4. Zerodha session expired")
elif len(options) < len(expected_tokens) * 0.5:
    print(f"⚠️  PARTIAL OPTION DATA ({len(options)}/{len(expected_tokens)})")
    print(f"   Subscriptions may still be loading...")
else:
    print(f"✅ GOOD OPTION DATA ({len(options)}/{len(expected_tokens)})")
    print(f"   Option chain tables should populate!")
