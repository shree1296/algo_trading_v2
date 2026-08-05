"""
Patch: Root Cause #5 — Verify update_live_quote() actually inserted into LIVE_QUOTES

File: backend_v2/layer1_market/market_feed.py
Method: _on_ticks()

Symptoms:
- Dashboard shows NIFTY=0, BANKNIFTY=0
- TickNormalizer returns valid normalized data
- update_live_quote() is called but LIVE_QUOTES stays empty

Root Cause:
update_live_quote() may be inserting into a DIFFERENT LIVE_QUOTES dict
than the one the dashboard reads. This happens when import order or
module reloading creates separate copies of the market_state module,
each with independent LIVE_QUOTES globals.

Fix:
Insert a WARNING-level log line immediately after update_live_quote()
showing len(LIVE_QUOTES) and symbol. This proves:
1. update_live_quote() completed without exception
2. LIVE_QUOTES size updated (or stayed same if overwriting existing key)
3. Exact symbol that was inserted

If this log line never executes, the problem is BEFORE update_live_quote().
If it executes but LIVE_QUOTES remains 0 in the dashboard, the problem is
LIVE_QUOTES reference mismatch.

Surgical — no architecture changes, no API changes.
"""

PATCH_TARGET = "backend_v2/layer1_market/market_feed.py"
PATCH_RISK = "low"
PATCH_TYPE = "diagnostic"
PATCH_DESCRIPTION = "Add LIVE_QUOTES size verification after update_live_quote()"

PATCH_DIFF = """
OLD (in _on_ticks, after update_live_quote call):
            update_live_quote(symbol, normalized, token=token)

            try:
                event_bus.publish_threadsafe(

NEW:
            update_live_quote(symbol, normalized, token=token)

            logger.warning(
                "LIVE_QUOTES=%d symbol=%s",
                len(LIVE_QUOTES),
                symbol,
            )

            try:
                event_bus.publish_threadsafe(
"""

if __name__ == "__main__":
    print("This is a patch description file. Apply the diff manually.")
    print("---")
    print(PATCH_DIFF)