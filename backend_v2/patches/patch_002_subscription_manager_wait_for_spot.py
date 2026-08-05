"""
Patch: Root Cause #2 — Wait for NIFTY spot tick before computing initial subscriptions

File: backend_v2/layer1_market/subscription_manager.py
Method: startup()

Symptoms:
- WebSocket connects and receives NIFTY ticks
- LIVE_QUOTES remains empty for index tokens
- _compute_required_tokens() returns empty set because spot == 0
- No option tokens are ever subscribed
- Dashboard shows NIFTY=0, BANKNIFTY=0

Root Cause:
startup() calls _compute_required_tokens() BEFORE any tick has arrived.
At startup time, LIVE_QUOTES has no entries. The method iterates over
indices and finds spot=0 for every symbol, so it returns an empty set.
The ws_manager.subscribe([]) does nothing. The async monitor loop starts
5 seconds later but the initial option subscription window is missed.

Fix:
Add a blocking wait loop in startup() that polls LIVE_QUOTES for NIFTY
spot data (up to 15 seconds). Only after spot arrives (or timeout) does
_compute_required_tokens() run. This ensures we have a non-zero spot
for the first subscription cycle.

Surgical — adds ~25 lines to startup(), no architecture changes.
"""

PATCH_TARGET = "backend_v2/layer1_market/subscription_manager.py"
PATCH_RISK = "low"
PATCH_VALIDATED = True
PATCH_DESCRIPTION = "Wait for NIFTY spot data before computing initial option subscriptions"

PATCH_DIFF = """
OLD (startup method, before the _compute_required_tokens call):
    self._running = True
    self._stop_event.clear()
    logger.info("Starting Subscription Manager async monitor task...")

    # Immediately compute and apply an initial subscription set synchronously
    try:
        initial_tokens = self._compute_required_tokens()

NEW (startup method):
    self._running = True
    self._stop_event.clear()
    logger.info("Starting Subscription Manager async monitor task...")

    # CRITICAL: Wait for NIFTY spot data before computing initial subscriptions.
    # _compute_required_tokens() requires spot > 0 in LIVE_QUOTES.
    # If WebSocket just connected, the first NIFTY tick may not have arrived.
    # Without this wait, we compute with spot=0 -> empty token set -> no option subs.
    nifty_token = self.indices.get("NIFTY")
    wait_start = time.time()
    wait_max = 15.0
    spot_arrived = False
    while time.time() - wait_start < wait_max:
        spot = LIVE_QUOTES.get(nifty_token, {}).get("ltp") if nifty_token else None
        if spot and spot > 0:
            spot_arrived = True
            logger.info("[OK] NIFTY spot arrived (%s) after %.1fs", spot, time.time() - wait_start)
            break
        time.sleep(0.5)

    if not spot_arrived:
        logger.warning("[WARN] NIFTY spot did not arrive within %ss timeout. Will subscribe when monitor_and_update runs.", wait_max)

    # Immediately compute and apply an initial subscription set synchronously
    try:
        initial_tokens = self._compute_required_tokens()
        if initial_tokens:
            self.ws_manager.subscribe(list(initial_tokens))
            self.managed_tokens.update(initial_tokens)
            logger.info("[OK] Performed immediate initial option subscriptions", extra={"count": len(initial_tokens)})
        else:
            logger.warning("[WARN] Initial subscription computation returned 0 tokens (spot=%s). Will retry in monitor_and_update loop.", spot_arrived)
"""

if __name__ == "__main__":
    print("Patch 002 — Apply this diff manually to backend_v2/layer1_market/subscription_manager.py")
    print("---")
    print(PATCH_DIFF)
