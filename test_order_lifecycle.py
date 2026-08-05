"""End-to-end order lifecycle smoke test.

Tests:
  - BUY signal: SUBMITTED -> (poller fills) -> OPEN
  - HOLD signal: REJECTED (no OPEN position)
  - has_open_position() correctly reflects state
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["MARKET_MODE"] = "MOCK"

from backend_v2.layer9_execution.execution_manager import ExecutionManager
from backend_v2.layer9_execution.execution_engine import ExecutionEngine
from backend_v2.layer9_execution.position_manager import PositionManager
from backend_v2.layer9_execution.order_status_tracker import OrderStatusTracker
from backend_v2.layer9_execution.order_status_poller import OrderStatusPoller
from backend_v2.core.event_bus import event_bus

# --- Capture events ---
captured = []


def capture(etype, *args, **kwargs):
    payload = args[0] if args else kwargs
    captured.append((etype, payload))


event_bus.subscribe("ORDER_SUBMITTED_EVENT", lambda *a, **kw: capture("ORDER_SUBMITTED_EVENT", *a, **kw))
event_bus.subscribe("ORDER_FILLED_EVENT", lambda *a, **kw: capture("ORDER_FILLED_EVENT", *a, **kw))
event_bus.subscribe("ORDER_REJECTED_EVENT", lambda *a, **kw: capture("ORDER_REJECTED_EVENT", *a, **kw))
event_bus.subscribe("POSITION_OPENED_EVENT", lambda *a, **kw: capture("POSITION_OPENED_EVENT", *a, **kw))

# --- Build components ---
tracker = OrderStatusTracker()
poller = OrderStatusPoller(tracker=tracker, poll_interval=0.1, mock_fill_delay=0.3)
pm = PositionManager()
engine = ExecutionEngine()

mgr = ExecutionManager(
    execution_engine=engine,
    position_manager=pm,
    order_status_tracker=tracker,
    order_status_poller=poller,
)
mgr.initialize()

# ---------- Test 1: BUY signal -> SUBMITTED -> FILLED -> OPEN ----------
print("--- Test 1: BUY lifecycle ---")
mgr.handle_risk_approved({
    "symbol": "NIFTY",
    "action": "BUY",
    "quantity": 75,
    "probability": 80,
    "confidence": 85,
})

pos = pm.get_position("NIFTY")
assert pos is not None, "Position should exist"
assert pos.get("status") == "SUBMITTED", "Expected SUBMITTED after submit"
print("  After submit: status =", pos["status"])

# Wait for MOCK fill
time.sleep(1.5)

pos2 = pm.get_position("NIFTY")
assert pos2 is not None, "Position should still exist"
assert pos2.get("status") == "OPEN", "Expected OPEN after fill, got " + str(pos2.get("status"))
entry_price = pos2.get("entry_price")
assert entry_price is not None and float(entry_price) > 0, "entry_price should be > 0"
print("  After fill: status =", pos2["status"])
print("  entry_price =", pos2["entry_price"])
print("  filled_quantity =", pos2.get("filled_quantity"))

# Verify events were published
event_types = [e[0] for e in captured]
print("  Events published:", event_types)
assert "ORDER_SUBMITTED_EVENT" in event_types, "Missing ORDER_SUBMITTED_EVENT"
assert "ORDER_FILLED_EVENT" in event_types, "Missing ORDER_FILLED_EVENT"
assert "POSITION_OPENED_EVENT" in event_types, "Missing POSITION_OPENED_EVENT"
print("Test 1 OK")

# ---------- Test 2: HOLD signal -> no OPEN position ----------
print("--- Test 2: HOLD -> REJECTED (no OPEN) ---")
captured.clear()
mgr.handle_risk_approved({
    "symbol": "BANKNIFTY",
    "action": "HOLD",
    "quantity": 0,
})

pos3 = pm.get_position("BANKNIFTY")
status_str = str(pos3.get("status")) if pos3 else "NONE"
print("  Position status for BANKNIFTY:", status_str)
assert pos3 is None or pos3.get("status") != "OPEN", "HOLD should not create OPEN position"
print("Test 2 OK")

# ---------- Test 3: has_open_position ----------
print("--- Test 3: has_open_position ---")
assert pm.has_open_position("NIFTY") is True, "NIFTY should be OPEN"
assert pm.has_open_position("BANKNIFTY") is False, "BANKNIFTY should not be OPEN"
print("Test 3 OK")

# --- Cleanup ---
poller.stop()
print()
print("ALL ORDER LIFECYCLE TESTS PASSED")
