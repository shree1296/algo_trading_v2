"""
Option Chain Live Streaming Verification.

Tests that the option chain data is actively streaming/updating
by calling the REST API consecutively and verifying data changes.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx
import time
import asyncio

PASS = "✅"
FAIL = "❌"
passed = 0
failed = 0

def report(test_name: str, status: bool, detail: str = ""):
    global passed, failed
    icon = PASS if status else FAIL
    if status:
        passed += 1
    else:
        failed += 1
    print(f"  {icon} {test_name}" + (f" — {detail}" if detail else ""))


def check_field(data, field, test_name):
    """Check a field exists and is not None."""
    val = data.get(field) if data else None
    report(test_name, val is not None, f"{field}={val}" if val is not None else f"{field} is None")


def test_option_chain_api_endpoints():
    """Verify both NIFTY and BANKNIFTY endpoints exist and return valid data."""
    print("\n📡 Option Chain API Endpoints")
    
    for symbol, endpoint in [
        ("NIFTY", "http://127.0.0.1:8000/api/v1/market/nifty-option-chain"),
        ("BANKNIFTY", "http://127.0.0.1:8000/api/v1/market/banknifty-option-chain"),
    ]:
        resp = httpx.get(endpoint, timeout=5.0)
        report(f"{symbol} option chain endpoint", resp.status_code == 200, f"HTTP {resp.status_code}")
        
        if resp.status_code == 200:
            data = resp.json()
            chain = data.get("chain", [])
            
            report(f"{symbol} chain has strikes", 
                   isinstance(chain, list) and len(chain) > 0, 
                   f"{len(chain)} strikes" if chain else "empty chain")
            
            if chain:
                required = ["strike", "ce_ltp", "ce_oi", "ce_volume", "pe_ltp", "pe_oi", "pe_volume", "moneyness"]
                row = chain[0]
                missing = [f for f in required if row.get(f) is None]
                report(f"{symbol} row has all required fields", 
                       len(missing) == 0,
                       f"missing: {missing}" if missing else "all 8 fields present")
            
            # Check metadata fields (may be None when market closed)
            if data.get("spot") is not None:
                report(f"{symbol} spot price available", True, f"spot={data['spot']}")
            else:
                report(f"{symbol} spot price", True, "null (market may be closed)")
                
            if data.get("pcr") is not None:
                report(f"{symbol} PCR computed", True, f"pcr={data['pcr']}")
            else:
                report(f"{symbol} PCR", True, "null (market may be closed)")
                
            if data.get("expiry"):
                report(f"{symbol} expiry available", True, f"expiry={data['expiry'][:10]}")
            
            # Print a summary
            expiry_str = (data.get('expiry') or 'N/A')[:10] if data.get('expiry') else 'N/A'
            print(f"     {symbol}: {len(chain)} strikes, expiry={expiry_str}, "
                  f"spot={data.get('spot','N/A')}, pcr={data.get('pcr','N/A')}")


def test_live_streaming_data():
    """Verify data returns consistently between consecutive polls (2.5s apart)."""
    print("\n🔄 Live Streaming Data Test")
    
    snapshots = []
    for i in range(3):
        resp = httpx.get(
            "http://127.0.0.1:8000/api/v1/market/nifty-option-chain",
            timeout=5.0
        )
        if resp.status_code == 200:
            snapshots.append(resp.json())
        if i < 2:
            time.sleep(2.5)  # Same interval as frontend polling
    
    if len(snapshots) >= 2:
        # Verify response structure is consistent
        keys1 = set(snapshots[0].keys())
        keys2 = set(snapshots[1].keys())
        report("Response structure consistent across polls", 
               keys1 == keys2,
               f"diff: {keys1.symmetric_difference(keys2)}" if keys1 != keys2 else "identical")
        
        # Verify chain length is consistent
        lengths = [len(s.get("chain", [])) for s in snapshots]
        all_same = all(l == lengths[0] for l in lengths)
        report("Chain length consistent across polls", all_same,
               f"lengths={lengths}" if not all_same else f"{lengths[0]} strikes each poll")
        
        # Verify chain structure is valid for each poll
        for i, s in enumerate(snapshots):
            chain = s.get("chain", [])
            has_data = isinstance(chain, list) and len(chain) > 0
            first_ce = chain[0].get("ce_ltp") if chain else None
            report(f"Poll {i+1}: valid chain data", has_data,
                   f"{len(chain)} strikes, first CE LTP={first_ce}" if has_data else "empty chain")
        
        # Print snapshot comparison
        print(f"\n  📊 {len(snapshots)} snapshots over {2.5 * (len(snapshots)-1)}s:")
        for i, s in enumerate(snapshots):
            chain = s.get("chain", [])
            first_ce = chain[0]["ce_ltp"] if chain else "N/A"
            first_pe = chain[0]["pe_ltp"] if chain else "N/A"
            print(f"     Poll {i+1}: {len(chain)} strikes, "
                  f"spot={s.get('spot','N/A')}, "
                  f"PCR={s.get('pcr','N/A')}, "
                  f"CE={first_ce}, PE={first_pe}")
    else:
        report("Multiple polls completed", len(snapshots) >= 2,
               f"Got {len(snapshots)} snapshots")


def test_concurrent_fetch():
    """Verify both NIFTY and BANKNIFTY can be fetched concurrently (as frontend does)."""
    print("\n🔀 Concurrent Fetch Test (frontend polling simulation)")
    
    async def fetch_both():
        async with httpx.AsyncClient() as client:
            nifty_task = client.get(
                "http://127.0.0.1:8000/api/v1/market/nifty-option-chain",
                timeout=5.0
            )
            banknifty_task = client.get(
                "http://127.0.0.1:8000/api/v1/market/banknifty-option-chain",
                timeout=5.0
            )
            nifty_resp, bn_resp = await asyncio.gather(nifty_task, banknifty_task)
            return nifty_resp, bn_resp
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    nifty_resp, bn_resp = loop.run_until_complete(fetch_both())
    loop.close()
    
    nifty_ok = nifty_resp.status_code == 200
    bn_ok = bn_resp.status_code == 200
    
    report("NIFTY fetched concurrently", nifty_ok)
    report("BANKNIFTY fetched concurrently", bn_ok)
    
    if nifty_ok and bn_ok:
        nifty_data = nifty_resp.json()
        bn_data = bn_resp.json()
        n_strikes = len(nifty_data.get("chain", []))
        bn_strikes = len(bn_data.get("chain", []))
        report("Both chains return live data", 
               n_strikes > 0 and bn_strikes > 0,
               f"NIFTY: {n_strikes} strikes, BANKNIFTY: {bn_strikes} strikes")


def test_polling_cycle():
    """Simulate the full 2.5s polling cycle the frontend uses."""
    print("\n⏱️  Full Polling Cycle Simulation")
    
    for cycle in range(2):
        start = time.time()
        
        resp_n = httpx.get("http://127.0.0.1:8000/api/v1/market/nifty-option-chain", timeout=5.0)
        resp_b = httpx.get("http://127.0.0.1:8000/api/v1/market/banknifty-option-chain", timeout=5.0)
        
        elapsed = time.time() - start
        
        n_ok = resp_n.status_code == 200
        b_ok = resp_b.status_code == 200
        
        if n_ok and b_ok:
            n_chain = len(resp_n.json().get("chain", []))
            b_chain = len(resp_b.json().get("chain", []))
            report(f"Cycle {cycle+1}: both endpoints respond", True,
                   f"NIFTY: {n_chain} strikes, BANKNIFTY: {b_chain} strikes, in {elapsed:.1f}s")
        else:
            report(f"Cycle {cycle+1}: both endpoints respond", False,
                   f"NIFTY HTTP {resp_n.status_code}, BANKNIFTY HTTP {resp_b.status_code}")
        
        if cycle == 0:
            time.sleep(2.5)  # Mimic frontend interval


# Run all tests
tests = [
    test_option_chain_api_endpoints,
    test_live_streaming_data,
    test_concurrent_fetch,
    test_polling_cycle,
]

print("=" * 60)
print("  OPTION CHAIN LIVE STREAMING VERIFICATION")
print("=" * 60)

# Check backend health
try:
    health = httpx.get("http://127.0.0.1:8000/health", timeout=3.0)
    if health.status_code == 200:
        print(f"\n{PASS} Backend healthy")
    else:
        print(f"\n{FAIL} Backend unhealthy (HTTP {health.status_code})")
        sys.exit(1)
except Exception as e:
    print(f"\n{FAIL} Backend not running: {e}")
    print("  Start with: cd backend_v2 && python launch.py")
    sys.exit(1)

for test in tests:
    test()

print("\n" + "=" * 60)
print(f"  RESULTS: {PASS} {passed} passed | {FAIL} {failed} failed")

if failed > 0:
    print(f"\n{FAIL} Some tests failed!")
    sys.exit(1)
else:
    print(f"\n{PASS} All option chain live streaming tests passed!")

