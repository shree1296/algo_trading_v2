"""
PHASE 3 VALIDATION
Winning Edge Dashboard Validation

Validates:

GET /api/v1/dashboard/analytics

Expected fields

- netPnL
- winRate
- avgWin
- avgLoss
- sharpe
- drawdown
- equityCurve

Validation

✓ HTTP 200
✓ All fields exist
✓ Numeric values
✓ No hardcoded placeholders
✓ Equity curve exists
✓ Architecture report

Usage

python test_phase3_winning_edge.py
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import requests


BASE_URL = "http://127.0.0.1:8000"
ENDPOINT = "/api/v1/dashboard/analytics"

URL = BASE_URL + ENDPOINT


REQUIRED_FIELDS = [
    "netPnL",
    "winRate",
    "avgWin",
    "avgLoss",
    "sharpe",
    "drawdown",
    "equityCurve",
]


HARDCODED_VALUES = [
    "₹1.24L",
    "61%",
    "18.6K",
    "9.2K",
    "1.62",
    "-7.4%",
]


def separator(title: str):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def is_numeric(value: Any) -> bool:
    if isinstance(value, bool):
        return False

    if isinstance(value, (int, float)):
        return math.isfinite(float(value))

    return False


def fail(msg: str):
    print(f"❌ {msg}")


def ok(msg: str):
    print(f"✅ {msg}")


def validate_equity_curve(curve):

    if curve is None:
        fail("equityCurve is None")
        return False

    if not isinstance(curve, list):
        fail("equityCurve is not a list")
        return False

    if len(curve) == 0:
        fail("equityCurve is empty")
        return False

    valid = True

    print()

    print("Equity Curve Samples")

    print("-" * 50)

    for idx, point in enumerate(curve[:5]):

        print(point)

        if isinstance(point, dict):

            if "value" in point:

                if not is_numeric(point["value"]):
                    valid = False

            elif "equity" in point:

                if not is_numeric(point["equity"]):
                    valid = False

        elif not is_numeric(point):

            valid = False

    return valid


def architecture_report(payload):

    separator("ARCHITECTURE REPORT")

    pending = []

    if payload["equityCurve"] == []:
        pending.append("PerformanceEngine not generating equity curve")

    if payload["sharpe"] == 0:
        pending.append("Sharpe Ratio not computed")

    if payload["drawdown"] == 0:
        pending.append("Drawdown not computed")

    if payload["avgWin"] == 0:
        pending.append("Average Win not computed")

    if payload["avgLoss"] == 0:
        pending.append("Average Loss not computed")

    if payload["netPnL"] == 0:
        pending.append("NetPnL not computed")

    if payload["winRate"] == 0:
        pending.append("WinRate not computed")

    if pending:

        print("Pending Tasks")

        print("-" * 50)

        for item in pending:
            print("•", item)

    else:

        ok("No pending analytics calculations detected")

    print()

    print("Files Modified")

    print("-" * 50)

    print("backend_v2/layer11_analytics/performance_engine.py")

    print("backend_v2/layer11_analytics/analytics_manager.py")

    print("backend_v2/api/dashboard_router.py")

    print("frontend/src/dashboard_v2/Hooks/useAnalytics.ts")

    print("frontend/src/dashboard_v2/WinningEdge/WinningEdge.tsx")

    print()

    print("Remaining Missing Components")

    print("-" * 50)

    if pending:
        print("YES")
    else:
        print("NONE")

    print()

    print("Architecture Violations")

    print("-" * 50)

    print("Verify dashboard_analytics_router duplicate removed")

    print()

    print("Duplicate APIs")

    print("-" * 50)

    print("Verify only one GET /dashboard/analytics endpoint exists")

    print()

    print("DependencyContainer Issues")

    print("-" * 50)

    print("Verify get_analytics_manager returns singleton")

    print()

    print("Frontend Hardcoded Values")

    print("-" * 50)

    print("Verify WinningEdge.tsx no longer contains static values")

    print()

    print("Backend Missing Metrics")

    print("-" * 50)

    for f in REQUIRED_FIELDS:
        if f not in payload:
            print(f)


def main():

    separator("PHASE 3 WINNING EDGE VALIDATION")

    try:

        response = requests.get(URL, timeout=10)

    except Exception as ex:

        fail(str(ex))
        sys.exit(1)

    print(f"HTTP Status : {response.status_code}")

    if response.status_code != 200:

        fail("HTTP request failed")

        print(response.text)

        sys.exit(1)

    try:

        payload = response.json()

    except Exception:

        fail("Invalid JSON")

        print(response.text)

        sys.exit(1)

    separator("RETURNED PAYLOAD")

    print(json.dumps(payload, indent=4))

    success = True

    separator("FIELD VALIDATION")

    for field in REQUIRED_FIELDS:

        if field not in payload:

            fail(f"{field} missing")

            success = False

        else:

            ok(field)

    separator("NUMERIC VALIDATION")

    numeric_fields = [
        "netPnL",
        "winRate",
        "avgWin",
        "avgLoss",
        "sharpe",
        "drawdown",
    ]

    for field in numeric_fields:

        if field not in payload:
            continue

        if is_numeric(payload[field]):

            ok(f"{field} = {payload[field]}")

        else:

            fail(f"{field} is not numeric")

            success = False

    separator("HARDCODED VALUE CHECK")

    payload_text = json.dumps(payload)

    hardcoded = False

    for value in HARDCODED_VALUES:

        if value in payload_text:

            fail(f"Hardcoded placeholder found -> {value}")

            hardcoded = True

            success = False

    if not hardcoded:

        ok("No hardcoded placeholders detected")

    separator("EQUITY CURVE VALIDATION")

    if validate_equity_curve(payload["equityCurve"]):

        ok("Equity curve valid")

    else:

        fail("Equity curve invalid")

        success = False

    architecture_report(payload)

    separator("FINAL RESULT")

    if success:

        print("🎉 PASS")

    else:

        print("❌ FAIL")


if __name__ == "__main__":

    main()