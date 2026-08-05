"""
Live stream verification test.

Tests:
1. WebSocket connection to /api/v2/ws/bot-log
2. Events are received on connect (replay or heartbeat)
3. Inject test events via EventBus and verify they appear on WebSocket
4. Verify SCANNER_PROGRESS_EVENT is filtered out
5. Verify TICK_UPDATE_EVENT is filtered out
6. Verify meaningful lifecycle events appear

Usage:
  # Ensure backend is running, then:
  python test_live_stream_verification.py
"""

import asyncio
import json
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import websockets


WS_URL = "ws://127.0.0.1:8000/api/v2/ws/bot-log"

PASS = "✅"
FAIL = "❌"
SKIP = "⏭️"

passed = 0
failed = 0
skipped = 0


def report(test_name: str, status: bool, detail: str = ""):
    global passed, failed
    icon = PASS if status else FAIL
    if status:
        passed += 1
    else:
        failed += 1
    print(f"  {icon} {test_name}" + (f" — {detail}" if detail else ""))


async def test_websocket_connect():
    """Test that WebSocket connects and receives events."""
    print("\n📡 WebSocket Connection Test")
    try:
        async with websockets.connect(WS_URL, max_size=2**20) as ws:
            msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
            data = json.loads(msg)
            has_replay = data.get("type") == "replay" and "events" in data
            has_event = data.get("type") == "event" and "data" in data
            report("Connect and receive first message", has_replay or has_event,
                    f"type={data.get('type')}")
            return True
    except Exception as e:
        report("Connect and receive first message", False, str(e))
        return False


async def test_events_received():
    """Test that events are received after connecting."""
    print("\n📊 Live Event Stream Test")
    events_received = []
    try:
        async with websockets.connect(WS_URL, max_size=2**20) as ws:
            timeout = 5.0
            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    data = json.loads(msg)
                    events_received.append(data)
                except asyncio.TimeoutError:
                    continue

            report("Events received within 5s", len(events_received) > 0,
                    f"Got {len(events_received)} messages")
            
            heartbeats = [e for e in events_received 
                         if e.get("type") == "event" 
                         and e.get("data", {}).get("event") == "SYSTEM_HEARTBEAT"]
            report("Heartbeat events present", len(heartbeats) > 0,
                    f"Got {len(heartbeats)} heartbeats")

            return events_received
    except Exception as e:
        report("Events received within 5s", False, str(e))
        return []


