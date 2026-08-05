"""
Patch: Root Cause #4 — Add TickNormalizer null-return and normalized-ltp diagnostics

File: backend_v2/layer1_market/market_feed.py
Method: _on_ticks()

Symptoms:
- Dashboard shows NIFTY=0, BANKNIFTY=0 even though WebSocket connected and ticks received
- TOKEN_SYMBOL_MAP is populated
- update_live_quote() called but LIVE_QUOTES stays empty

Root Cause:
TickNormalizer.normalize() might be returning None or a falsy value,
causing normalized["_raw"] = tick_data to raise TypeError silently.
The pipeline silently breaks after TickNormalizer.

Fix:
1. Add explicit None/falsy check on normalized result
2. If none, log ERROR and continue to next tick (don't crash)
3. Log INFO line with symbol and LTP for every normalized tick so
   the operator can verify data flowing into LIVE_QUOTES

Surgical — no architecture changes, no API changes.
"""

PATCH_TARGET = "backend_v2/layer1_market/market_feed.py"
PATCH_RISK = "low"
PATCH_TYPE = "diagnostic"
PATCH_DESCRIPTION = "Add TickNormalizer null-check and normalized LTP logging in _on_ticks"

PATCH_DIFF = """
OLD (lines 240-250 in _on_ticks):
            previous = LIVE_QUOTES.get(symbol) or LIVE_QUOTES.get(token)
            normalized = TickNormalizer.normalize(
                tick_data,
                previous=previous,
                received_timestamp=now,
            )
            normalized["_raw"] = tick_data

            update_live_quote(symbol, normalized, token=token)

NEW:
            previous = LIVE_QUOTES.get(symbol) or LIVE_QUOTES.get(token)
            normalized = TickNormalizer.normalize(
                tick_data,
                previous=previous,
                received_timestamp=now,
            )
            if not normalized:
                logger.error(
                    "TickNormalizer returned None for %s",
                    symbol,
                )
                continue
            logger.info(
                "NORMALIZED %s %s",
                symbol,
                normalized.get("ltp"),
            )
            normalized["_raw"] = tick_data

            update_live_quote(symbol, normalized, token=token)
"""

if __name__ == "__main__":
    print("This is a patch description file. Apply the diff manually.")
    print("---")
    print(PATCH_DIFF)