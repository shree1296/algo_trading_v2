"""Offline MockMarketFeed for deterministic backend_v2 tests and closed-market simulation."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class MockMarketFeed:
    """A lightweight market feed that simulates broker connectivity without external dependencies."""

    def __init__(self) -> None:
        self.started = False
        self.running = False
        self.subscriptions: set[int] = set()
        self.last_published_tick: dict[str, Any] | None = None

    def startup(self) -> None:
        """Start the mock market feed without opening any real network connections."""
        self.started = True
        self.running = True
        logger.info("✅ MockMarketFeed started in offline mode")

    def stop(self) -> None:
        self.running = False
        logger.info("🛑 MockMarketFeed stopped")

    def disconnect(self) -> None:
        return self.stop()

    def subscribe(self, tokens: list[int]) -> None:
        if not tokens:
            return
        valid_tokens = [token for token in tokens if isinstance(token, int)]
        self.subscriptions.update(valid_tokens)
        logger.debug("MockMarketFeed subscribed to tokens: %s", valid_tokens)

    def unsubscribe(self, tokens: list[int]) -> None:
        if not tokens:
            return
        for token in tokens:
            self.subscriptions.discard(token)
        logger.debug("MockMarketFeed unsubscribed from tokens: %s", tokens)

    @property
    def is_running(self) -> bool:
        return bool(self.running)

    def publish_tick(self, tick_payload: dict[str, Any]) -> None:
        """Simulate receiving a tick payload from a broker feed."""
        self.last_published_tick = tick_payload
        logger.debug("MockMarketFeed received tick payload: %s", tick_payload)

    def health_check(self) -> dict[str, Any]:
        return {
            "service": "MOCK_MARKET_FEED",
            "status": "HEALTHY" if self.running else "STOPPED",
            "mode": "MOCK",
            "subscriptions": len(self.subscriptions),
        }