async def test_inject_and_receive():
    """Test injecting events via EventBus and receiving on WebSocket."""
    print("\n🔧 Event Injection -> WebSocket Test")
    
    try:
        from backend_v2.core.event_bus import event_bus
        from backend_v2.api.bot_log_service import bot_log_service
        
        if not hasattr(bot_log_service, '_started') or not bot_log_service._started:
            bot_log_service.start()
            await asyncio.sleep(0.5)

        async with websockets.connect(WS_URL, max_size=2**20) as ws:
            await asyncio.sleep(1)
            
            try:
                while True:
                    msg = await asyncio.wait_for(ws.recv(), timeout=0.5)
            except (asyncio.TimeoutError,):
                pass

            test_events = [
                ("SCANNER_CANDIDATE_EVENT", {
                    "symbol": "NIFTY",
                    "metadata": {
                        "symbol": "NIFTY",
                        "strike": "57900",
                        "probability": 91,
                        "brain_score": 88,
                        "liquidity": "PASS",
                        "risk_score": "PASS",
                    }
                }),
                ("PROBABILITY_UPDATED_EVENT", {
                    "symbol": "NIFTY",
                    "metadata": {"probability": 91, "confidence": 0.91}
                }),
                ("SIGNAL_GENERATED_EVENT", {
                    "symbol": "NIFTY",
                    "action": "BUY_CE",
                    "metadata": {"brain_score": 88}
                }),
                ("RISK_APPROVED_EVENT", {
                    "symbol": "NIFTY",
                    "metadata": {"risk": "PASS"}
                }),
                ("ORDER_SUBMITTED", {
                    "symbol": "NIFTY",
                    "order_id": "TEST-ORDER-001",
                    "metadata": {"broker": "zerodha"}
                }),
                ("SCANNER_PROGRESS_EVENT", {
                    "symbol": "NIFTY",
                    "scanner_stage": "Scanning...",
                }),
                ("TICK_UPDATE_EVENT", {
                    "symbol": "NIFTY",
                    "ltp": 19500.50,
                }),
                ("POSITION_OPENED", {
                    "symbol": "NIFTY",
                    "order_id": "TEST-ORDER-001",
                    "entry_price": 19500,
                    "quantity": 75,
                }),
            ]

            for event_type, payload in test_events:
                event_bus.publish_sync(event_type, payload)

            await asyncio.sleep(1.0)

            received = []
            try:
                while True:
                    msg = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    data = json.loads(msg)
                    if data.get("type") == "event" and "data" in data:
                        received.append(data["data"])
            except asyncio.TimeoutError:
                pass

            candidate_events = [e for e in received if "SCANNER_CANDIDATE" in e.get("event", "")]
            report("SCANNER_CANDIDATE_EVENT received", len(candidate_events) > 0,
                    f"Got {len(candidate_events)} candidate events")

            probability_events = [e for e in received if "PROBABILITY" in e.get("event", "")]
            report("PROBABILITY_UPDATED_EVENT received", len(probability_events) > 0,
                    f"Got {len(probability_events)} probability events")

            signal_events = [e for e in received if "SIGNAL_GENERATED" in e.get("event", "")]
            report("SIGNAL_GENERATED_EVENT received", len(signal_events) > 0,
                    f"Got {len(signal_events)} signal events")

            risk_events = [e for e in received if "RISK_APPROVED" in e.get("event", "")]
            report("RISK_APPROVED_EVENT received", len(risk_events) > 0,
                    f"Got {len(risk_events)} risk events")

            order_events = [e for e in received if "ORDER_SUBMITTED" in e.get("event", "")]
            report("ORDER_SUBMITTED received", len(order_events) > 0,
                    f"Got {len(order_events)} order events")

            position_events = [e for e in received if "POSITION_OPENED" in e.get("event", "")]
            report("POSITION_OPENED received", len(position_events) > 0,
                    f"Got {len(position_events)} position events")

            progress_events = [e for e in received if "SCANNER_PROGRESS" in e.get("event", "")]
            report("SCANNER_PROGRESS_EVENT filtered out", len(progress_events) == 0,
                    f"Got {len(progress_events)} progress events (should be 0)")

            tick_events = [e for e in received if "TICK_UPDATE" in e.get("event", "")]
            report("TICK_UPDATE_EVENT filtered out", len(tick_events) == 0,
                    f"Got {len(tick_events)} tick events (should be 0)")

            if candidate_events:
                ev = candidate_events[0]
                has_timestamp = "timestamp" in ev
                has_layer = "layer" in ev
                has_event = "event" in ev
                has_symbol = "symbol" in ev
                has_message = "message" in ev
                has_level = "level" in ev
                report("Event has all required fields",
                       all([has_timestamp, has_layer, has_event, has_symbol, has_message, has_level]),
                       f"timestamp={has_timestamp}, layer={has_layer}, event={has_event}, symbol={has_symbol}, message={has_message}, level={has_level}")
                
                print(f"\n  \U0001f4dd Sample event:")
                print(f"     Time:    {ev.get('timestamp','?')[:19]}")
                print(f"     Layer:   {ev.get('layer','?')}")
                print(f"     Event:   {ev.get('event','?')}")
                print(f"     Symbol:  {ev.get('symbol','?')}")
                print(f"     Message: {ev.get('message','?')}")
                print(f"     Level:   {ev.get('level','?')}")

            return received
    except Exception as e:
        report("Event injection test", False, str(e))
        import traceback
        traceback.print_exc()
        return []


async def test_option_chain_api():
    """Test that option chain REST API returns data."""
    print("\n\U0001f4cb Option Chain API Test")
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            nifty_resp = await client.get(
                "http://127.0.0.1:8000/api/v1/market/nifty-option-chain",
                timeout=5.0
            )
            banknifty_resp = await client.get(
                "http://127.0.0.1:8000/api/v1/market/banknifty-option-chain",
                timeout=5.0
            )
            
            nifty_ok = nifty_resp.status_code == 200
            banknifty_ok = banknifty_resp.status_code == 200
            report("NIFTY option chain API", nifty_ok, 
                   f"status={nifty_resp.status_code}" if not nifty_ok else "200 OK")
            report("BANKNIFTY option chain API", banknifty_ok,
                   f"status={banknifty_resp.status_code}" if not banknifty_ok else "200 OK")

            if nifty_ok:
                nifty_data = nifty_resp.json()
                chain_len = len(nifty_data.get("chain", []))
                report("NIFTY chain has data", chain_len > 0, f"{chain_len} strikes")
            
            if banknifty_ok:
                bn_data = banknifty_resp.json()
                chain_len = len(bn_data.get("chain", []))
                report("BANKNIFTY chain has data", chain_len > 0, f"{chain_len} strikes")
    except ImportError:
        report("httpx not installed - skipping API tests", False, "pip install httpx")
    except Exception as e:
        report("Option chain API test", False, str(e))


async def main():
    print("=" * 60)
    print("  LIVE STREAM VERIFICATION TEST")
    print("=" * 60)
    print(f"\nBackend: {WS_URL}")
    
    connected = await test_websocket_connect()
    if not connected:
        print(f"\n{FAIL} Cannot connect to WebSocket. Is the backend running?")
        print(f"  Start with: cd backend_v2 && python launch.py")
        sys.exit(1)
    
    events = await test_events_received()
    injected_events = await test_inject_and_receive()
    await test_option_chain_api()
    
    print("\n" + "=" * 60)
    print(f"  RESULTS: {PASS} {passed} passed | {FAIL} {failed} failed | {SKIP} {skipped} skipped")
    print("=" * 60)
    
    if failed > 0:
        sys.exit(1)
    print(f"\n{PASS} All verification tests passed!")


if __name__ == "__main__":
    asyncio.run(main())

