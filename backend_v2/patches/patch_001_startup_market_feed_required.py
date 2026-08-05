"""
Patch: Root Cause #1 — Make market_feed.startup() required, not optional

File: backend_v2/core/application.py
Function: _start_runtime_services()

Symptoms:
- Application starts successfully even though WebSocket connection fails
- No error or warning visible to operator
- Dashboard shows NIFTY=0, BANKNIFTY=0 with no indication of root cause

Root Cause:
_invoke_service("market_feed", "startup", required=False) silences the failure.
When _validate_session() returns False (e.g. expired session), start() returns
False, but the startup pipeline continues as if everything is fine. The
subscription_manager then runs, finds no spot data, subscribes nothing, and
the entire pipeline yields zero data with zero warnings.

Fix:
Change required=False to required=True so that a WebSocket connection failure
immediately halts startup with a clear error, preventing the silent-zero-data
failure mode.

Surgical — changes exactly one parameter value. No architecture changes.
"""

PATCH_TARGET = "backend_v2/core/application.py"
PATCH_RISK = "medium"
PATCH_DESCRIPTION = "Make market_feed.startup() required to prevent silent zero-data startup"

PATCH_DIFF = """
OLD (function _start_runtime_services, line ~70):
    market_feed_start_invoked = _invoke_service("market_feed", "startup", required=False)

NEW:
    market_feed_start_invoked = _invoke_service("market_feed", "startup", required=True)
"""

if __name__ == "__main__":
    print("Patch 001 — Apply this diff manually to backend_v2/core/application.py")
    print("---")
    print(PATCH_DIFF)
